
from dataclasses import dataclass, field
from typing import List

from organisms.mutation import MutationEvent


@dataclass
class Lineage:
    """Tracks the identity and evolutionary history of a lineage."""

    lineage_id: str
    name: str
    founder_id: str
    created_turn: int = 0

    mutation_history: List[MutationEvent] = field(
        default_factory=list
    )

    def __post_init__(self):

        self.name = self.name.strip()

        if not self.name:
            raise ValueError("Lineage name cannot be empty.")

        if not self.lineage_id:
            raise ValueError("Lineage ID cannot be empty.")

        if not self.founder_id:
            raise ValueError("Founder ID cannot be empty.")

        if self.created_turn < 0:
            raise ValueError("Created turn cannot be negative.")

    # -----------------------------
    # MUTATION HISTORY
    # -----------------------------

    def record_mutation(self, event: MutationEvent) -> None:
        """Add a mutation event to the lineage history."""

        if not isinstance(event, MutationEvent):
            raise TypeError(
                "Lineage history requires a MutationEvent."
            )

        self.mutation_history.append(event)

    @property
    def total_mutation_events(self) -> int:
        return len(self.mutation_history)

    # -----------------------------
    # SAVE / LOAD STATE
    # -----------------------------

    def get_save_state(self):

        return {
            "lineage_id": self.lineage_id,
            "name": self.name,
            "founder_id": self.founder_id,
            "created_turn": self.created_turn,
            "mutation_history": [
                {
                    "bacterium_id": event.bacterium_id,
                    "turn": event.turn,
                    "magnitude": event.magnitude,
                    "affected_categories": event.affected_categories.copy(),
                    "changed_categories": event.changed_categories.copy(),
                    "details": event.details.copy(),
                    "old_traits": self._serialize_traits(
                        event.old_traits
                    ),
                    "new_traits": self._serialize_traits(
                        event.new_traits
                    ),
                }
                for event in self.mutation_history
            ],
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

        from organisms.traits import (
            EnergySource,
            CarbonSource,
            ElectronDonor,
            RespirationStrategy,
            MovementStrategy,
            NutritionalStrategy,
            TraitSet,
        )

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

    def load_save_state(self, state):

        if not isinstance(state, dict):
            raise ValueError("Invalid lineage save state.")

        self.lineage_id = state["lineage_id"]
        self.name = state["name"]
        self.founder_id = state["founder_id"]
        self.created_turn = state["created_turn"]

        self.__post_init__()

        mutation_history = state.get("mutation_history", [])

        if not isinstance(mutation_history, list):
            raise ValueError("Invalid lineage mutation history.")

        self.mutation_history = []

        for item in mutation_history:

            if not isinstance(item, dict):
                raise ValueError("Invalid mutation event in lineage.")

            event = MutationEvent(
                bacterium_id=item["bacterium_id"],
                turn=item["turn"],
                magnitude=item["magnitude"],
                affected_categories=item["affected_categories"].copy(),
                changed_categories=item.get(
                    "changed_categories",
                    [],
                ).copy(),
                details=item["details"].copy(),
                old_traits=self._deserialize_traits(item["old_traits"]),
                new_traits=self._deserialize_traits(item["new_traits"]),
            )

            self.mutation_history.append(event)
