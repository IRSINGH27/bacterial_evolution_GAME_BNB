
import json
import random

from pathlib import Path
from dataclasses import dataclass, field

# ============================================================
# ENGINE IMPORTS
# ============================================================

from Engine.MapEngine.MapEngine import MapEngine

from Engine.OrganismEngine.OrganismEngine import OrganismEngine

from Engine.BioModel.MetabolismEngine import MetabolismEngine
from Engine.BioModel.LineageTrackEngine import LineageTrackEngine
from Engine.BioModel.ReplicationEngine import ReplicationEngine

from Engine.PopulationEngine.PopulationEngine import PopulationEngine

from Engine.MovementEngine.MovementEngine import MovementEngine

from Engine.InteractionEngine.InteractionEngine import InteractionEngine


# ============================================================
# PLAYER
# ============================================================

@dataclass
class Player:

    player_id: str
    name: str
    controller: str

    organism_ids: list = field(default_factory=list)

    @property
    def is_human(self):
        return self.controller == "human"


# ============================================================
# GAME SESSION
# ============================================================

@dataclass
class GameSession:

    seed: int

    map_engine: object
    board: object

    organism_engine: object
    metabolism_engine: object

    lineage_engine: object
    population_engine: object

    replication_engine: object
    movement_engine: object
    interaction_engine: object

    players: list
    owner_by_organism: dict

    turn: int = 0

    # --------------------------------------------------------
    # PLAYER ACCESS
    # --------------------------------------------------------

    def get_player(self, player_id):

        for player in self.players:

            if player.player_id == player_id:
                return player

        return None

    # --------------------------------------------------------
    # ORGANISM OWNERSHIP
    # --------------------------------------------------------

    def get_organism_owner(self, organism_id):

        player_id = self.owner_by_organism.get(organism_id)

        if player_id is None:
            return None

        return self.get_player(player_id)

    def assign_ownership(self, organism_id, player_id):

        player = self.get_player(player_id)

        if player is None:
            raise ValueError(
                f"Unknown player: {player_id}"
            )

        self.owner_by_organism[organism_id] = player_id

        if organism_id not in player.organism_ids:
            player.organism_ids.append(organism_id)

    def remove_ownership(self, organism_id):

        player_id = self.owner_by_organism.pop(
            organism_id,
            None
        )

        if player_id is None:
            return

        player = self.get_player(player_id)

        if player and organism_id in player.organism_ids:
            player.organism_ids.remove(organism_id)

    # --------------------------------------------------------
    # POPULATION ACCESS
    # --------------------------------------------------------

    def get_player_living_organisms(self, player_id):

        player = self.get_player(player_id)

        if player is None:
            return []

        living = []

        for organism_id in player.organism_ids:

            organism = self._get_organism(organism_id)

            if organism is not None and organism.alive:
                living.append(organism)

        return living

    def _get_organism(self, organism_id):

        # PopulationEngine API compatibility.
        # Adjust this method if your population storage
        # uses a different attribute or accessor.

        if hasattr(self.population_engine, "get_organism"):
            return self.population_engine.get_organism(
                organism_id
            )

        organisms = getattr(
            self.population_engine,
            "organisms",
            None
        )

        if isinstance(organisms, dict):
            return organisms.get(organism_id)

        return None

    # --------------------------------------------------------
    # GAME OVERVIEW
    # --------------------------------------------------------

    def display_overview(self):

        print("\n" + "=" * 55)
        print("              BACTERIAL EVOLUTION")
        print("=" * 55)

        print(f"Seed: {self.seed}")
        print(f"Tiles: {len(self.board.tiles)}")
        print(f"Players: {len(self.players)}")

        print("\nPLAYER INFORMATION")
        print("-" * 55)

        for player in self.players:

            organisms = self.get_player_living_organisms(
                player.player_id
            )

            print(
                f"{player.player_id} | "
                f"{player.name} | "
                f"{player.controller.upper()} | "
                f"Organisms: {len(organisms)}"
            )

        print("=" * 55)


# ============================================================
# GAME SETUP
# ============================================================

class GameSetup:

    VALID_CONTROLLERS = {"human", "bot"}

    MIN_PLAYERS = 2
    MAX_PLAYERS = 4

    DEFAULT_CONFIG_PATH = (
        Path(__file__).resolve().parent
        / "config"
        / "game_config.json"
    )

    # --------------------------------------------------------
    # INITIALIZATION
    # --------------------------------------------------------

    def __init__(self, config_path=None):

        self.config_path = Path(
            config_path or self.DEFAULT_CONFIG_PATH
        )

        self.config = self.load_config()

        game_config = self.config["game"]

        self.tile_count = game_config["tile_count"]

        self.initial_energy = float(
            game_config["initial_energy"]
        )

        self.seed = game_config["seed"]

        self.rng = random.Random(self.seed)

        self.validate_game_settings()

    # --------------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------------

    def load_config(self):

        if not self.config_path.exists():

            raise FileNotFoundError(
                f"Game configuration not found: "
                f"{self.config_path}"
            )

        with open(
            self.config_path,
            "r",
            encoding="utf-8"
        ) as file:

            config = json.load(file)

        if not isinstance(config, dict):
            raise ValueError(
                "Configuration must be a JSON object."
            )

        if "game" not in config:
            raise ValueError(
                "Configuration must contain a 'game' section."
            )

        return config

    # --------------------------------------------------------
    # VALIDATE GAME SETTINGS
    # --------------------------------------------------------

    def validate_game_settings(self):

        if (
            not isinstance(self.tile_count, int)
            or isinstance(self.tile_count, bool)
            or self.tile_count <= 0
        ):

            raise ValueError(
                "tile_count must be a positive integer."
            )

        if self.initial_energy < 0:

            raise ValueError(
                "initial_energy cannot be negative."
            )

        if self.seed is not None:

            if not isinstance(self.seed, int):
                raise ValueError(
                    "seed must be an integer or null."
                )

            if not 0 <= self.seed <= 2**32 - 1:

                raise ValueError(
                    "Invalid seed."
                )

    # --------------------------------------------------------
    # VALIDATE PLAYERS
    # --------------------------------------------------------

    def validate_players(self, player_configs):

        if not isinstance(player_configs, list):

            raise ValueError(
                "Player configurations must be a list."
            )

        if not (
            self.MIN_PLAYERS
            <= len(player_configs)
            <= self.MAX_PLAYERS
        ):

            raise ValueError(
                f"Game requires {self.MIN_PLAYERS} to "
                f"{self.MAX_PLAYERS} players."
            )

        if self.tile_count < len(player_configs):

            raise ValueError(
                "Map must contain at least one tile per player."
            )

        validated = []

        for index, config in enumerate(player_configs):

            if not isinstance(config, dict):

                raise ValueError(
                    "Each player configuration must be a dictionary."
                )

            name = str(
                config.get(
                    "name",
                    f"Player {index + 1}"
                )
            ).strip()

            controller = str(
                config.get(
                    "controller",
                    "bot"
                )
            ).lower().strip()

            if not name:

                raise ValueError(
                    "Player name cannot be empty."
                )

            if controller not in self.VALID_CONTROLLERS:

                raise ValueError(
                    f"Invalid controller type: {controller}"
                )

            validated.append({
                "player_id": f"P{index + 1}",
                "name": name,
                "controller": controller
            })

        return validated

    # --------------------------------------------------------
    # BUILD GAME
    # --------------------------------------------------------

    def create_game(self, player_configs):

        player_configs = self.validate_players(
            player_configs
        )

        # Generate a random seed if configuration uses null.
        if self.seed is None:

            self.seed = random.SystemRandom().randint(
                0,
                2**32 - 1
            )

            self.rng = random.Random(self.seed)

        print("\nGenerating environment map...")

        map_engine = MapEngine(
            seed=self.seed
        )

        board = map_engine.generate_map(
            self.tile_count
        )

        print("Initializing biological engines...")

        organism_engine = OrganismEngine(
            initial_energy=self.initial_energy,
            seed=self.seed
        )

        metabolism_engine = MetabolismEngine(
            organism_engine=organism_engine
        )

        lineage_engine = LineageTrackEngine()

        population_engine = PopulationEngine(
            lineage_engine=lineage_engine,
            board=board
        )

        replication_engine = ReplicationEngine(
            organism_engine=organism_engine,
            metabolism_engine=metabolism_engine,
            lineage_engine=lineage_engine,
            seed=self.seed,
            population_engine=population_engine
        )

        movement_engine = MovementEngine(
            population_engine=population_engine,
            board=board,
            seed=self.seed
        )

        interaction_engine = InteractionEngine(
            metabolism_engine=metabolism_engine,
            seed=self.seed
        )

        # ----------------------------------------------------
        # CREATE PLAYERS
        # ----------------------------------------------------

        players = [

            Player(
                player_id=config["player_id"],
                name=config["name"],
                controller=config["controller"]
            )

            for config in player_configs
        ]

        # ----------------------------------------------------
        # STARTING POSITIONS
        # ----------------------------------------------------

        available_positions = list(
            board.tiles.keys()
        )

        if len(available_positions) < len(players):

            raise RuntimeError(
                "Not enough map tiles for starting players."
            )

        starting_positions = self.rng.sample(
            available_positions,
            len(players)
        )

        # ----------------------------------------------------
        # CREATE STARTING ORGANISMS
        # ----------------------------------------------------

        print("Creating starting organisms...")

        owner_by_organism = {}

        for player, position in zip(
            players,
            starting_positions
        ):

            organism = organism_engine.create_organism()

            population_engine.register_organism(
                organism,
                position=position
            )

            owner_by_organism[
                organism.organism_id
            ] = player.player_id

            player.organism_ids.append(
                organism.organism_id
            )

        # ----------------------------------------------------
        # CREATE GAME SESSION
        # ----------------------------------------------------

        session = GameSession(

            seed=self.seed,

            map_engine=map_engine,
            board=board,

            organism_engine=organism_engine,
            metabolism_engine=metabolism_engine,

            lineage_engine=lineage_engine,
            population_engine=population_engine,

            replication_engine=replication_engine,
            movement_engine=movement_engine,
            interaction_engine=interaction_engine,

            players=players,
            owner_by_organism=owner_by_organism
        )

        # ----------------------------------------------------
        # VALIDATE POPULATION
        # ----------------------------------------------------

        validation = population_engine.validate_population()

        if not validation["valid"]:

            raise RuntimeError(
                "Population validation failed: "
                + "; ".join(validation["errors"])
            )

        print("Game setup complete.")

        return session
