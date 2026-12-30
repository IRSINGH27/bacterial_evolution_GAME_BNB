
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

    Candidate fitness tables can be supplied independently
    for parameter optimization.
    """

    def __init__(
        self,
        game_config,
        bot_strategies=None,
        seed=None,
        fitness_table=None,
    ):

        # ------------------------------------------
        # VALIDATE CONFIGURATION
        # ------------------------------------------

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

        # ------------------------------------------
        # CANDIDATE FITNESS TABLE
        # ------------------------------------------

        self.fitness_table = copy_environmental_fitness(
            fitness_table
        )

        validate_fitness_signs(
            self.fitness_table
        )

        # ------------------------------------------
        # RANDOM SEED
        # ------------------------------------------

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

        # ------------------------------------------
        # BOT STRATEGIES
        # ------------------------------------------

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

        # ------------------------------------------
        # GAME STATE
        # ------------------------------------------

        self.round_number = 1
        self.players = []
        self.board = None
        self.winner = None
        self.completed = False
        self.results = None

        # ------------------------------------------
        # GAME ENGINES
        # ------------------------------------------

        self.environmental_engine = EnvironmentalEffectEngine(
            multiplier=self.atp_multiplier,
            fitness_table=self.fitness_table,
        )

        self.necrosis_engine = NecrosisEngine()

        # ------------------------------------------
        # INITIALIZE WORLD AND PLAYERS
        # ------------------------------------------

        self._initialize_world()
        self._initialize_players()

    # --------------------------------------------------
    # WORLD INITIALIZATION
    # --------------------------------------------------

    def _initialize_world(self):
        """Generate the board using the configured world seed."""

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
        """Create independent bacteria, lineages and bot engines."""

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

        # ------------------------------------------
        # GENERATE TRAITS
        # ------------------------------------------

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

        # ------------------------------------------
        # CREATE BACTERIUM
        # ------------------------------------------

        bacterium = Bacterium(
            bacterium_id=bacterium_id,
            name=f"Simulation Bacterium {player_number}",
            atp=self.starting_atp,
            location=starting_location,
            traits=traits,
            created_turn=0,
        )

        # ------------------------------------------
        # CREATE LINEAGE
        # ------------------------------------------

        lineage = Lineage(
            lineage_id=lineage_id,
            name=f"Simulation Lineage {player_number}",
            founder_id=bacterium_id,
            created_turn=0,
        )

        # ------------------------------------------
        # GENERATE INDEPENDENT SEEDS
        # ------------------------------------------

        mutation_seed = self.random.getrandbits(64)
        movement_seed = self.random.getrandbits(64)
        controller_seed = self.random.getrandbits(64)

        # ------------------------------------------
        # CREATE MUTATION ENGINE
        # ------------------------------------------

        mutation_engine = MutationEngine(
            seed=mutation_seed,
            config_data={
                "mutation": self.mutation_config
            },
        )

        # ------------------------------------------
        # CREATE MOVEMENT ENGINE
        # ------------------------------------------

        movement_engine = MovementEngine(
            seed=movement_seed,
            mutation_engine=mutation_engine,
            necrosis_engine=self.necrosis_engine,
        )

        # ------------------------------------------
        # CREATE BOT
        # ------------------------------------------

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

        # ------------------------------------------
        # INITIALIZE METRICS
        # ------------------------------------------

        metrics = SimulationMetrics(
            bacterium_id=bacterium_id,
            initial_atp=self.starting_atp,
        )

        metrics.update_final_state(bacterium)

        # ------------------------------------------
        # RETURN PLAYER
        # ------------------------------------------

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
    # ENVIRONMENTAL EFFECTS
    # --------------------------------------------------

    def _apply_environmental_effect(self, player):
        """Apply environmental ATP changes and check survival."""

        bacterium = player.bacterium

        current_tile = self.board.get_tile(
            bacterium.location
        )

        if current_tile is None:
            raise ValueError(
                f"Bacterium {bacterium.bacterium_id} "
                f"is located outside the board."
            )

        event = self.environmental_engine.evaluate(
            bacterium,
            current_tile.environment,
        )

        if event is not None:
            player.metrics.record_atp_change(
                event.actual_atp_change
            )

        if not self.necrosis_engine.evaluate(bacterium):

            player.metrics.update_final_state(
                bacterium
            )

            return False

        return True

    # --------------------------------------------------
    # MOVEMENT
    # --------------------------------------------------

    def _apply_movement(self, player):
        """Execute one bot movement decision."""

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
        """Execute one complete turn for a living bacterium."""

        if not player.alive:
            return

        survived_environment = (
            self._apply_environmental_effect(player)
        )

        if not survived_environment:
            return

        self._apply_movement(player)

        if player.alive:
            player.metrics.record_turn()

        player.metrics.update_final_state(
            player.bacterium
        )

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
        """Run the complete headless game."""

        if self.completed:
            return self.results

        # Initial survival check.

        for player in self.players:

            if not self.necrosis_engine.evaluate(
                player.bacterium
            ):

                player.metrics.update_final_state(
                    player.bacterium
                )

        # Main game loop.

        while self.round_number <= self.max_turns:

            if self._check_termination():
                break

            for player in self.players:

                if not player.alive:
                    continue

                self._run_player_turn(player)

                if self._check_termination():
                    break

            if self._check_termination():
                break

            self.round_number += 1

        # Final metrics.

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
        """Return a structured summary of the simulation."""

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
        }
