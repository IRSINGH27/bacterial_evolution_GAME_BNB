
import json

from pathlib import Path
from rapidfuzz.distance import Levenshtein


class ExpressionEngine:

    def __init__(self, traits_path=None, config_path=None):

        engine_dir = Path(__file__).parent
        config_dir = engine_dir / "config"

        self.traits_path = Path(
            traits_path or config_dir / "traits.json"
        )

        self.config_path = Path(
            config_path or config_dir / "expression.json"
        )

        self.minimum_similarity = 0.30

        self.traits = {}

        self.load_config()
        self.load_traits()

    def load_config(self):

        with open(self.config_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.minimum_similarity = data["expression"][
            "minimum_similarity"
        ]

        if not 0 <= self.minimum_similarity <= 1:
            raise ValueError(
                "Minimum similarity must be between 0 and 1."
            )

    def load_traits(self):

        with open(self.traits_path, "r", encoding="utf-8") as file:
            self.traits = json.load(file)

    @staticmethod
    def calculate_similarity(sequence_a, sequence_b):

        if not sequence_a and not sequence_b:
            return 1.0

        denominator = max(
            len(sequence_a),
            len(sequence_b)
        )

        distance = Levenshtein.distance(
            sequence_a,
            sequence_b
        )

        return 1.0 - (distance / denominator)

    def get_ideal_forms(self):

        ideal_forms = []

        for category, category_traits in self.traits.items():

            for trait_name, forms in category_traits.items():

                for form_index, form in enumerate(forms):

                    ideal_forms.append({
                        "category": category,
                        "trait": trait_name,
                        "form_index": form_index,
                        "sequence": form
                    })

        return ideal_forms

    def identify_traits(self, genome):

        if not genome.genes:
            genome.find_genes()

        ideal_forms = self.get_ideal_forms()

        matches = []

        for gene_index, gene in enumerate(genome.genes):

            gene_sequence = gene.translated_sequence

            for ideal_form in ideal_forms:

                ideal_sequence = ideal_form["sequence"]

                # Remove START and STOP markers.
                if (
                    ideal_sequence.startswith(genome.start_symbol)
                    and ideal_sequence.endswith(genome.stop_symbol)
                ):
                    ideal_sequence = ideal_sequence[1:-1]

                similarity = self.calculate_similarity(
                    gene_sequence,
                    ideal_sequence
                )

                matches.append({
                    "gene_index": gene_index,
                    "gene_start": gene.start,
                    "gene_end": gene.end,
                    "category": ideal_form["category"],
                    "trait": ideal_form["trait"],
                    "form_index": ideal_form["form_index"],
                    "similarity": similarity,
                    "present": (
                        similarity >= self.minimum_similarity
                    ),
                    "pseudoSeq": gene.pseudoSeq
                })

        return matches


if __name__ == "__main__":

    from GeneticEngine import Genome

    genome = Genome()

    start = genome.start_codon
    stop = genome.stop_codon

    genome.seq = (
        start
        + "000100100011"
        + stop
        + "10101010"
        + start
        + "0001011001111010"
        + stop
    )

    genome.find_genes()

    expression = ExpressionEngine()

    matches = expression.identify_traits(genome)

    print("EXPRESSION RESULTS")
    print("Minimum similarity:", expression.minimum_similarity)

    for match in matches:

        print(
            f"Gene {match['gene_index'] + 1} | "
            f"{match['category']} | "
            f"{match['trait']} | "
            f"Similarity: {match['similarity']:.4f} | "
            f"Present: {match['present']} | "
            f"PseudoSeq: {match['pseudoSeq']}"
        )
