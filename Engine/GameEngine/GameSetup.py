
class GameSetup:

    VALID_CONTROLLERS = {"human", "bot"}

    MIN_PLAYERS = 2
    MAX_PLAYERS = 4

    DEFAULT_CONFIG_PATH = (
        Path(__file__).resolve().parent
        / "config"
        / "game_config.json"
    )

    def __init__(self, config_path=None):

        self.config_path = Path(
            config_path or self.DEFAULT_CONFIG_PATH
        )

        self.config = self.load_config()

        game_config = self.config["game"]

        self.tile_count = game_config["tile_count"]
        self.initial_energy = float(game_config["initial_energy"])
        self.seed = game_config["seed"]

        self.rng = random.Random(self.seed)

        self.validate_game_settings()

    # --------------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------------

    def load_config(self):

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Game configuration not found: {self.config_path}"
            )

        with open(self.config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        if not isinstance(config, dict) or "game" not in config:
            raise ValueError(
                "Configuration must contain a 'game' section."
            )

        return config

    def validate_game_settings(self):

        if not isinstance(self.tile_count, int) or self.tile_count <= 0:
            raise ValueError("tile_count must be a positive integer.")

        if self.initial_energy < 0:
            raise ValueError("initial_energy cannot be negative.")

        if self.seed is not None:

            if not isinstance(self.seed, int):
                raise ValueError("seed must be an integer or null.")

            if not 0 <= self.seed <= 2**32 - 1:
                raise ValueError("Invalid seed.")

    # --------------------------------------------------------
    # PLAYER VALIDATION
    # --------------------------------------------------------

    def validate_players(self, player_configs):

        if not isinstance(player_configs, list):
            raise ValueError(
                "Player configurations must be a list."
            )

        if not self.MIN_PLAYERS <= len(player_configs) <= self.MAX_PLAYERS:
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
                config.get("name", f"Player {index + 1}")
            ).strip()

            controller = str(
                config.get("controller", "bot")
            ).lower().strip()

            if not name:
                raise ValueError("Player name cannot be empty.")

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

        player_configs = self.validate_players(player_configs)

        print("\nGenerating environment map...")

        map_engine = MapEngine(seed=self.seed)

        board = map_engine.generate_map(self.tile_count)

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
        # PLAYERS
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

        available_positions = list(board.tiles.keys())

        starting_positions = self.rng.sample(
            available_positions,
            len(players)
        )

        # ----------------------------------------------------
        # STARTING ORGANISMS
        # ----------------------------------------------------

        print("Creating starting organisms...")

        owner_by_organism = {}

        for player, position in zip(players, starting_positions):

            organism = organism_engine.create_organism()

            population_engine.register_organism(
                organism,
                position=position
            )

            owner_by_organism[organism.organism_id] = player.player_id

            player.organism_ids.append(organism.organism_id)

        # ----------------------------------------------------
        # SESSION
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

        validation = population_engine.validate_population()

        if not validation["valid"]:
            raise RuntimeError(
                "Population validation failed: "
                + "; ".join(validation["errors"])
            )

        print("Game setup complete.")

        return session
