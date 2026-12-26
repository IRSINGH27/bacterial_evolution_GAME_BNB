
from dataclasses import dataclass
from typing import Optional, Tuple

from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    RespirationStrategy,
    MovementStrategy,
    NutritionalStrategy,
    TraitSet,
)

Coordinate = Tuple[int, int]


@dataclass
class Bacterium:
    """One organism and its current individual game state."""

    bacterium_id: str
    name: str
    atp: float
    location: Coordinate
    traits: TraitSet

    # Evolutionary identity
    parent_id: Optional[str] = None
    generation: int = 0
    created_turn: int = 0

    # Survival state
    alive: bool = True
    death_reason: Optional[str] = None

    def __post_init__(self):

        if self.atp < 0:
            raise ValueError("Starting ATP cannot be negative.")

        if self.generation < 0:
            raise ValueError("Generation cannot be negative.")

        if self.created_turn < 0:
            raise ValueError("Created turn cannot be negative.")

        if self.parent_id is None and self.generation != 0:
            raise ValueError(
                "An organism without a parent must be generation 0."
            )

        if self.parent_id is not None and self.generation == 0:
            raise ValueError(
                "An organism with a parent must have generation > 0."
            )

        if self.atp == 0:
            self.alive = False
            self.death_reason = self.death_reason or "ATP depleted"

    def adjust_atp(self, amount: float) -> float:
        """Change ATP, clamp at zero, and return the actual change."""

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
        """Mark death from a cause other than ATP depletion."""

        if self.alive:
            self.alive = False
            self.death_reason = reason
            self.atp = 0.0

    # -----------------------------
    # SAVE / LOAD STATE
    # -----------------------------

    def get_save_state(self):

        return {
            "bacterium_id": self.bacterium_id,
            "name": self.name,
            "atp": self.atp,
            "location": list(self.location),
            "traits": self._serialize_traits(self.traits),
            "parent_id": self.parent_id,
            "generation": self.generation,
            "created_turn": self.created_turn,
            "alive": self.alive,
            "death_reason": self.death_reason,
        }

    @staticmethod
    def _serialize_traits(traits):

        return {
            "energy_source": traits.nutritional_strategy.energy_source.name,
            "carbon_source": traits.nutritional_strategy.carbon_source.name,
            "electron_donor": traits.nutritional_strategy.electron_donor.name,
            "respiration_strategy": traits.respiration_strategy.name,
            "movement_strategy": traits.movement_strategy.name,
        }

    @staticmethod
    def _deserialize_traits(data):

        nutritional = NutritionalStrategy(
            energy_source=EnergySource[data["energy_source"]],
            carbon_source=CarbonSource[data["carbon_source"]],
            electron_donor=ElectronDonor[data["electron_donor"]],
        )

        return TraitSet(
            nutritional_strategy=nutritional,
            respiration_strategy=RespirationStrategy[
                data["respiration_strategy"]
            ],
            movement_strategy=MovementStrategy[
                data["movement_strategy"]
            ],
        )

    @classmethod
    def from_save_state(cls, state):

        return cls(
            bacterium_id=state["bacterium_id"],
            name=state["name"],
            atp=state["atp"],
            location=tuple(state["location"]),
            traits=cls._deserialize_traits(state["traits"]),
            parent_id=state["parent_id"],
            generation=state["generation"],
            created_turn=state["created_turn"],
            alive=state["alive"],
            death_reason=state["death_reason"],
        )
