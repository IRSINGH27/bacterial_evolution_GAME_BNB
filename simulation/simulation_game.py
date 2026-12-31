
import random

from copy import deepcopy
from dataclasses import asdict

from config.game_config import validate_game_config

from world.map_generator import MapGenerator

from organisms.environmental_fitness import (
    copy_environmental_fitness,
    validate_fitness_signs,
)

from mechanics.environmental_effect import EnvironmentalEffectEngine
from mechanics.necrosis import NecrosisEngine
from mechanics.cooperation import CooperationEngine

from game.player_factory import create_player
from game.game_turn import PlayerTurnProcessor

from simulation.simulation_metrics import SimulationMetrics


MAX_SEED = 2**32 - 1


class SimulationGame:
    """
    Headless simulation using shared game mechanics.
    """

    def __init__(
        self,
        game_config,
        bot_strategies=None,
        seed=None,
        fitness_table=None,
    ):

        if not isinstance(game_config, dict):
            raise ValueError(
                "Game configuration must be a dictionary."
            )

        self.game_config = deepcopy(game_config)

        validate_game_config(self.game_config)

        game_settings = self.game_config["game"]

        self.player_count = game_settings["player_count"]
        self.map_size = game_settings["map_size"]
        self.starting_atp = game_settings["starting_atp"]
        self.max_turns = game_settings["max_turns"]

        self.mutation_config = self.game_config["mutation"]

        self.atp_multiplier = (
            self.game_config["environmental_effect"]
            ["atp_fitness_multiplier"]
        )

        self.cooperation_config = (
            self.game_config["cooperation"]
        )

        # FITNESS TABLE

        self.fitness_table = copy_environmental_fitness(
            fitness_table
        )

        validate_fitness_signs(
            self.fitness_table
        )

        # RANDOM SEED

        if seed is None:
            seed = game_settings.get("seed")

        if seed is None:
            seed = random.SystemRandom().randint(
                0,
                MAX_SEED,
            )

        if (
            not isinstance(seed, int)
            or isinstance(seed, bool)
            or not 0 <= seed <= MAX_SEED
        ):
            raise ValueError(
                f"Seed must be an integer between 0 and {MAX_SEED}."
            )

        self.seed = seed
        self.random = random.Random(seed)

        self.game_config["game"]["seed"] = seed

        # BOT STRATEGIES

        if bot_strategies is None:
            bot_strategies = ["random"] * self.player_count

        if isinstance(bot_strategies, str):
            bot_strategies = [
                bot_strategies
            ] * self.player_count

        if len(bot_strategies) != self.player_count:
            raise ValueError(
                "Bot strategy count must match player count."
            )

        self.bot_strategies = [
            strategy.lower()
            for strategy in bot_strategies
        ]

        # SIMULATION STATE

        self.round_number = 1
        self.players = []
        self.board = None

        self.winner = None
        self.completed = False
        self.results = None

        self.population_history = []
        self.cooperation_history = []

        # SHARED GAME ENGINES

        self.environmental_engine = EnvironmentalEffectEngine()

        self.environmental_engine.multiplier = (
            self.atp_multiplier
        )

        self.necrosis_engine = NecrosisEngine()

        cooperation_seed = self.random.getrandbits(64)

        self.cooperation_engine = CooperationEngine(
            config=self.cooperation_config,
            seed=cooperation_seed,
            necrosis_engine=self.necrosis_engine,
        )

        # SHARED TURN PROCESSOR

        self.turn_processor = None

        # INITIALIZE GAME

        self._initialize_world()
        self._initialize_players()

        self.turn_processor = PlayerTurnProcessor(
            board=self.board,
            environmental_engine=self.environmental_engine,
            necrosis_engine=self.necrosis_engine,
            history=None,
            display=False,
        )

    # --------------------------------------------------
    # WORLD INITIALIZATION
    # --------------------------------------------------

    def _initialize_world(self):

        map_generator = MapGenerator(
            seed=self.seed
        )

        self.board = map_generator.generate(
            tile_count=self.map_size
        )

        if len(self.board) < self.player_count:
            raise ValueError(
                "Generated board does not contain enough tiles."
            )

    # --------------------------------------------------
    # PLAYER INITIALIZATION
    # --------------------------------------------------

    def _initialize_players(self):

        starting_locations = self.random.sample(
            list(self.board.tiles.keys()),
            self.player_count,
        )

        for index in range(self.player_count):

            player_number = index + 1

            player = create_player(
                player_number=player_number,
                player_name=f"Simulation Player {player_number}",
                lineage_name=f"Simulation Lineage {player_number}",
                starting_location=starting_locations[index],
                starting_atp=self.starting_atp,
                game_random=self.random,
                mutation_config=self.mutation_config,
                atp_multiplier=self.atp_multiplier,
                necrosis_engine=self.necrosis_engine,
                player_type="bot",
                bot_strategy=self.bot_strategies[index],
                fitness_table=self.fitness_table,
            )

            player.metrics = SimulationMetrics(
                bacterium_id=player.bacterium.bacterium_id,
                initial_atp=self.starting_atp,
            )

            # Capture the original phenotype before any evolution.
            player.metrics.record_initial_state(
                player.bacterium
            )

            player.metrics.update_final_state(
                player.bacterium
            )

            self.players.append(player)

    # --------------------------------------------------
    # POPULATION HISTORY
    # --------------------------------------------------

    def _record_population_state(self, turn):

        alive = [
            player for player in self.players
            if player.alive
        ]

        dead = [
            player for player in self.players
            if not player.alive
        ]

        self.population_history.append({
            "turn": turn,
            "population": len(self.players),
            "alive": len(alive),
            "dead": len(dead),

            "mean_atp": (
                sum(
                    player.bacterium.atp
                    for player in alive
                ) / len(alive)
                if alive else 0.0
            ),

            "total_atp": sum(
                player.bacterium.atp
                for player in alive
            ),
        })

    # --------------------------------------------------
    # PLAYER TURN
    # --------------------------------------------------

    def _run_player_turn(self, player):

        if not player.alive:
            return

        atp_start = player.bacterium.atp

        result = self.turn_processor.process_turn(
            player,
            self.round_number,
        )

        environment_result = result["environment"]
        movement_result = result["movement"]

        environmental_atp_change = 0.0
        environmental_fitness = {}

        if environment_result is not None:

            environmental_atp_change = (
                environment_result["atp_change"]
            )

            environmental_fitness = (
                environment_result["trait_fitness"]
            )

        movement_atp_cost = 0.0
        moved = False
        environment_transitions = 0
        mutation_events = []

        if movement_result is not None:

            movement_atp_cost = (
                movement_result["atp_spent"]
            )

            moved = movement_result["moved"]

            environment_transitions = len(
                movement_result["environment_transitions"]
            )

            mutation_events = (
                movement_result["mutation_results"]
            )

        metrics = player.metrics

        if environment_result is not None:

            metrics.record_atp_change(
                environmental_atp_change
            )

        if movement_result is not None:

            movement_event = movement_result["event"]

            metrics.record_movement(
                movement_event
            )

        if player.alive:
            metrics.record_turn()

        actual_trait_changes = sum(
            len(
                getattr(
                    event,
                    "changed_categories",
                    [],
                )
            )
            for event in mutation_events
        )

        current_tile = self.board.get_tile(
            player.bacterium.location
        )

        observation_environment = (
            environment_result["environment"]
            if environment_result is not None
            else (
                current_tile.environment
                if current_tile is not None
                else None
            )
        )

        metrics.record_observation(
            turn=self.round_number,
            atp_start=atp_start,
            environment=observation_environment,
            environmental_fitness=environmental_fitness,
            environmental_atp_change=environmental_atp_change,
            movement_atp_cost=movement_atp_cost,
            moved=moved,
            environment_transitions=environment_transitions,
            mutation_count=len(mutation_events),
            actual_trait_changes=actual_trait_changes,
            bacterium=player.bacterium,
        )

        metrics.update_final_state(
            player.bacterium
        )

    # --------------------------------------------------
    # COOPERATION PHASE
    # --------------------------------------------------

    def _run_cooperation_phase(self):

        if not self.cooperation_engine.enabled:
            return []

        if len(self._get_survivors()) < 2:
            return []

        events = self.cooperation_engine.run(
            players=self.players,
            board=self.board,
            turn=self.round_number,
        )

        for event in events:

            self.cooperation_history.append(
                asdict(event)
            )

            for player in self.players:

                if player.bacterium.bacterium_id in (
                    event.bacterium_a_id,
                    event.bacterium_b_id,
                ):

                    player.metrics.record_cooperation(
                        event
                    )

                    player.metrics.update_final_state(
                        player.bacterium
                    )

        return events

    # --------------------------------------------------
    # TERMINATION
    # --------------------------------------------------

    def _get_survivors(self):

        return [
            player for player in self.players
            if player.alive
        ]

    def _check_termination(self):

        survivors = self._get_survivors()

        if len(survivors) <= 1:

            self.winner = (
                survivors[0]
                if survivors
                else None
            )

            return True

        if self.round_number > self.max_turns:

            self.winner = None

            return True

        return False

    # --------------------------------------------------
    # RUN SIMULATION
    # --------------------------------------------------

    def run(self):

        if self.completed:
            return self.results

        # Initial necrosis checks

        for player in self.players:

            self.necrosis_engine.evaluate(
                player.bacterium
            )

            player.metrics.update_final_state(
                player.bacterium
            )

        self._record_population_state(0)

        # Main simulation loop

        while self.round_number <= self.max_turns:

            if self._check_termination():
                break

            for player in self.players:

                if not player.alive:
                    continue

                self._run_player_turn(player)

                if self._check_termination():
                    break

            # Cooperation happens after all player turns.

            if not self._check_termination():
                self._run_cooperation_phase()

            for player in self.players:

                player.metrics.update_final_state(
                    player.bacterium
                )

            self._record_population_state(
                self.round_number
            )

            if self._check_termination():
                break

            self.round_number += 1

        # Final state

        for player in self.players:

            player.metrics.update_final_state(
                player.bacterium
            )

        self.completed = True
        self.results = self.get_results()

        return self.results

    # --------------------------------------------------
    # RESULTS
    # --------------------------------------------------

    def get_results(self):

        survivors = self._get_survivors()

        player_results = {}

        for player in self.players:

            player_results[player.player_id] = {
                "name": player.name,
                "strategy": player.controller.strategy_name,
                "lineage_id": player.lineage.lineage_id,
                "lineage_mutations": (
                    player.lineage.total_mutation_events
                ),
                "metrics": player.metrics.to_dict(),
            }

        cooperation_summary = {
            "total_interactions": len(
                self.cooperation_history
            ),

            "mutual_cooperation": sum(
                event["outcome"] == "MUTUAL_COOPERATION"
                for event in self.cooperation_history
            ),

            "mutual_defection": sum(
                event["outcome"] == "MUTUAL_DEFECTION"
                for event in self.cooperation_history
            ),

            "unilateral_cooperation": sum(
                event["outcome"] == "UNILATERAL_COOPERATION"
                for event in self.cooperation_history
            ),
        }

        return {
            "seed": self.seed,

            "rounds_completed": min(
                self.round_number,
                self.max_turns,
            ),

            "max_turns": self.max_turns,
            "completed": self.completed,

            "winner": (
                self.winner.player_id
                if self.winner is not None
                else None
            ),

            "survivor_count": len(survivors),

            "survivors": [
                player.player_id
                for player in survivors
            ],

            "players": player_results,

            "population_history": self.population_history,

            "player_history": {
                player.player_id: player.metrics.history
                for player in self.players
            },

            "cooperation_history": self.cooperation_history,
            "cooperation_summary": cooperation_summary,
        }
