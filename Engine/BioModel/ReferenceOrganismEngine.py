
import csv
import json

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from Engine.OrganismEngine.CostEngine import CostEngine


@dataclass
class ReferenceGene:
    category: str
    trait: str
    ideal_sequence: str
    binary_sequence: str


@dataclass
class ReferenceOrganismReport:
    environment: str
    genes: list
    gene_count: int
    total_ideal_sequence_length: int
    codon_size: int
    reference_genome_length: int
    reference_genome_cost: Decimal
    reference_translation_cost: Decimal
    total_reference_cost: Decimal


class ReferenceOrganismEngine:

    def __init__(
        self,
        fitness_path=None,
        traits_path=None,
        codon_table_path=None,
        cost_config_path=None
    ):

        engine_root = Path(__file__).parent.parent

        if fitness_path is None:
            fitness_path = (
                Path(__file__).parent
                / "config"
                / "enviroments_fitness.tsv"
            )

        if traits_path is None:
            traits_path = (
                engine_root
                / "OrganismEngine"
                / "config"
                / "traits.json"
            )

        if codon_table_path is None:
            codon_table_path = (
                engine_root
                / "OrganismEngine"
                / "config"
                / "codon_table.json"
            )

        self.fitness_path = Path(fitness_path)
        self.traits_path = Path(traits_path)
        self.codon_table_path = Path(codon_table_path)

        self.cost_engine = CostEngine(
            config_path=cost_config_path
        )

        self.traits_data = self.load_traits()
        self.codon_data = self.load_codon_table()
        self.fitness_table = self.load_fitness_table()

        self.codon_size = self.codon_data["codon_size"]

        self.start_codon = self.codon_data["start_codon"]
        self.stop_codon = self.codon_data["stop_codon"]

        self.symbol_to_codon = self.build_symbol_to_codon()

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    def load_traits(self):

        with open(
            self.traits_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    def load_codon_table(self):

        with open(
            self.codon_table_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    def load_fitness_table(self):

        fitness_table = {}

        with open(
            self.fitness_path,
            "r",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(
                file,
                delimiter="\t"
            )

            required_columns = {
                "trait_category",
                "trait"
            }

            if not required_columns.issubset(reader.fieldnames):
                raise ValueError(
                    "Fitness table is missing required columns."
                )

            environments = [
                column
                for column in reader.fieldnames
                if column not in required_columns
            ]

            for row in reader:

                category = row["trait_category"]
                trait = row["trait"]

                key = (category, trait)

                if key in fitness_table:
                    raise ValueError(
                        f"Duplicate fitness entry: {key}"
                    )

                fitness_table[key] = {}

                for environment in environments:

                    sign = int(row[environment])

                    if sign not in (-1, 0, 1):
                        raise ValueError(
                            f"Invalid fitness sign for {key} "
                            f"in {environment}: {sign}"
                        )

                    fitness_table[key][environment] = sign

        return fitness_table

    def build_symbol_to_codon(self):

        symbol_to_codon = {}

        for codon, symbol in self.codon_data["codon_table"].items():

            if symbol not in symbol_to_codon:
                symbol_to_codon[symbol] = codon

        return symbol_to_codon

    # --------------------------------------------------
    # REFERENCE GENE CONSTRUCTION
    # --------------------------------------------------

    def get_positive_traits(self, environment):

        positive_traits = []

        for (category, trait), fitness in self.fitness_table.items():

            if environment not in fitness:
                raise ValueError(
                    f"Unknown environment: {environment}"
                )

            if fitness[environment] == 1:

                positive_traits.append({
                    "category": category,
                    "trait": trait
                })

        return positive_traits

    def get_ideal_sequence(self, category, trait):

        try:
            ideal_forms = self.traits_data[category][trait]

        except KeyError:
            raise ValueError(
                f"Missing ideal sequence for "
                f"{category}: {trait}"
            )

        if not ideal_forms:
            raise ValueError(
                f"No ideal sequence available for "
                f"{category}: {trait}"
            )

        if isinstance(ideal_forms, list):
            ideal_sequence = ideal_forms[0]
        else:
            ideal_sequence = ideal_forms

        if not isinstance(ideal_sequence, str):
            raise TypeError(
                f"Ideal sequence must be a string: "
                f"{category}: {trait}"
            )

        return ideal_sequence

    def encode_sequence(self, ideal_sequence):

        encoded_sequence = []

        for symbol in ideal_sequence:

            if symbol not in self.symbol_to_codon:
                raise ValueError(
                    f"No codon available for symbol: {symbol}"
                )

            encoded_sequence.append(
                self.symbol_to_codon[symbol]
            )

        return (
            self.start_codon
            + "".join(encoded_sequence)
            + self.stop_codon
        )

    def construct_reference_genes(self, environment):

        positive_traits = self.get_positive_traits(environment)

        reference_genes = []

        for trait_data in positive_traits:

            category = trait_data["category"]
            trait = trait_data["trait"]

            ideal_sequence = self.get_ideal_sequence(
                category,
                trait
            )

            binary_sequence = self.encode_sequence(
                ideal_sequence
            )

            reference_genes.append(
                ReferenceGene(
                    category=category,
                    trait=trait,
                    ideal_sequence=ideal_sequence,
                    binary_sequence=binary_sequence
                )
            )

        return reference_genes

    # --------------------------------------------------
    # REFERENCE COST CALCULATION
    # --------------------------------------------------

    def calculate_reference_costs(self, reference_genes):

        total_ideal_sequence_length = sum(
            len(gene.ideal_sequence)
            for gene in reference_genes
        )

        reference_genome_length = sum(
            len(gene.binary_sequence)
            for gene in reference_genes
        )

        genome_config = self.cost_engine.config["genome"]

        reference_genome_cost = (
            Decimal(total_ideal_sequence_length)
            * Decimal(self.codon_size)
            * genome_config["cost_per_bit"]
            * genome_config["cost_fraction"]
        )

        translation_genes = [
            SimpleNamespace(
                translated_sequence=gene.ideal_sequence
            )
            for gene in reference_genes
        ]

        _, reference_translation_cost = (
            self.cost_engine.calculate_translation_cost(
                translation_genes
            )
        )

        total_reference_cost = (
            reference_genome_cost
            + reference_translation_cost
        )

        return {
            "total_ideal_sequence_length":
                total_ideal_sequence_length,

            "reference_genome_length":
                reference_genome_length,

            "reference_genome_cost":
                reference_genome_cost,

            "reference_translation_cost":
                reference_translation_cost,

            "total_reference_cost":
                total_reference_cost
        }

    # --------------------------------------------------
    # MAIN INTERFACE
    # --------------------------------------------------

    def create_reference_organism(self, environment):

        available_environments = {
            environment_name
            for fitness in self.fitness_table.values()
            for environment_name in fitness
        }

        if environment not in available_environments:
            raise ValueError(
                f"Unknown environment: {environment}"
            )

        reference_genes = self.construct_reference_genes(
            environment
        )

        costs = self.calculate_reference_costs(
            reference_genes
        )

        return ReferenceOrganismReport(
            environment=environment,
            genes=reference_genes,
            gene_count=len(reference_genes),
            total_ideal_sequence_length=(
                costs["total_ideal_sequence_length"]
            ),
            codon_size=self.codon_size,
            reference_genome_length=(
                costs["reference_genome_length"]
            ),
            reference_genome_cost=(
                costs["reference_genome_cost"]
            ),
            reference_translation_cost=(
                costs["reference_translation_cost"]
            ),
            total_reference_cost=(
                costs["total_reference_cost"]
            )
        )


# --------------------------------------------------
# TEST
# --------------------------------------------------

if __name__ == "__main__":

    engine = ReferenceOrganismEngine()

    environments = [
        "deep_sea",
        "open_ocean",
        "shallow_ocean",
        "island"
    ]

    for environment in environments:

        report = engine.create_reference_organism(
            environment
        )

        print("\n===================================")
        print(f"REFERENCE ORGANISM: {report.environment}")
        print("===================================")

        print("Gene count:", report.gene_count)

        print(
            "Total ideal sequence length:",
            report.total_ideal_sequence_length
        )

        print("Codon size:", report.codon_size)

        print(
            "Reference genome length:",
            report.reference_genome_length
        )

        print(
            "Reference genome cost:",
            report.reference_genome_cost
        )

        print(
            "Reference translation cost:",
            report.reference_translation_cost
        )

        print(
            "Total reference cost:",
            report.total_reference_cost
        )

        print("\nREFERENCE GENES")

        for gene in report.genes:

            print(
                f"{gene.category} | "
                f"{gene.trait} | "
                f"Length: {len(gene.ideal_sequence)}"
            )
