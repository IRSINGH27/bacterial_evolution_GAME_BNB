
import json
from copy import deepcopy
from pathlib import Path

from config.settings import SETTINGS


# --------------------------------------------------
# CONFIGURATION PATHS
# --------------------------------------------------

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

MUTATION_CONFIG_PATH = DATA_DIR / "mutation.json"
COOPERATION_CONFIG_PATH = DATA_DIR / "cooperation.json"


# --------------------------------------------------
# LOAD JSON CONFIGURATIONS
# --------------------------------------------------

def load_json_config(path, config_name):

    if not path.exists():
        raise FileNotFoundError(
            f"{config_name} configuration not found: {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_mutation_config():
    return load_json_config(
        MUTATION_CONFIG_PATH,
        "Mutation",
    )


def load_cooperation_config():
    return load_json_config(
        COOPERATION_CONFIG_PATH,
        "Cooperation",
    )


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
    cooperation_config = load_cooperation_config()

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

        "cooperation": cooperation_config["cooperation"],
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

            if section not in (
                "game",
                "environmental_effect",
                "mutation",
                "cooperation",
            ):
                raise ValueError(
                    f"Unsupported configuration section: {section}"
                )

            config[section].update(deepcopy(values))

    validate_game_config(config)

    return config


# --------------------------------------------------
# VALIDATION HELPERS
# --------------------------------------------------

def _validate_probability(value, name):

    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not 0 <= value <= 1
    ):
        raise ValueError(
            f"{name} must be between 0 and 1."
        )


def _validate_positive_number(value, name):

    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or value <= 0
    ):
        raise ValueError(
            f"{name} must be greater than zero."
        )


# --------------------------------------------------
# VALIDATE GAME CONFIGURATION
# --------------------------------------------------

def validate_game_config(config):

    if not isinstance(config, dict):
        raise ValueError(
            "Game configuration must be a dictionary."
        )

    if (
        not isinstance(config.get("mode"), str)
        or not config["mode"].strip()
    ):
        raise ValueError(
            "Game mode must be a non-empty string."
        )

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
        raise ValueError(
            "Map size must be a positive integer."
        )

    # --------------------------------------------------
    # STARTING ATP
    # --------------------------------------------------

    if (
        not isinstance(game["starting_atp"], (int, float))
        or isinstance(game["starting_atp"], bool)
        or game["starting_atp"] <= 0
    ):
        raise ValueError(
            "Starting ATP must be positive."
        )

    # --------------------------------------------------
    # MAXIMUM TURNS
    # --------------------------------------------------

    if (
        not isinstance(game["max_turns"], int)
        or isinstance(game["max_turns"], bool)
        or game["max_turns"] < 1
    ):
        raise ValueError(
            "Maximum turns must be a positive integer."
        )

    # --------------------------------------------------
    # ENVIRONMENTAL EFFECT
    # --------------------------------------------------

    multiplier = (
        config["environmental_effect"]
        ["atp_fitness_multiplier"]
    )

    if (
        not isinstance(multiplier, (int, float))
        or isinstance(multiplier, bool)
        or multiplier < 0
    ):
        raise ValueError(
            "ATP fitness multiplier must be non-negative."
        )

    # --------------------------------------------------
    # MUTATION CONFIGURATION
    # --------------------------------------------------

    mutation = config["mutation"]
    distribution = mutation["distribution"]

    if distribution["type"] != "poisson":
        raise ValueError(
            "Unsupported mutation distribution."
        )

    _validate_positive_number(
        distribution["lambda"],
        "Mutation lambda",
    )

    # --------------------------------------------------
    # COOPERATION CONFIGURATION
    # --------------------------------------------------

    cooperation = config["cooperation"]

    if not isinstance(cooperation["enabled"], bool):
        raise ValueError(
            "Cooperation enabled must be a boolean."
        )

    _validate_probability(
        cooperation["interaction_probability"],
        "Interaction probability",
    )

    _validate_probability(
        cooperation["cooperation_probability"],
        "Cooperation probability",
    )

    contribution_fraction = (
        cooperation["max_contribution_fraction"]
    )

    if (
        not isinstance(contribution_fraction, (int, float))
        or isinstance(contribution_fraction, bool)
        or not 0 < contribution_fraction <= 0.5
    ):
        raise ValueError(
            "Maximum contribution fraction must be greater than 0 "
            "and no greater than 0.5."
        )

    _validate_positive_number(
        cooperation["benefit_cost_ratio"],
        "Benefit-cost ratio",
    )

    max_interactions = (
        cooperation["max_interactions_per_bacterium_per_round"]
    )

    if (
        not isinstance(max_interactions, int)
        or isinstance(max_interactions, bool)
        or max_interactions < 1
    ):
        raise ValueError(
            "Maximum interactions per bacterium must be a positive integer."
        )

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
        raise ValueError(
            "Seed must be an integer or null."
        )

    return True


# --------------------------------------------------
# RESTORE CONFIGURATION FROM SAVE
# --------------------------------------------------

def load_game_config(saved_config):

    config = deepcopy(saved_config)

    validate_game_config(config)

    return config
