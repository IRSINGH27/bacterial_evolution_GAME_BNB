
import json
import random

from pathlib import Path

from .GeneticEngine import Genome
from .ExpressionEngine import ExpressionEngine


class GenomeGenerator:

    def __init__(
        self,
        traits_path=None,
        codon_table_path=None,
        config_path=None,
        seed=None
    ):

        engine_dir = Path(__file__).parent
        config_dir = engine_dir / "config"

        self.traits_path = Path(
            traits_path or config_dir / "traits.json"
        )

        self.codon_table_path = Path(
            codon_table_path or config_dir / "codon_table.json"
        )

        self.config_path = Path(
            config_path or config_dir / "genome_generation.json"
        )

        self.rng = random.Random(seed)

        self.traits = {}
        self.codon_data = {}
        self.config = {}

        self.load_data()

    @staticmethod
    def load_json(path):

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def load_data(self):

        self.traits = self.load_json(self.traits_path)
        self.codon_data = self.load_json(self.codon_table_path)
        self.config = self.load_json(self.config_path)

        settings = self.config["genome_generation"]

        self.minimum_similarity = settings["minimum_similarity"]
        self.maximum_similarity = settings["maximum_similarity"]
        self.max_attempts = settings["max_attempts"]

        if not (
            0 <= self.minimum_similarity
            <= self.maximum_similarity
            <= 1
        ):
            raise ValueError("Invalid similarity range.")

        if self.max_attempts < 1:
            raise ValueError("max_attempts must be positive.")

        self.codon_length = self.codon_data["codon_size"]

        self.start_symbol = self.codon_data["start_symbol"]
        self.stop_symbol = self.codon_data["stop_symbol"]

        self.start_codon = self.codon_data["start_codon"]
        self.stop_codon = self.codon_data["stop_codon"]

        self.codon_table = self.codon_data["codon_table"]

        self.symbol_to_codons = {}

        for codon, symbol in self.codon_table.items():

            if symbol in (self.start_symbol, self.stop_symbol):
                continue

            self.symbol_to_codons.setdefault(symbol, []).append(codon)

    def select_ideal_form(self, category):

        category_traits = self.traits[category]

        trait_name = self.rng.choice(
            list(category_traits.keys())
        )

        ideal_form = self.rng.choice(
            category_traits[trait_name]
        )

        if (
            ideal_form.startswith(self.start_symbol)
            and ideal_form.endswith(self.stop_symbol)
        ):
            ideal_form = ideal_form[1:-1]

        return trait_name, ideal_form

    def mutate_ideal_form(self, sequence):

        alphabet = list(self.symbol_to_codons.keys())

        mutated = list(sequence)

        # Generate a random sequence distinct from its ideal form.
        target_similarity = self.rng.uniform(
            self.minimum_similarity,
            self.maximum_similarity
        )

        number_of_mutations = round(
            len(sequence) * (1 - target_similarity)
        )

        positions = self.rng.sample(
            range(len(sequence)),
            min(number_of_mutations, len(sequence))
        )

        for position in positions:

            original = mutated[position]

            alternatives = [
                symbol for symbol in alphabet
                if symbol != original
            ]

            mutated[position] = self.rng.choice(alternatives)

        return "".join(mutated)

    def encode_sequence(self, sequence):

        binary_sequence = []

        for symbol in sequence:

            codon = self.rng.choice(
                self.symbol_to_codons[symbol]
            )

            binary_sequence.append(codon)

        return "".join(binary_sequence)

    def generate_gene(self, category):

        trait_name, ideal_form = self.select_ideal_form(category)

        mutated_form = self.mutate_ideal_form(ideal_form)

        coding_sequence = self.encode_sequence(mutated_form)

        gene_sequence = (
            self.start_codon
            + coding_sequence
            + self.stop_codon
        )

        return {
            "category": category,
            "trait": trait_name,
            "ideal_form": ideal_form,
            "mutated_form": mutated_form,
            "binary_sequence": gene_sequence
        }

    def generate_genome(self):

        genes = []
        binary_genome = ""

        for category in self.traits:

            gene = self.generate_gene(category)

            genes.append(gene)

            binary_genome += gene["binary_sequence"]

        return binary_genome, genes

    def verify_genome(self, binary_genome):

        genome = Genome(seq=binary_genome)

        genome.find_genes()

        expression_engine = ExpressionEngine()

        matches = expression_engine.identify_traits(genome)

        present_categories = {
            match["category"]
            for match in matches
            if match["present"]
        }

        missing_categories = (
            set(self.traits.keys()) - present_categories
        )

        return {
            "genome": genome,
            "detected_genes": genome.genes,
            "matches": matches,
            "present_categories": present_categories,
            "missing_categories": missing_categories,
            "passed": len(missing_categories) == 0
        }

    def run(self):

        for attempt in range(1, self.max_attempts + 1):

            binary_genome, intended_genes = self.generate_genome()

            verification = self.verify_genome(binary_genome)

            if verification["passed"]:

                return {
                    "binary_genome": binary_genome,
                    "intended_genes": intended_genes,
                    "attempts": attempt,
                    **verification
                }

        raise RuntimeError(
            f"Unable to generate a valid organism after "
            f"{self.max_attempts} attempts."
        )


if __name__ == "__main__":

    generator = GenomeGenerator(seed=None)

    result = generator.run()

    print("\n========== GENERATED ORGANISM ==========")

    print("Genome length:", len(result["binary_genome"]), "bits")
    print("Detected genes:", len(result["detected_genes"]))
    print("Generation attempts:", result["attempts"])

    print("\n========== INTENDED GENES ==========")

    for gene in result["intended_genes"]:

        print(
            f"{gene['category']} | "
            f"{gene['trait']} | "
            f"Ideal length: {len(gene['ideal_form'])} | "
            f"Mutated length: {len(gene['mutated_form'])}"
        )

    print("\n========== EXPRESSION RESULTS ==========")

    for match in result["matches"]:

        if match["present"]:

            print(
                f"Gene {match['gene_index'] + 1} | "
                f"{match['category']} | "
                f"{match['trait']} | "
                f"Similarity: {match['similarity']:.4f}"
            )

    print("\n========== VERIFICATION ==========")

    print("Required categories:", len(generator.traits))
    print("Present categories:", len(result["present_categories"]))
    print("Missing categories:", result["missing_categories"])
    print("Genome passed:", result["passed"])
