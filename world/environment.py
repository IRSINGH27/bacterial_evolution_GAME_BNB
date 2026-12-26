
import json
from enum import Enum
from pathlib import Path


# --------------------------------------------------
# ENVIRONMENT DATA
# --------------------------------------------------

class EnvironmentData:

    def __init__(
        self,
        key: str,
        symbol: str,
        display_name: str,
        description: str,
        generation_weight: float,
    ):
        self.key = key
        self.symbol = symbol
        self.display_name = display_name
        self.description = description
        self.generation_weight = generation_weight

    @classmethod
    def from_key(cls, key: str):
        for environment in Environment:
            if environment.key == key:
                return environment

        raise ValueError(f"Unknown environment: {key}")


# --------------------------------------------------
# LOAD ENVIRONMENTS
# --------------------------------------------------

def load_environments(config_path=None):

    if config_path is None:
        config_path = (
            Path(__file__).resolve().parents[1]
            / "data"
            / "enviroments.json"
        )

    config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(
            f"Environment configuration not found: {config_path}"
        )

    with config_path.open("r", encoding="utf-8") as file:
        config = json.load(file)

    environments = config.get("environments", [])

    if not environments:
        raise ValueError("No environments defined in JSON.")

    members = {}

    for item in environments:

        required_fields = {
            "id",
            "name",
            "symbol",
            "description",
            "generation_weight",
        }

        missing = required_fields - set(item)

        if missing:
            raise ValueError(
                f"Missing environment fields: {missing}"
            )

        key = item["id"]

        if not key or not key.replace("_", "").isalnum():
            raise ValueError(f"Invalid environment ID: {key}")

        member_name = key.upper()

        if member_name in members:
            raise ValueError(
                f"Duplicate environment ID: {key}"
            )

        weight = item["generation_weight"]

        if (
            not isinstance(weight, (int, float))
            or isinstance(weight, bool)
            or weight < 0
        ):
            raise ValueError(
                f"Invalid generation weight for environment: {key}"
            )

        members[member_name] = (
            key,
            item["symbol"],
            item["name"],
            item["description"],
            weight,
        )

    if sum(
        item["generation_weight"] for item in environments
    ) <= 0:
        raise ValueError(
            "Environment generation weights must sum to greater than zero."
        )

    return Enum(
        "Environment",
        members,
        type=EnvironmentData,
    )


# --------------------------------------------------
# CREATE ENVIRONMENT ENUM
# --------------------------------------------------

Environment = load_environments()
