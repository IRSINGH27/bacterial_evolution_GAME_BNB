
import csv
import json

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .ReferenceOrganismEngine import ReferenceOrganismEngine


@dataclass
class TraitContribution:
    category: str
    trait: str
    sign: int
    similarity: float
    energy_contribution: float


@dataclass
class MetabolismReport:
    environment: str
    trait_contributions: list

    environmental_energy: float
    atp_multiplier: float
    atp_adjusted_energy: float

    genome_cost: Decimal
    translation_cost: Decimal
    maintenance_cost: Decimal

    reference_genome_cost: Decimal
    reference_translation_cost: Decimal
    reference_maintenance_cost: Decimal
    reference_environmental_energy: float

    normalized_genome_cost: Decimal
    normalized_translation_cost: Decimal
    normalized_maintenance_cost: Decimal

    replication_cost: Decimal
    normalized_replication_cost: Decimal

    net_energy_change: Decimal


class MetabolismEngine:

    def __init__(
        self,
        organism_engine,
        config_path=None,
        fitness_path=None,
        reference_engine=None
    ):

        self.organism_engine = organism_engine

        config_directory = Path(__file__).parent / "config"

        if config_path is None:
            config_path = config_directory / "metabolism.json"

        if fitness_path is None:
            fitness_path = config_directory / "enviroments_fitness.tsv"

        self.config_path = Path(config_path)
        self.fitness_path = Path(fitness_path)

        self.config = self.load_config()
        self.fitness_table = self.load_fitness_table()

        self.reference_engine = (
            reference_engine
            if reference_engine is not None
            else ReferenceOrganismEngine(
                fitness_path=self.fitness_path
            )
        )

        metabolism_config = self.config["metabolism"]

        self.atp_multiplier = Decimal(
            str(metabolism_config["atp_yield"]["multiplier"])
        )

        replication_config = metabolism_config["replication_cost"]

        self.replication_multiplier = Decimal(
            str(replication_config["multiplier"])
        )

        if self.atp_multiplier < 0:
            raise ValueError(
                "ATP multiplier cannot be negative."
            )

        if self.replication_multiplier < 0:
            raise ValueError(
                "Replication multiplier cannot be negative."
            )

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    def load_config(self):

        with open(
            self.config_path,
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
                            f"Invalid fitness sign: {sign}"
                        )

                    fitness_table[key][environment] = sign

        return fitness_table

    # --------------------------------------------------
    # ENVIRONMENTAL ENERGY
    # --------------------------------------------------

    def calculate_environmental_energy(
        self,
        organism,
        environment
    ):

        contributions = []
        environmental_energy = 0.0

        for expressed_trait in organism.traits:

            category = expressed_trait["category"]
            trait = expressed_trait["trait"]

            similarity = float(
                expressed_trait["similarity"]
            )

            if not expressed_trait.get("present", True):
                continue

            if not 0.0 <= similarity <= 1.0:
                raise ValueError(
                    f"Invalid similarity: {similarity}"
                )

            key = (category, trait)

            if key not in self.fitness_table:
                continue

            if environment not in self.fitness_table[key]:
                raise ValueError(
                    f"Unknown environment: {environment}"
                )

            sign = self.fitness_table[key][environment]

            energy_contribution = sign * similarity

            contributions.append(
                TraitContribution(
                    category=category,
                    trait=trait,
                    sign=sign,
                    similarity=similarity,
                    energy_contribution=energy_contribution
                )
            )

            environmental_energy += energy_contribution

        return environmental_energy, contributions

    # --------------------------------------------------
    # ATP YIELD
    # --------------------------------------------------

    def calculate_atp_yield(self, environmental_energy):

        return (
            Decimal(str(environmental_energy))
            * self.atp_multiplier
        )

    # --------------------------------------------------
    # ORGANISM COSTS
    # --------------------------------------------------

    def calculate_organism_costs(self, organism):

        cost_report = self.organism_engine.get_organism_costs(
            organism
        )

        genome_cost = Decimal(
            str(cost_report["genome_cost"])
        )

        translation_cost = Decimal(
            str(cost_report["translation_cost"])
        )

        return genome_cost, translation_cost

    # --------------------------------------------------
    # REFERENCE NORMALIZATION
    # --------------------------------------------------

    def calculate_reference_energy(
        self,
        reference_report,
        environment
    ):

        reference_energy = 0.0

        for gene in reference_report.genes:

            key = (gene.category, gene.trait)

            sign = self.fitness_table[key][environment]

            reference_energy += sign

        return reference_energy

    def normalize_maintenance_costs(
        self,
        genome_cost,
        translation_cost,
        reference_report,
        reference_environmental_energy
    ):

        reference_genome_cost = Decimal(
            str(reference_report.reference_genome_cost)
        )

        reference_translation_cost = Decimal(
            str(reference_report.reference_translation_cost)
        )

        reference_total_cost = (
            reference_genome_cost
            + reference_translation_cost
        )

        if reference_total_cost <= 0:
            raise ValueError(
                "Reference maintenance cost must be positive."
            )

        reference_energy = Decimal(
            str(reference_environmental_energy)
        )

        energy_per_cost_unit = (
            reference_energy / reference_total_cost
        )

        normalized_genome_cost = (
            genome_cost * energy_per_cost_unit
        )

        normalized_translation_cost = (
            translation_cost * energy_per_cost_unit
        )

        normalized_maintenance_cost = (
            normalized_genome_cost
            + normalized_translation_cost
        )

        return (
            normalized_genome_cost,
            normalized_translation_cost,
            normalized_maintenance_cost
        )

    # --------------------------------------------------
    # REPLICATION COST
    # --------------------------------------------------

    def calculate_replication_cost(self, genome_cost):

        relative_to = (
            self.config["metabolism"]
            ["replication_cost"]["relative_to"]
        )

        if relative_to != "genome_cost":
            raise ValueError(
                f"Unsupported replication cost reference: "
                f"{relative_to}"
            )

        return genome_cost * self.replication_multiplier

    def calculate_normalized_replication_cost(
        self,
        normalized_genome_cost
    ):

        return (
            normalized_genome_cost
            * self.replication_multiplier
        )

    # --------------------------------------------------
    # MAIN METABOLISM CALCULATION
    # --------------------------------------------------

    def calculate_metabolism(self, organism, environment):

        available_environments = (
            self.config["metabolism"]["available_environments"]
        )

        if environment not in available_environments:
            raise ValueError(
                f"Unknown environment: {environment}"
            )

        # Calculate raw environmental energy.
        environmental_energy, contributions = (
            self.calculate_environmental_energy(
                organism,
                environment
            )
        )

        # Convert environmental energy into ATP yield.
        atp_adjusted_energy = self.calculate_atp_yield(
            environmental_energy
        )

        # Calculate actual organism costs.
        genome_cost, translation_cost = (
            self.calculate_organism_costs(organism)
        )

        maintenance_cost = (
            genome_cost + translation_cost
        )

        # Construct environment-specific reference organism.
        reference_report = (
            self.reference_engine.create_reference_organism(
                environment
            )
        )

        reference_genome_cost = Decimal(
            str(reference_report.reference_genome_cost)
        )

        reference_translation_cost = Decimal(
            str(reference_report.reference_translation_cost)
        )

        reference_maintenance_cost = (
            reference_genome_cost
            + reference_translation_cost
        )

        reference_environmental_energy = (
            self.calculate_reference_energy(
                reference_report,
                environment
            )
        )

        # Normalize actual maintenance costs.
        (
            normalized_genome_cost,
            normalized_translation_cost,
            normalized_maintenance_cost
        ) = self.normalize_maintenance_costs(
            genome_cost,
            translation_cost,
            reference_report,
            reference_environmental_energy
        )

        # Calculate raw replication cost.
        replication_cost = self.calculate_replication_cost(
            genome_cost
        )

        # Calculate normalized replication cost.
        normalized_replication_cost = (
            self.calculate_normalized_replication_cost(
                normalized_genome_cost
            )
        )

        # Final energy balance.
        net_energy_change = (
            atp_adjusted_energy
            - normalized_maintenance_cost
        )

        return MetabolismReport(
            environment=environment,
            trait_contributions=contributions,

            environmental_energy=environmental_energy,
            atp_multiplier=float(self.atp_multiplier),
            atp_adjusted_energy=float(atp_adjusted_energy),

            genome_cost=genome_cost,
            translation_cost=translation_cost,
            maintenance_cost=maintenance_cost,

            reference_genome_cost=reference_genome_cost,
            reference_translation_cost=reference_translation_cost,
            reference_maintenance_cost=reference_maintenance_cost,
            reference_environmental_energy=(
                reference_environmental_energy
            ),

            normalized_genome_cost=normalized_genome_cost,
            normalized_translation_cost=normalized_translation_cost,
            normalized_maintenance_cost=normalized_maintenance_cost,

            replication_cost=replication_cost,
            normalized_replication_cost=normalized_replication_cost,

            net_energy_change=net_energy_change
        )


if __name__ == "__main__":

    print(
        "MetabolismEngine requires an OrganismEngine instance."
    )
