import random
from typing import Optional, Sequence

from organisms.traits import (
    MovementStrategy,
    NutritionalStrategy,
    TraitSet,
)


class TraitFactory:
    """Assigns initial traits from explicitly supplied trait options.

    The exact six nutritional profiles are intentionally supplied by the game
    configuration once their combinations have been finalized.
    """

    def __init__(
        self,
        nutritional_profiles: Sequence[NutritionalStrategy],
        seed: Optional[int] = None,
    ):
        if not nutritional_profiles:
            raise ValueError(
                "Provide the finalized nutritional strategy options before "
                "random trait assignment."
            )
        self.nutritional_profiles = tuple(nutritional_profiles)
        self.random = random.Random(seed)

    def create_random_traits(self) -> TraitSet:
        return TraitSet(
            nutritional_strategy=self.random.choice(self.nutritional_profiles),
            movement_strategy=self.random.choice(list(MovementStrategy)),
        )
