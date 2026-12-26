
import json
from pathlib import Path


# --------------------------------------------------
# LOAD CONFIGURATION
# --------------------------------------------------

CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "settings.json"
)


def load_settings(config_path=CONFIG_PATH):

    config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(
            f"Settings file not found: {config_path}"
        )

    with config_path.open("r", encoding="utf-8") as file:
        settings = json.load(file)

    required_settings = {
        "game": [
            "default_map_size",
            "default_seed",
        ],
        "environmental_effect": [
            "atp_fitness_multiplier",
        ],
    }

    for section, keys in required_settings.items():

        if section not in settings:
            raise ValueError(
                f"Missing settings section: {section}"
            )

        for key in keys:

            if key not in settings[section]:
                raise ValueError(
                    f"Missing setting: {section}.{key}"
                )

            if "value" not in settings[section][key]:
                raise ValueError(
                    f"Missing value for setting: {section}.{key}"
                )

            if "description" not in settings[section][key]:
                raise ValueError(
                    f"Missing description for setting: {section}.{key}"
                )

    map_size = settings["game"]["default_map_size"]["value"]

    if not isinstance(map_size, int) or isinstance(map_size, bool) or map_size < 1:
        raise ValueError("default_map_size must be a positive integer.")

    multiplier = settings["environmental_effect"]["atp_fitness_multiplier"]["value"]

    if (
        not isinstance(multiplier, (int, float))
        or isinstance(multiplier, bool)
        or multiplier < 0
    ):
        raise ValueError("atp_fitness_multiplier must be non-negative.")

    seed = settings["game"]["default_seed"]["value"]

    if seed is not None and not isinstance(seed, int):
        raise ValueError("default_seed must be an integer or null.")

    return settings


# --------------------------------------------------
# EXPOSE SETTINGS
# --------------------------------------------------

SETTINGS = load_settings()

DEFAULT_MAP_SIZE = SETTINGS["game"]["default_map_size"]["value"]
DEFAULT_SEED = SETTINGS["game"]["default_seed"]["value"]

ATP_FITNESS_MULTIPLIER = (
    SETTINGS["environmental_effect"]["atp_fitness_multiplier"]["value"]
)
