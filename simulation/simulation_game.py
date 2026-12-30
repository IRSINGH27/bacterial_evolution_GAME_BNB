
import random

from copy import deepcopy
from dataclasses import dataclass

from config.game_config import validate_game_config

from world.map_generator import MapGenerator

from organisms.bacterium import Bacterium
from organisms.lineage import Lineage
from organisms.environmental_fitness import (
    copy_environmental_fitness,
    validate_fitness_signs,
    get_bacterium_fitness,
)
from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    RespirationStrategy,
    MovementStrategy,
    NutritionalStrategy,
    TraitSet,
)
from organisms.mutation import MutationEngine

from mechanics.movement import MovementEngine
from mechanics.environmental_effect import EnvironmentalEffectEngine
from mechanics.necrosis import NecrosisEngine

from players.bot import BotPlayer

from simulation.simulation_metrics import SimulationMetrics


MAX_SEED = 2**32 - 1


@dataclass
class SimulationPlayer:
    """Stores the state and mechanics for one simulated player."""

    player_id: str
    bacterium: Bacterium
    lineage: Lineage
    controller: BotPlayer
    mutation_engine: MutationEngine
    movement_engine: MovementEngine
    metrics: SimulationMetrics

    @property
    def alive(self):
        return self.bacterium.alive


class SimulationGame:
    """
    Runs one complete headless bacterial evolution game.

    Records individual and population-level data
    at every simulation turn.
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

        # Candidate fitness table

        self.fitness_table = copy_environmental_fitness(
            fitness_table
        )

        validate_fitness_signs(
            self.fitness_table
        )

        # Random seed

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

        # Bot strategies

        if bot_strategies is None:
            bot_strategies = ["random"] * self.player_count

        if isinstance(bot_strategies, str):
            bot_strategies = [bot_strategies] * self.player_count

        if len(bot_strategies) != self.player_count:
            raise ValueError(
                "The number of bot strategies must match "
                "the configured player count."
            )

        self.bot_strategies = [
            strategy.lower()
            for strategy in bot_strategies
        ]

        # Game state

        self.round_number = 1
        self.players = []
        self.board = None
        self.winner = None
        self.completed = False
        self.results = None

        # New: population history

        self.population_history = []

        # Game engines

        self.environmental_engine = EnvironmentalEffectEngine(
            multiplier=self.atp_multiplier,
            fitness_table=self.fitness_table,
        )

        self.necrosis_engine = NecrosisEngine()

        # Initialize world and players

        self._initialize_world()
        self._initialize_players()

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
                "Generated board does not contain enough "
                "tiles for all players."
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

            player = self._create_player(
                player_number=player_number,
                starting_location=starting_locations[index],
                bot_strategy=self.bot_strategies[index],
            )

            self.players.append(player)

    # --------------------------------------------------
    # PLAYER CREATION
    # --------------------------------------------------

    def _create_player(
        self,
        player_number,
        starting_location,
        bot_strategy,
    ):

        player_id = f"P{player_number}"
        bacterium_id = f"B{player_number}"
        lineage_id = f"L{player_number:03d}"

        nutritional_strategy = NutritionalStrategy(
            energy_source=self.random.choice(
                list(EnergySource)
            ),
            carbon_source=self.random.choice(
                list(CarbonSource)
            ),
            electron_donor=self.random.choice(
                list(ElectronDonor)
            ),
        )

        traits = TraitSet(
            nutritional_strategy=nutritional_strategy,
            respiration_strategy=self.random.choice(
                list(RespirationStrategy)
            ),
            movement_strategy=self.random.choice(
                list(MovementStrategy)
            ),
        )

        bacterium = Bacterium(
            bacterium_id=bacterium_id,
            name=f"Simulation Bacterium {player_number}",
            atp=self.starting_atp,
            location=starting_location,
            traits=traits,
            created_turn=0,
        )

        lineage = Lineage(
            lineage_id=lineage_id,
            name=f"Simulation Lineage {player_number}",
            founder_id=bacterium_id,
            created_turn=0,
        )

        # Independent random seeds

        mutation_seed = self.random.getrandbits(64)
        movement_seed = self.random.getrandbits(64)
        controller_seed = self.random.getrandbits(64)

        mutation_engine = MutationEngine(
            seed=mutation_seed,
            config_data={
                "mutation": self.mutation_config
            },
        )

        movement_engine = MovementEngine(
            seed=movement_seed,
            mutation_engine=mutation_engine,
            necrosis_engine=self.necrosis_engine,
        )

        controller = BotPlayer(
            player_id=player_id,
            name=f"Bot {player_number}",
            strategy=bot_strategy,
            seed=controller_seed,
            fitness_table=self.fitness_table,
        )

        controller.strategy.atp_multiplier = (
            self.atp_multiplier
        )

        metrics = SimulationMetrics(
            bacterium_id=bacterium_id,
            initial_atp=self.starting_atp,
        )

        metrics.update_final_state(bacterium)

        return SimulationPlayer(
            player_id=player_id,
            bacterium=bacterium,
            lineage=lineage,
            controller=controller,
            mutation_engine=mutation_engine,
            movement_engine=movement_engine,
            metrics=metrics,
        )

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
    # ENVIRONMENTAL EFFECTS
    # --------------------------------------------------

    def _apply_environmental_effect(self, player):

        bacterium = player.bacterium

        current_tile = self.board.get_tile(
            bacterium.location
        )

        if current_tile is None:
            raise ValueError(
                f"Bacterium {bacterium.bacterium_id} "
                "is located outside the board."
            )

        event = self.environmental_engine.evaluate(
            bacterium,
            current_tile.environment,
        )

        if event is not None:

            player.metrics.record_atp_change(
                event.actual_atp_change
            )

        survived = self.necrosis_engine.evaluate(
            bacterium
        )

        player.metrics.update_final_state(
            bacterium
        )

        return survived

    # --------------------------------------------------
    # MOVEMENT
    # --------------------------------------------------

    def _apply_movement(self, player):

        bacterium = player.bacterium

        choices = player.controller.choose_movement(
            bacterium,
            self.board,
        )

        movement_event = player.movement_engine.move(
            bacterium,
            self.board,
            turn=self.round_number,
            **choices,
        )

        player.metrics.record_movement(
            movement_event
        )

        for mutation_event in movement_event.mutation_results:

            player.lineage.record_mutation(
                mutation_event
            )

        return movement_event

    # --------------------------------------------------
    # PLAYER TURN
    # --------------------------------------------------

    def _run_player_turn(self, player):

        if not player.alive:
            return

        bacterium = player.bacterium
        metrics = player.metrics

        atp_start = bacterium.atp

        current_tile = self.board.get_tile(
            bacterium.location
        )

        if current_tile is None:
            raise ValueError(
                f"Bacterium {bacterium.bacterium_id} "
                "is located outside the board."
            )

        environment = current_tile.environment

        environmental_event = self.environmental_engine.evaluate(
            bacterium,
            environment,
        )

        environmental_atp_change = 0.0
        environmental_fitness = {}

        if environmental_event is not None:

            environmental_atp_change = (
                environmental_event.actual_atp_change
            )

            environmental_fitness = (
                environmental_event.trait_fitness
            )

            metrics.record_atp_change(
                environmental_atp_change
            )

        movement_event = None

        survived_environment = self.necrosis_engine.evaluate(
            bacterium
        )

        if survived_environment:

            movement_event = self._apply_movement(
                player
            )

            if bacterium.alive:
                metrics.record_turn()

        mutation_events = (
            movement_event.mutation_results
            if movement_event is not None
            else []
        )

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

        metrics.record_observation(
            turn=self.round_number,
            atp_start=atp_start,
            environment=environment,
            environmental_fitness=environmental_fitness,
            environmental_atp_change=environmental_atp_change,

            movement_atp_cost=(
                movement_event.atp_spent
                if movement_event is not None
                else 0.0
            ),

            moved=(
                movement_event.moved
                if movement_event is not None
                else False
            ),

            environment_transitions=(
                len(movement_event.environment_transitions)
                if movement_event is not None
                else 0
            ),

            mutation_count=len(mutation_events),
            actual_trait_changes=actual_trait_changes,
            bacterium=bacterium,
        )

        metrics.update_final_state(bacterium)

    # --------------------------------------------------
    # GAME TERMINATION
    # --------------------------------------------------

    def _get_survivors(self):

        return [
            player
            for player in self.players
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

        # Initial survival checks

        for player in self.players:

            if not self.necrosis_engine.evaluate(
                player.bacterium
            ):

                player.metrics.update_final_state(
                    player.bacterium
                )

        # Record initial population

        self._record_population_state(0)

        # Main game loop

        while self.round_number <= self.max_turns:

            if self._check_termination():
                break

            for player in self.players:

                if not player.alive:
                    continue

                self._run_player_turn(player)

                if self._check_termination():
                    break

            # Record the population after this round

            self._record_population_state(
                self.round_number
            )

            if self._check_termination():
                break

            self.round_number += 1

        # Final metrics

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
                "name": player.bacterium.name,
                "strategy": player.controller.strategy_name,
                "lineage_id": player.lineage.lineage_id,

                "lineage_mutations": (
                    player.lineage.total_mutation_events
                ),

                "metrics": player.metrics.to_dict(),
            }

        winner_id = (
            self.winner.player_id
            if self.winner is not None
            else None
        )

        return {
            "seed": self.seed,

            "rounds_completed": min(
                self.round_number,
                self.max_turns,
            ),

            "max_turns": self.max_turns,
            "completed": self.completed,

            "winner": winner_id,

            "survivor_count": len(survivors),

            "survivors": [
                player.player_id
                for player in survivors
            ],

            "players": player_results,

            # New population-level history
            "population_history": self.population_history,

            # New individual-level history
            "player_history": {
                player.player_id: player.metrics.history
                for player in self.players
            },
        }
