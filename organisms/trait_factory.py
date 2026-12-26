
import json
import random
from pathlib import Path
from typing import Optional, Sequence

from organisms.traits import (
    MovementStrategy,
    NutritionalStrategy,
    RespirationStrategy,
    TraitSet,
)


class TraitFactory:
    """Assigns initial bacterial traits using configured trait options."""

    def __init__(
        self,
        nutritional_profiles: Sequence[NutritionalStrategy],
        seed: Optional[int] = None,
        config_path: Optional[str] = None,
    ):

        if not nutritional_profiles:
            raise ValueError(
                "Provide the finalized nutritional strategy options."
            )

        self.nutritional_profiles = tuple(nutritional_profiles)
        self.random = random.Random(seed)

        if config_path is None:
            config_path = (
                Path(__file__).resolve().parents[1]
                / "data"
                / "traits.json"
            )

        self.config = self._load_config(config_path)

        self.respiration_options = self._load_enum_options(
            self.config,
            "respiration",
            RespirationStrategy,
        )

        self.movement_options = self._load_enum_options(
            self.config,
            "movement",
            MovementStrategy,
        )

    # -----------------------------
    # LOAD TRAIT CONFIGURATION
    # -----------------------------

    @staticmethod
    def _load_config(config_path):

        config_path = Path(config_path)

        if not config_path.exists():
            raise FileNotFoundError(
                f"Trait configuration not found: {config_path}"
            )

        with config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)

        if not isinstance(config, dict):
            raise ValueError("Trait configuration must be a JSON object.")

        return config

    @staticmethod
    def _load_enum_options(config, category, enum_class):

        options = config.get(category)

        if not isinstance(options, list) or not options:
            raise ValueError(
                f"Invalid or missing trait category: {category}"
            )

        try:
            return tuple(
                enum_class(option["id"])
                for option in options
            )

        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"Invalid {category} option in traits.json: {error}"
            ) from error

    # -----------------------------
    # CREATE RANDOM TRAITS
    # -----------------------------

    def create_random_traits(self) -> TraitSet:

        return TraitSet(
            nutritional_strategy=self.random.choice(
                self.nutritional_profiles
            ),
            respiration_strategy=self.random.choice(
                self.respiration_options
            ),
            movement_strategy=self.random.choice(
                self.movement_options
            ),
        )
