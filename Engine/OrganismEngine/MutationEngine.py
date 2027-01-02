
import json
import random

from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class MutationEvent:
    position: int
    mutation_type: str
    original_base: str
    mutated_base: str = ""


@dataclass
class MutationReport:
    original_sequence: str
    mutated_sequence: str
    events: list[MutationEvent] = field(default_factory=list)

    @property
    def mutation_count(self):
        return len(self.events)


class MutationEngine:

    def __init__(self, config_path=None, seed=None):

        if config_path is None:
            config_path = (
                Path(__file__).parent
                / "config"
                / "mutation.json"
            )

        self.config_path = Path(config_path)
        self.config = self.load_config()

        self.rng = random.Random(seed)

    def load_config(self):

        with open(self.config_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def validate(self, sequence):

        if not all(base in "01" for base in sequence):
            raise ValueError(
                "Genome must contain only binary characters."
            )

        return True

    def select_mutation_type(self):

        mutation_types = self.config[
            "point_mutation"
        ]["mutation_types"]

        types = list(mutation_types.keys())
        weights = list(mutation_types.values())

        return self.rng.choices(
            types,
            weights=weights,
            k=1
        )[0]

    def mutate(self, sequence):

        self.validate(sequence)

        mutation_config = self.config["point_mutation"]

        if not mutation_config["enabled"]:
            return MutationReport(
                original_sequence=sequence,
                mutated_sequence=sequence
            )

        mutation_rate = mutation_config["mutation_rate"]

        if not 0 <= mutation_rate <= 1:
            raise ValueError("Mutation rate must be between 0 and 1.")

        mutated_sequence = []
        events = []

        for position, base in enumerate(sequence):

            if self.rng.random() >= mutation_rate:
                mutated_sequence.append(base)
                continue

            mutation_type = self.select_mutation_type()

            if mutation_type == "substitution":

                new_base = "1" if base == "0" else "0"

                mutated_sequence.append(new_base)

                events.append(
                    MutationEvent(
                        position=position,
                        mutation_type="substitution",
                        original_base=base,
                        mutated_base=new_base
                    )
                )

            elif mutation_type == "insertion":

                inserted_base = self.rng.choice(["0", "1"])

                mutated_sequence.append(inserted_base)
                mutated_sequence.append(base)

                events.append(
                    MutationEvent(
                        position=position,
                        mutation_type="insertion",
                        original_base=base,
                        mutated_base=inserted_base
                    )
                )

            elif mutation_type == "deletion":

                events.append(
                    MutationEvent(
                        position=position,
                        mutation_type="deletion",
                        original_base=base
                    )
                )

            else:
                raise ValueError(
                    f"Unknown mutation type: {mutation_type}"
                )

        return MutationReport(
            original_sequence=sequence,
            mutated_sequence="".join(mutated_sequence),
            events=events
        )


if __name__ == "__main__":

    genome = "101010101100000100100011110110101010"

    engine = MutationEngine(seed=None)

    report = engine.mutate(genome)

    print("\nMUTATION REPORT")
    print("Original genome:", report.original_sequence)
    print("Mutated genome: ", report.mutated_sequence)
    print("Mutation count:", report.mutation_count)

    for event in report.events:
        print(
            f"Position: {event.position} | "
            f"Type: {event.mutation_type} | "
            f"Original: {event.original_base} | "
            f"New: {event.mutated_base}"
        )
