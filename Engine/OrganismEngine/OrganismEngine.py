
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

        self.initial_energy = initial_energy
        self.seed = seed

        self.genome_generator = GenomeGenerator(seed=seed)

        self.cost_engine = CostEngine(
            config_path=cost_config_path
        )

        self.organisms_created = 0

    def extract_expressed_traits(self, matches):

        expressed_traits = []

        for match in matches:

            if match["present"]:

                expressed_traits.append({
                    "category": match["category"],
                    "trait": match["trait"],
                    "gene_index": match["gene_index"],
                    "similarity": match["similarity"]
                })

        return expressed_traits

    def create_organism_from_genome(
        self,
        genome,
        parent_id=None,
        generation=0,
        initial_energy=None
    ):

        # Analyze the supplied genome.
        result = self.genome_generator.verify_genome(genome)

        # Extract currently expressed traits.
        expressed_traits = self.extract_expressed_traits(
            result["matches"]
        )

        # Determine initial energy.
        if initial_energy is None:
            initial_energy = self.initial_energy

        # Construct organism.
        organism = Organism(
            parent_id=parent_id,
            generation=generation,
            genome=genome,
            genes=result["detected_genes"],
            traits=expressed_traits,
            energy=initial_energy
        )

        self.organisms_created += 1

        return organism

    def create_organism(
        self,
        parent_id=None,
        generation=0
    ):

        # Generate a new genome.
        result = self.genome_generator.run()

        return self.create_organism_from_genome(
            genome=result["binary_genome"],
            parent_id=parent_id,
            generation=generation,
            initial_energy=self.initial_energy
        )

    def calculate_organism_cost(self, organism):

        return self.cost_engine.calculate_total_cost(
            organism.genome,
            organism.genes
        )

    def get_organism_costs(self, organism):

        report = self.calculate_organism_cost(organism)

        return {
            "genome_cost": report.genome_cost,
            "translation_cost": report.translation_cost,
            "total_cost": report.total_cost,
            "genome_length": report.genome_length,
            "translated_residues": report.translated_residues
        }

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

    print("\nGenome inherited:", parent.genome == daughter.genome)
