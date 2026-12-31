
import random
from copy import deepcopy
from dataclasses import dataclass

from config.game_config import validate_game_config

from world.map_generator import MapGenerator

from mechanics.environmental_effect import EnvironmentalEffectEngine
from mechanics.necrosis import NecrosisEngine
from mechanics.cooperation import CooperationEngine

from interface.board_renderer import BoardRenderer

from utils.game_history import GameHistory

from game.player_factory import create_player
from game.player_restoration import restore_player
from game.game_serialization import validate_loaded_game
from game.cooperation_handler import CooperationHandler
from game.history_recorder import record_death_if_needed


PLAYER_COUNT_MIN = 2
PLAYER_COUNT_MAX = 4
MAX_SEED = 2**32 - 1


@dataclass
class GameSession:
    game_config: dict
    seed: int
    board: object
    players: list
    history: GameHistory
    round_number: int
    current_player_index: int
    environmental_engine: EnvironmentalEffectEngine
    necrosis_engine: NecrosisEngine
    cooperation_engine: CooperationEngine
    cooperation_handler: CooperationHandler
    renderer: BoardRenderer


class GameSetup:

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    @staticmethod
    def prepare_seed(game_config):

        game_section = game_config.get("game")

        if not isinstance(game_section, dict):
            raise ValueError("Game configuration is invalid.")

        seed = game_section.get("seed")

        if seed is None:
            seed = random.SystemRandom().randint(
                0,
                MAX_SEED,
            )

            game_section["seed"] = seed

        if (
            not isinstance(seed, int)
            or isinstance(seed, bool)
            or not 0 <= seed <= MAX_SEED
        ):
            raise ValueError(
                f"World seed must be between 0 and {MAX_SEED}."
            )

        return seed

    @staticmethod
    def validate_configuration(game_config):

        validate_game_config(game_config)

        game_section = game_config["game"]

        player_count = game_section["player_count"]
        map_size = game_section["map_size"]

        if not PLAYER_COUNT_MIN <= player_count <= PLAYER_COUNT_MAX:
            raise ValueError(
                "Player count must be between 2 and 4."
            )

        if map_size < player_count:
            raise ValueError(
                "Map size must be at least equal to player count."
            )

    # --------------------------------------------------
    # SHARED SYSTEMS
    # --------------------------------------------------

    @staticmethod
    def create_shared_systems(game_config, seed):

        environmental_engine = EnvironmentalEffectEngine()

        environmental_engine.multiplier = (
            game_config["environmental_effect"]
            ["atp_fitness_multiplier"]
        )

        necrosis_engine = NecrosisEngine()

        cooperation_config = game_config["cooperation"]

        cooperation_engine = CooperationEngine(
            config=cooperation_config,
            seed=seed,
            necrosis_engine=necrosis_engine,
        )

        cooperation_handler = CooperationHandler(
            config=cooperation_config,
            seed=seed,
        )

        renderer = BoardRenderer()

        return (
            environmental_engine,
            necrosis_engine,
            cooperation_engine,
            cooperation_handler,
            renderer,
        )

    # --------------------------------------------------
    # PLAYER INPUT
    # --------------------------------------------------

    @staticmethod
    def create_player_name(player_number):

        while True:

            name = input(
                f"\nEnter name for Player {player_number} "
                f"(blank for Player {player_number}): "
            ).strip()

            if not name:
                return f"Player {player_number}"

            if len(name) <= 30:
                return name

            print("Player name must be 30 characters or fewer.")

    @staticmethod
    def choose_player_type(player_name):

        while True:

            print(f"\n========== {player_name}: PLAYER TYPE ==========")
            print("1. Human")
            print("2. Bot")

            choice = input("Choose player type: ").strip()

            if choice == "1":
                return "human"

            if choice == "2":
                return "bot"

            print("Enter 1 or 2.")

    @staticmethod
    def choose_bot_strategy():

        strategies = {
            "1": "random",
            "2": "survival",
            "3": "explorer",
            "4": "adaptive",
        }

        while True:

            print("\n========== BOT STRATEGY ==========")
            print("1. Random")
            print("2. Survival")
            print("3. Explorer")
            print("4. Adaptive")

            choice = input("Choose bot strategy: ").strip()

            if choice in strategies:
                return strategies[choice]

            print("Enter a number between 1 and 4.")

    @staticmethod
    def create_lineage_name(player_name):

        while True:

            name = input(
                f"Enter lineage name for {player_name}: "
            ).strip()

            if name:
                return name

            print("Lineage name cannot be empty.")

    # --------------------------------------------------
    # NEW GAME
    # --------------------------------------------------

    @classmethod
    def create_new_game(cls, game_config):

        game_config = deepcopy(game_config)

        seed = cls.prepare_seed(game_config)

        cls.validate_configuration(game_config)

        game_section = game_config["game"]

        map_size = game_section["map_size"]
        player_count = game_section["player_count"]
        starting_atp = game_section["starting_atp"]

        mutation_config = game_config["mutation"]

        atp_multiplier = (
            game_config["environmental_effect"]
            ["atp_fitness_multiplier"]
        )

        (
            environmental_engine,
            necrosis_engine,
            cooperation_engine,
            cooperation_handler,
            renderer,
        ) = cls.create_shared_systems(
            game_config,
            seed,
        )

        print("\n========== GENERATING WORLD ==========")
        print(f"World generation seed: {seed}")

        map_generator = MapGenerator(seed=seed)

        board = map_generator.generate(
            tile_count=map_size,
        )

        game_random = random.Random(seed)

        starting_locations = game_random.sample(
            list(board.tiles.keys()),
            player_count,
        )

        players = []

        for index in range(player_count):

            player_number = index + 1

            player_name = cls.create_player_name(
                player_number,
            )

            player_type = cls.choose_player_type(
                player_name,
            )

            bot_strategy = "random"

            if player_type == "bot":
                bot_strategy = cls.choose_bot_strategy()

            lineage_name = cls.create_lineage_name(
                player_name,
            )

            player = create_player(
                player_number=player_number,
                player_name=player_name,
                lineage_name=lineage_name,
                starting_location=starting_locations[index],
                starting_atp=starting_atp,
                game_random=game_random,
                mutation_config=mutation_config,
                atp_multiplier=atp_multiplier,
                necrosis_engine=necrosis_engine,
                player_type=player_type,
                bot_strategy=bot_strategy,
            )

            players.append(player)

        history = GameHistory()

        for player in players:

            if not necrosis_engine.evaluate(player.bacterium):

                record_death_if_needed(
                    history,
                    player,
                    turn=1,
                )

        return GameSession(
            game_config=game_config,
            seed=seed,
            board=board,
            players=players,
            history=history,
            round_number=1,
            current_player_index=0,
            environmental_engine=environmental_engine,
            necrosis_engine=necrosis_engine,
            cooperation_engine=cooperation_engine,
            cooperation_handler=cooperation_handler,
            renderer=renderer,
        )

    # --------------------------------------------------
    # LOAD GAME
    # --------------------------------------------------

    @classmethod
    def load_game(cls, save_data):

        if not isinstance(save_data, dict):
            raise ValueError("Invalid save data.")

        schema_version = save_data.get("schema_version")

        if schema_version not in (2, 3):
            raise ValueError(
                f"Unsupported save schema: {schema_version}"
            )

        game_config = save_data.get("game_config")

        if not isinstance(game_config, dict):
            raise ValueError(
                "Saved game configuration is missing or invalid."
            )

        game_config = deepcopy(game_config)

        cls.validate_configuration(game_config)

        seed = game_config["game"].get("seed")

        if (
            not isinstance(seed, int)
            or isinstance(seed, bool)
            or not 0 <= seed <= MAX_SEED
        ):
            raise ValueError("Invalid saved world seed.")

        (
            environmental_engine,
            necrosis_engine,
            cooperation_engine,
            cooperation_handler,
            renderer,
        ) = cls.create_shared_systems(
            game_config,
            seed,
        )

        board = validate_loaded_game(
            save_data,
            game_config,
        )

        mutation_config = game_config["mutation"]

        atp_multiplier = (
            game_config["environmental_effect"]
            ["atp_fitness_multiplier"]
        )

        players = [
            restore_player(
                player_data=player_data,
                mutation_config=mutation_config,
                atp_multiplier=atp_multiplier,
                necrosis_engine=necrosis_engine,
            )
            for player_data in save_data["players"]
        ]

        history = GameHistory()

        history.load_save_state(
            save_data.get(
                "history",
                {"events": []},
            )
        )

        for player in players:

            if player.bacterium.location not in board.tiles:
                raise ValueError(
                    f"{player.name}'s bacterium is outside "
                    f"the saved board: {player.bacterium.location}"
                )

        return GameSession(
            game_config=game_config,
            seed=seed,
            board=board,
            players=players,
            history=history,
            round_number=save_data["round"],
            current_player_index=save_data["current_player_index"],
            environmental_engine=environmental_engine,
            necrosis_engine=necrosis_engine,
            cooperation_engine=cooperation_engine,
            cooperation_handler=cooperation_handler,
            renderer=renderer,
        )
