
from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4


@dataclass
class Organism:

    # Identity
    organism_id: str = field(default_factory=lambda: str(uuid4()))
    parent_id: Optional[str] = None

    # Genetic information
    genome: str = ""
    genes: list = field(default_factory=list)

    # Phenotypic information
    traits: list = field(default_factory=list)

    # Energy reserve
    energy: float = 0.0

    # Lineage
    generation: int = 0

    # Viability
    alive: bool = True

    def __post_init__(self):

        if self.generation < 0:
            raise ValueError("Generation cannot be negative.")

        if self.energy < 0:
            raise ValueError("Energy cannot be negative.")

        if self.parent_id is None and self.generation != 0:
            raise ValueError(
                "An organism without a parent must be generation 0."
            )

        if self.parent_id is not None and self.generation == 0:
            raise ValueError(
                "An organism with a parent must have generation >= 1."
            )

    def die(self):
        self.alive = False

    def add_energy(self, amount: float):

        if amount < 0:
            raise ValueError("Energy addition cannot be negative.")

        if self.alive:
            self.energy += amount

    def consume_energy(self, amount: float):

        if amount < 0:
            raise ValueError("Energy consumption cannot be negative.")

        if not self.alive:
            return False

        if self.energy < amount:
            return False

        self.energy -= amount
        return True

    def get_state(self):

        return {
            "organism_id": self.organism_id,
            "parent_id": self.parent_id,
            "genome": self.genome,
            "genes": self.genes,
            "traits": self.traits,
            "energy": self.energy,
            "generation": self.generation,
            "alive": self.alive
        }


if __name__ == "__main__":

    organism = Organism(
        genome="010101010101",
        energy=100.0
    )

    print("ORGANISM")
    print(organism.get_state())
