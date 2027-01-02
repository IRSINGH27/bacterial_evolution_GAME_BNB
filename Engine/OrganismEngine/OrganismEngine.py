
from .Organism import Organism
from .create_genome import GenomeGenerator
from .CostEngine import CostEngine


class OrganismEngine:

    def __init__(
        self,
        initial_energy=0.0,
        seed=None,
        cost_config_path=None
    ):

        self.initial_energy = float(initial_energy)
        self.seed = seed

        self.genome_generator = GenomeGenerator(
            seed=seed
        )

        self.cost_engine = CostEngine(
            config_path=cost_config_path
        )

        self.organisms_created = 0
        self.genome_updates = 0

    # ======================================================
    # GENOME ANALYSIS
    # ======================================================

    def analyze_genome(self, genome):

        if not isinstance(genome, str):

            raise TypeError(
                "Genome must be a string."
            )

        if not all(base in "01" for base in genome):

            raise ValueError(
                "Genome must contain only binary characters."
            )

        return self.genome_generator.verify_genome(
            genome
        )

    # ======================================================
    # TRAIT EXTRACTION
    # ======================================================

    def extract_expressed_traits(self, matches):

        expressed_traits = []

        for match in matches:

            if match["present"]:

                expressed_traits.append({

                    "category": match["category"],
                    "trait": match["trait"],
                    "gene_index": match["gene_index"],
                    "similarity": float(
                        match["similarity"]
                    )

                })

        return expressed_traits

    # ======================================================
    # CREATE ORGANISM FROM GENOME
    # ======================================================

    def create_organism_from_genome(
        self,
        genome,
        parent_id=None,
        generation=0,
        initial_energy=None
    ):

        result = self.analyze_genome(genome)

        expressed_traits = self.extract_expressed_traits(
            result["matches"]
        )

        if initial_energy is None:
            initial_energy = self.initial_energy

        organism = Organism(

            parent_id=parent_id,
            generation=generation,

            genome=genome,

            genes=result["detected_genes"],
            traits=expressed_traits,

            energy=float(initial_energy)

        )

        self.organisms_created += 1

        return organism

    # ======================================================
    # CREATE NEW ORGANISM
    # ======================================================

    def create_organism(
        self,
        parent_id=None,
        generation=0
    ):

        result = self.genome_generator.run()

        return self.create_organism_from_genome(

            genome=result["binary_genome"],

            parent_id=parent_id,
            generation=generation,

            initial_energy=self.initial_energy

        )

    # ======================================================
    # UPDATE ORGANISM AFTER MUTATION
    # ======================================================

    def update_organism_genome(
        self,
        organism,
        new_genome
    ):

        if not organism.alive:

            raise ValueError(
                "Cannot mutate a dead organism."
            )

        # Preserve the old state for reporting.
        old_genome = organism.genome
        old_genes = organism.genes
        old_traits = organism.traits

        # Analyze the new genome before changing anything.
        result = self.analyze_genome(new_genome)

        new_genes = result["detected_genes"]

        new_traits = self.extract_expressed_traits(
            result["matches"]
        )

        # Apply the updated genetic and phenotypic state.
        organism.genome = new_genome
        organism.genes = new_genes
        organism.traits = new_traits

        self.genome_updates += 1

        return {

            "organism_id": organism.organism_id,

            "old_genome": old_genome,
            "new_genome": new_genome,

            "old_genome_length": len(old_genome),
            "new_genome_length": len(new_genome),

            "old_gene_count": len(old_genes),
            "new_gene_count": len(new_genes),

            "old_traits": old_traits,
            "new_traits": new_traits

        }

    # ======================================================
    # ORGANISM COST
    # ======================================================

    def calculate_organism_cost(self, organism):

        return self.cost_engine.calculate_total_cost(
            organism.genome,
            organism.genes
        )

    def get_organism_costs(self, organism):

        report = self.calculate_organism_cost(
            organism
        )

        return {

            "genome_cost": report.genome_cost,
            "translation_cost": report.translation_cost,
            "total_cost": report.total_cost,

            "genome_length": report.genome_length,
            "translated_residues": report.translated_residues

        }

    # ======================================================
    # ORGANISM SUMMARY
    # ======================================================

    def get_organism_summary(self, organism):

        categories = {

            trait["category"]
            for trait in organism.traits

        }

        return {

            "organism_id": organism.organism_id,
            "parent_id": organism.parent_id,

            "generation": organism.generation,

            "genome_length": len(organism.genome),
            "gene_count": len(organism.genes),

            "expressed_trait_count": len(organism.traits),
            "trait_categories": sorted(categories),

            "energy": organism.energy,
            "alive": organism.alive

        }

    # ======================================================
    # ENGINE STATISTICS
    # ======================================================

    def get_statistics(self):

        return {

            "organisms_created": self.organisms_created,
            "genome_updates": self.genome_updates

        }


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    engine = OrganismEngine(
        initial_energy=100.0,
        seed=None
    )

    parent = engine.create_organism()

    daughter = engine.create_organism_from_genome(

        genome=parent.genome,

        parent_id=parent.organism_id,
        generation=parent.generation + 1,

        initial_energy=75.0

    )

    print("\n========== PARENT ==========")
    print(engine.get_organism_summary(parent))

    print("\n========== DAUGHTER ==========")
    print(engine.get_organism_summary(daughter))

    print(
        "\nGenome inherited:",
        parent.genome == daughter.genome
    )

    # Test an organism genome update.
    if parent.genome:

        mutated_genome = (
            ("1" if parent.genome[0] == "0" else "0")
            + parent.genome[1:]
        )

        update = engine.update_organism_genome(
            parent,
            mutated_genome
        )

        print("\n========== GENOME UPDATE ==========")
        print("Old length:", update["old_genome_length"])
        print("New length:", update["new_genome_length"])
        print("New gene count:", update["new_gene_count"])
        print("New traits:", update["new_traits"])
