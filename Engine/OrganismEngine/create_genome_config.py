
import json
import statistics

from pathlib import Path


class GenomeConfigGenerator:

    def __init__(self, traits_path=None, codon_table_path=None,
                 output_path=None):

        engine_dir = Path(__file__).parent
        config_dir = engine_dir / "config"

        self.traits_path = Path(
            traits_path or config_dir / "traits.json"
        )

        self.codon_table_path = Path(
            codon_table_path or config_dir / "codon_table.json"
        )

        self.output_path = Path(
            output_path or config_dir / "genome_size.json"
        )

        self.traits = {}
        self.codon_data = {}

    @staticmethod
    def load_json(path):

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def load_data(self):

        self.traits = self.load_json(self.traits_path)
        self.codon_data = self.load_json(self.codon_table_path)

    def get_ideal_form_lengths(self):

        start_symbol = self.codon_data["start_symbol"]
        stop_symbol = self.codon_data["stop_symbol"]

        lengths = []

        for category, category_traits in self.traits.items():

            for trait_name, forms in category_traits.items():

                for form in forms:

                    if (
                        form.startswith(start_symbol)
                        and form.endswith(stop_symbol)
                    ):
                        form = form[1:-1]

                    if not form:
                        raise ValueError(
                            f"Empty ideal form found: {category}/{trait_name}"
                        )

                    lengths.append(len(form))

        if not lengths:
            raise ValueError("No ideal forms found in traits.json.")

        return lengths

    def calculate_genome_size(self):

        lengths = self.get_ideal_form_lengths()

        codon_size = self.codon_data["codon_size"]

        number_of_categories = len(self.traits)

        mean_length = statistics.mean(lengths)
        median_length = statistics.median(lengths)

        # One gene is required for every trait category.
        minimum_gene_count = number_of_categories

        # Each gene requires a START and STOP codon.
        marker_length = codon_size * 2

        # Estimate each required gene using the median ideal-form length.
        median_gene_length = round(median_length)

        minimum_coding_length = (
            median_gene_length * minimum_gene_count
        )

        minimum_marker_length = (
            marker_length * minimum_gene_count
        )

        minimum_genome_size = (
            minimum_coding_length + minimum_marker_length
        )

        # Convert the estimated coding residues to binary genome length.
        coding_bits_per_residue = codon_size

        minimum_genome_bits = (
            minimum_genome_size * coding_bits_per_residue
        )

        return {
            "gene_statistics": {
                "number_of_ideal_forms": len(lengths),
                "number_of_trait_categories": number_of_categories,
                "mean_ideal_form_length": round(mean_length, 3),
                "median_ideal_form_length": median_length
            },
            "minimum_organism": {
                "minimum_gene_count": minimum_gene_count,
                "gene_length_basis": "median",
                "estimated_coding_residues_per_gene": median_gene_length,
                "marker_bits_per_gene": marker_length,
                "minimum_genome_length_bits": minimum_genome_bits
            }
        }

    def save(self, data):

        self.output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(self.output_path, "w", encoding="utf-8") as file:

            json.dump(
                data,
                file,
                indent=4
            )

    def run(self):

        self.load_data()

        results = self.calculate_genome_size()

        self.save(results)

        return results


if __name__ == "__main__":

    generator = GenomeConfigGenerator()

    results = generator.run()

    print("\nGENOME SIZE ANALYSIS")

    print("\nIDEAL FORM STATISTICS")

    for key, value in results["gene_statistics"].items():
        print(f"{key}: {value}")

    print("\nMINIMUM ORGANISM")

    for key, value in results["minimum_organism"].items():
        print(f"{key}: {value}")

    print("\nSaved to:", generator.output_path)
