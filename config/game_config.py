
import json
from copy import deepcopy
from pathlib import Path

from config.settings import SETTINGS


# --------------------------------------------------
# CONFIGURATION PATHS
# --------------------------------------------------

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

MUTATION_CONFIG_PATH = DATA_DIR / "mutation.json"


# --------------------------------------------------
# LOAD MUTATION CONFIGURATION
# --------------------------------------------------

def load_mutation_config():

    if not MUTATION_CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Mutation configuration not found: {MUTATION_CONFIG_PATH}"
        )

    with MUTATION_CONFIG_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


# --------------------------------------------------
# CREATE GAME CONFIGURATION
# --------------------------------------------------

def create_game_config(
    mode="Normal",
    overrides=None,
    player_count=None,
):

    if (
        not isinstance(player_count, int)
        or isinstance(player_count, bool)
        or not 2 <= player_count <= 4
    ):
        raise ValueError(
            "Player count must be an integer between 2 and 4."
        )

    mutation_config = load_mutation_config()

    config = {
        "mode": mode,

        "game": {
            "player_count": player_count,
            "map_size": SETTINGS["game"]["default_map_size"]["value"],
            "seed": SETTINGS["game"]["default_seed"]["value"],
            "starting_atp": 100,
            "max_turns": 100,
        },

        "environmental_effect": {
            "atp_fitness_multiplier": (
                SETTINGS["environmental_effect"]
                ["atp_fitness_multiplier"]["value"]
            ),
        },

        "mutation": mutation_config["mutation"],
    }

    # --------------------------------------------------
    # APPLY MODE OVERRIDES
    # --------------------------------------------------

    if overrides:

        for section, values in overrides.items():

            if section not in config:
                raise ValueError(
                    f"Unknown configuration section: {section}"
                )

            if section == "mode":
                config["mode"] = values
                continue

            if not isinstance(values, dict):
                raise ValueError(
                    f"Configuration section must be a dictionary: {section}"
                )

            if section not in ("game", "environmental_effect", "mutation"):
                raise ValueError(
                    f"Unsupported configuration section: {section}"
                )

            config[section].update(deepcopy(values))

    validate_game_config(config)

    return config


# --------------------------------------------------
# VALIDATE GAME CONFIGURATION
# --------------------------------------------------

def validate_game_config(config):

    if not isinstance(config, dict):
        raise ValueError("Game configuration must be a dictionary.")

    if not isinstance(config.get("mode"), str) or not config["mode"].strip():
        raise ValueError("Game mode must be a non-empty string.")

    game = config["game"]

    # --------------------------------------------------
    # PLAYER COUNT
    # --------------------------------------------------

    player_count = game["player_count"]

    if (
        not isinstance(player_count, int)
        or isinstance(player_count, bool)
        or not 2 <= player_count <= 4
    ):
        raise ValueError(
            "Player count must be an integer between 2 and 4."
        )

    # --------------------------------------------------
    # MAP SIZE
    # --------------------------------------------------

    if (
        not isinstance(game["map_size"], int)
        or isinstance(game["map_size"], bool)
        or game["map_size"] < 1
    ):
        raise ValueError("Map size must be a positive integer.")

    # --------------------------------------------------
    # STARTING ATP
    # --------------------------------------------------

    if (
        not isinstance(game["starting_atp"], (int, float))
        or isinstance(game["starting_atp"], bool)
        or game["starting_atp"] <= 0
    ):
        raise ValueError("Starting ATP must be positive.")

    # --------------------------------------------------
    # MAXIMUM TURNS
    # --------------------------------------------------

    if (
        not isinstance(game["max_turns"], int)
        or isinstance(game["max_turns"], bool)
        or game["max_turns"] < 1
    ):
        raise ValueError("Maximum turns must be a positive integer.")

    # --------------------------------------------------
    # ENVIRONMENTAL EFFECT
    # --------------------------------------------------

    multiplier = config["environmental_effect"]["atp_fitness_multiplier"]

    if (
        not isinstance(multiplier, (int, float))
        or isinstance(multiplier, bool)
        or multiplier < 0
    ):
        raise ValueError("ATP fitness multiplier must be non-negative.")

    # --------------------------------------------------
    # MUTATION CONFIGURATION
    # --------------------------------------------------

    mutation = config["mutation"]
    distribution = mutation["distribution"]

    if distribution["type"] != "poisson":
        raise ValueError("Unsupported mutation distribution.")

    if (
        not isinstance(distribution["lambda"], (int, float))
        or isinstance(distribution["lambda"], bool)
        or distribution["lambda"] <= 0
    ):
        raise ValueError("Mutation lambda must be greater than zero.")

    # --------------------------------------------------
    # RANDOM SEED
    # --------------------------------------------------

    if (
        game["seed"] is not None
        and (
            not isinstance(game["seed"], int)
            or isinstance(game["seed"], bool)
        )
    ):
        raise ValueError("Seed must be an integer or null.")

    return True


# --------------------------------------------------
# RESTORE CONFIGURATION FROM SAVE
# --------------------------------------------------

def load_game_config(saved_config):

    config = deepcopy(saved_config)

    validate_game_config(config)

    return config
