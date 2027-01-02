
import json
import random

from dataclasses import dataclass
from pathlib import Path

from Engine.OrganismEngine.MutationEngine import MutationEngine


@dataclass
class ReplicationReport:

    success: bool
    reason: str

    parent_id: str
    daughter: object = None

    replication_cost: float = 0.0
    daughter_initial_energy: float = 0.0

    inheritance_fidelity: float = 0.0
    mutation_triggered: bool = False
    mutation_report: object = None


class ReplicationEngine:

    def __init__(
        self,
        organism_engine,
        metabolism_engine,
        lineage_engine,
        mutation_engine=None,
        config_path=None,
        mutation_config_path=None,
        seed=None,
        population_engine=None
    ):

        config_dir = Path(__file__).parent / "config"

        if config_path is None:
            config_path = config_dir / "replication.json"

        self.config_path = Path(config_path)
        self.config = self.load_json(self.config_path)

        settings = self.config["replication"]

        self.division_threshold = float(
            settings["division_threshold"]
        )

        self.daughter_initial_energy = float(
            settings["daughter_initial_energy"]
        )

        self.inheritance_fidelity = float(
            settings["inheritance_fidelity"]
        )

        if not 0 <= self.inheritance_fidelity <= 1:
            raise ValueError(
                "Inheritance fidelity must be between 0 and 1."
            )

        if self.division_threshold < 0:
            raise ValueError(
                "Division threshold cannot be negative."
            )

        if self.daughter_initial_energy < 0:
            raise ValueError(
                "Daughter initial energy cannot be negative."
            )

        self.organism_engine = organism_engine
        self.metabolism_engine = metabolism_engine
        self.lineage_engine = lineage_engine
        self.population_engine = population_engine

        if (
            population_engine is not None
            and population_engine.lineage_engine is not lineage_engine
        ):
            raise ValueError(
                "PopulationEngine and ReplicationEngine must use "
                "the same LineageTrackEngine instance."
            )

        if mutation_engine is None:
            mutation_engine = MutationEngine(
                config_path=mutation_config_path,
                seed=seed
            )

        self.mutation_engine = mutation_engine

        self.rng = random.Random(seed)

        self.replications_attempted = 0
        self.replications_successful = 0

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    @staticmethod
    def load_json(path):

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    # --------------------------------------------------
    # REPLICATION COST
    # --------------------------------------------------

    def calculate_replication_cost(self, parent, environment):

        metabolism_report = (
            self.metabolism_engine.calculate_metabolism(
                parent,
                environment
            )
        )

        return metabolism_report.normalized_replication_cost

    # --------------------------------------------------
    # INHERITANCE
    # --------------------------------------------------

    def check_inheritance_fidelity(self):

        return (
            self.rng.random() >= self.inheritance_fidelity
        )

    def inherit_genome(self, parent):

        inherited_genome = parent.genome

        mutation_triggered = self.check_inheritance_fidelity()
        mutation_report = None

        if mutation_triggered:

            mutation_report = self.mutation_engine.mutate(
                inherited_genome
            )

            inherited_genome = mutation_report.mutated_sequence

        return (
            inherited_genome,
            mutation_triggered,
            mutation_report
        )

    # --------------------------------------------------
    # REPLICATION
    # --------------------------------------------------

    def replicate(self, parent, environment):

        self.replications_attempted += 1

        if not parent.alive:

            return ReplicationReport(
                success=False,
                reason="Parent is not alive.",
                parent_id=parent.organism_id,
                inheritance_fidelity=self.inheritance_fidelity
            )

        if parent.energy < self.division_threshold:

            return ReplicationReport(
                success=False,
                reason="Parent has insufficient energy for division.",
                parent_id=parent.organism_id,
                inheritance_fidelity=self.inheritance_fidelity
            )

        replication_cost = self.calculate_replication_cost(
            parent,
            environment
        )

        replication_cost = float(replication_cost)

        if parent.energy < replication_cost:

            return ReplicationReport(
                success=False,
                reason="Parent cannot afford replication cost.",
                parent_id=parent.organism_id,
                replication_cost=replication_cost,
                inheritance_fidelity=self.inheritance_fidelity
            )

        (
            inherited_genome,
            mutation_triggered,
            mutation_report
        ) = self.inherit_genome(parent)

        energy_paid = parent.consume_energy(
            replication_cost
        )

        if not energy_paid:

            return ReplicationReport(
                success=False,
                reason="Parent could not pay replication cost.",
                parent_id=parent.organism_id,
                replication_cost=replication_cost,
                inheritance_fidelity=self.inheritance_fidelity,
                mutation_triggered=mutation_triggered,
                mutation_report=mutation_report
            )

        try:

            daughter = self.organism_engine.create_organism_from_genome(
                genome=inherited_genome,
                parent_id=parent.organism_id,
                generation=parent.generation + 1,
                initial_energy=self.daughter_initial_energy
            )

            if self.population_engine is not None:

                parent_position = (
                    self.population_engine.get_position(
                        parent.organism_id
                    )
                )

                self.population_engine.register_organism(
                    daughter,
                    position=parent_position
                )

            else:

                self.lineage_engine.register_organism(
                    daughter
                )

        except Exception:

            parent.add_energy(replication_cost)
            raise

        self.replications_successful += 1

        return ReplicationReport(
            success=True,
            reason="Replication successful.",
            parent_id=parent.organism_id,
            daughter=daughter,
            replication_cost=replication_cost,
            daughter_initial_energy=self.daughter_initial_energy,
            inheritance_fidelity=self.inheritance_fidelity,
            mutation_triggered=mutation_triggered,
            mutation_report=mutation_report
        )

    # --------------------------------------------------
    # STATISTICS
    # --------------------------------------------------

    def get_statistics(self):

        return {
            "replications_attempted": self.replications_attempted,
            "replications_successful": self.replications_successful,
            "replications_failed": (
                self.replications_attempted
                - self.replications_successful
            )
        }


if __name__ == "__main__":

    from OrganismEngine.OrganismEngine import OrganismEngine
    from BioModel.MetabolismEngine import MetabolismEngine
    from BioModel.LineageTrackEngine import LineageTrackEngine
    from PopulationEngine.PopulationEngine import PopulationEngine

    organism_engine = OrganismEngine(
        initial_energy=100.0
    )

    metabolism_engine = MetabolismEngine(
        organism_engine=organism_engine
    )

    lineage_engine = LineageTrackEngine()

    population_engine = PopulationEngine(
        lineage_engine=lineage_engine
    )

    replication_engine = ReplicationEngine(
        organism_engine=organism_engine,
        metabolism_engine=metabolism_engine,
        lineage_engine=lineage_engine,
        population_engine=population_engine
    )

    parent = organism_engine.create_organism()
    parent.energy = 150.0

    population_engine.register_organism(parent)

    report = replication_engine.replicate(
        parent,
        "deep_sea"
    )

    print("\n========== REPLICATION REPORT ==========")
    print("Success:", report.success)
    print("Reason:", report.reason)

    if report.success:

        daughter = report.daughter

        print("Daughter ID:", daughter.organism_id)
        print("Daughter generation:", daughter.generation)

    print("\n========== POPULATION STATISTICS ==========")
    print(population_engine.get_statistics())

    print("\n========== LINEAGE STATISTICS ==========")
    print(lineage_engine.get_statistics())

    print("\n========== REPLICATION STATISTICS ==========")
    print(replication_engine.get_statistics())

    print("\n========== POPULATION VALIDATION ==========")
    print(population_engine.validate_population())
