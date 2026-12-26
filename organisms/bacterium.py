from dataclasses import dataclass
from typing import Optional, Tuple

from organisms.traits import TraitSet

Coordinate = Tuple[int, int]


@dataclass
class Bacterium:
    """One organism and its current individual game state."""

    bacterium_id: str
    name: str
    atp: float
    location: Coordinate
    traits: TraitSet
    alive: bool = True
    death_reason: Optional[str] = None

    def __post_init__(self):
        if self.atp < 0:
            raise ValueError("Starting ATP cannot be negative.")
        if self.atp == 0:
            self.alive = False
            self.death_reason = self.death_reason or "ATP depleted"

    def adjust_atp(self, amount: float) -> float:
        """Change ATP, clamp at zero, and return the actual change.

        Positive values add ATP; negative values spend ATP. There is no upper
        ATP limit. Reaching zero marks the bacterium dead.
        """
        if not self.alive:
            return 0.0

        previous_atp = self.atp
        self.atp = max(0.0, self.atp + amount)
        actual_change = self.atp - previous_atp

        if self.atp == 0:
            self.alive = False
            self.death_reason = "ATP depleted"

        return actual_change

    def move_to(self, new_location: Coordinate) -> None:
        if not self.alive:
            raise RuntimeError("A dead bacterium cannot move.")
        self.location = new_location

    def replace_traits(self, new_traits: TraitSet) -> None:
        if not self.alive:
            raise RuntimeError("A dead bacterium cannot mutate.")
        self.traits = new_traits

    def kill(self, reason: str) -> None:
        """Mark death from a cause other than ATP depletion, e.g. necrosis."""
        if self.alive:
            self.alive = False
            self.death_reason = reason
            self.atp = 0.0
