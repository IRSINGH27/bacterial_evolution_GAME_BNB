
import json

from enum import Enum
from dataclasses import dataclass
from pathlib import Path


# --------------------------------------------------
# ENVIRONMENT DATA
# --------------------------------------------------

@dataclass(frozen=True)
class EnvironmentData:

    key: str
    display_name: str
    symbol: str
    description: str

    @classmethod
    def from_key(cls, key):

        if not isinstance(key, str):
            raise ValueError("Environment key must be a string.")

        key = key.lower()

        for environment in Environment:

            if environment.key == key:
                return environment

        raise ValueError(
            f"Unknown environment: {key}"
        )


# --------------------------------------------------
# ENVIRONMENT ENUM PROPERTIES
# --------------------------------------------------

class EnvironmentProperties:

    @property
    def key(self):
        return self.value.key

    @property
    def display_name(self):
        return self.value.display_name

    @property
    def symbol(self):
        return self.value.symbol

    @property
    def description(self):
        return self.value.description


# --------------------------------------------------
# ENVIRONMENT LOADER
# --------------------------------------------------

def load_environments():

    data_path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "enviroments.json"
    )

    if not data_path.exists():

        raise FileNotFoundError(
            f"Environment configuration not found: {data_path}"
        )

    with open(data_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(
            "Environment configuration must be a JSON object."
        )

    environment_list = data.get("environments")

    if not isinstance(environment_list, list) or not environment_list:

        raise ValueError(
            "Environment configuration must contain a non-empty "
            "'environments' list."
        )

    required_fields = {
        "id",
        "name",
        "symbol",
        "description"
    }

    environment_members = {}

    for item in environment_list:

        if not isinstance(item, dict):
            raise ValueError("Invalid environment definition.")

        missing = required_fields - set(item)

        if missing:

            raise ValueError(
                f"Missing environment fields: {missing}"
            )

        environment_id = item["id"]

        if not isinstance(environment_id, str) or not environment_id.strip():

            raise ValueError(
                "Environment ID must be a non-empty string."
            )

        environment_id = environment_id.strip().lower()

        if not environment_id.replace("_", "").isalnum():

            raise ValueError(
                f"Invalid environment ID: {environment_id}"
            )

        if environment_id in environment_members:

            raise ValueError(
                f"Duplicate environment ID: {environment_id}"
            )

        name = item["name"]
        symbol = item["symbol"]
        description = item["description"]

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Environment name cannot be empty.")

        if not isinstance(symbol, str) or len(symbol) != 1:
            raise ValueError(
                f"Environment symbol must be one character: {environment_id}"
            )

        if not isinstance(description, str):
            raise ValueError(
                f"Invalid description for environment: {environment_id}"
            )

        environment_data = EnvironmentData(
            key=environment_id,
            display_name=name,
            symbol=symbol,
            description=description
        )

        environment_members[environment_id.upper()] = environment_data

    # Dynamically construct the Enum.
    return Enum(
        "Environment",
        environment_members,
        type=EnvironmentProperties
    )


# --------------------------------------------------
# LOAD ENVIRONMENTS
# --------------------------------------------------

Environment = load_environments()
