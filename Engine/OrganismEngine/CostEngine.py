
import json
from pathlib import Path
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


THREE_PLACES = Decimal("0.001")


def round_cost(value: Decimal) -> Decimal:
    return value.quantize(THREE_PLACES, rounding=ROUND_HALF_UP)


@dataclass
class CostReport:
    genome_length: int
    genome_cost: Decimal
    translated_residues: int
    translation_cost: Decimal
    total_cost: Decimal


class CostEngine:
    def __init__(self, config_path=None):

        if config_path is None:
            config_path = Path(__file__).parent / "config" / "cost.json"

        self.config_path = Path(config_path)
        self.config = self.load_config()

    def load_config(self):
        with open(self.config_path, "r", encoding="utf-8") as file:
            return json.load(
                file,
                parse_float=Decimal,
                parse_int=Decimal
            )

    def calculate_genome_cost(self, genome_sequence: str) -> Decimal:

        if not all(base in "01" for base in genome_sequence):
            raise ValueError("Genome must contain only binary characters.")

        genome_config = self.config["genome"]

        cost = (
            Decimal(len(genome_sequence))
            * genome_config["cost_per_bit"]
            * genome_config["cost_fraction"]
        )

        return round_cost(cost)

    def calculate_translation_cost(self, genes: list):

        translated_residues = sum(
            len(gene.translated_sequence)
            for gene in genes
        )

        translation_config = self.config["translation"]

        cost = (
            Decimal(translated_residues)
            * translation_config["cost_per_residue"]
            * translation_config["cost_fraction"]
        )

        return translated_residues, round_cost(cost)

    def calculate_total_cost(self, genome_sequence: str, genes: list):

        genome_cost = self.calculate_genome_cost(genome_sequence)

        translated_residues, translation_cost = (
            self.calculate_translation_cost(genes)
        )

        total_cost = round_cost(genome_cost + translation_cost)

        return CostReport(
            genome_length=len(genome_sequence),
            genome_cost=genome_cost,
            translated_residues=translated_residues,
            translation_cost=translation_cost,
            total_cost=total_cost
        )


if __name__ == "__main__":
    from GeneticEngine import Genome

    genome_sequence = (
        "10101010"
        "1100"
        "000100100011"
        "1101"
        "10110101"
        "1100"
        "0001011001111010"
        "1101"
        "10101010"
    )

    genome = Genome(genome_sequence)
    genes = genome.find_genes()

    cost_engine = CostEngine()

    report = cost_engine.calculate_total_cost(
        genome_sequence,
        genes
    )

    print("\nCOST REPORT")
    print("Genome length:", report.genome_length)
    print("Genome cost:", f"{report.genome_cost:.3f}")
    print("Translated residues:", report.translated_residues)
    print("Translation cost:", f"{report.translation_cost:.3f}")
    print("Total cost:", f"{report.total_cost:.3f}")
