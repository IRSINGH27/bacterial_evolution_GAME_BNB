
import json
import random

from pathlib import Path
from rapidfuzz.distance import Levenshtein


class TraitGenerator:

    def __init__(
        self,
        config_path=None,
        codon_table_path=None,
        output_path=None,
        seed=None
    ):

        engine_dir = Path(__file__).parent

        self.config_path = Path(
            config_path or engine_dir / "config" / "trait_generation.json"
        )

        self.codon_table_path = Path(
            codon_table_path or engine_dir / "config" / "codon_table.json"
        )

        self.output_path = Path(
            output_path or engine_dir / "config" / "traits.json"
        )

        self.rng = random.Random(seed)

        self.config = self.load_json(self.config_path)
        self.codon_data = self.load_json(self.codon_table_path)

        settings = self.config["ideal_form_generation"]

        self.min_length = settings["min_length"]
        self.max_length = settings["max_length"]
        self.max_similarity = settings["max_similarity"]
        self.max_attempts = settings["max_attempts"]

        self.alphabet = self.get_coding_alphabet()

        self.trait_categories = {
            "energy_source": [
                "phototrophy",
                "chemotrophy"
            ],
            "carbon_source": [
                "autotrophy",
                "heterotrophy"
            ],
            "electron_donor": [
                "lithotrophy",
                "organotrophy"
            ],
            "respiration": [
                "aerobic",
                "anaerobic"
            ],
            "movement": [
                "motile",
                "non_motile"
            ],
            "shape": [
                "advantage"
            ]
        }

        self.validate_config()

        self.accepted_sequences = []
        self.total_attempts = 0

    def load_json(self, path):

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def get_coding_alphabet(self):

        codon_table = self.codon_data["codon_table"]

        start_symbol = self.codon_data["start_symbol"]
        stop_symbol = self.codon_data["stop_symbol"]

        coding_symbols = sorted(
            {
                symbol
                for symbol in codon_table.values()
                if symbol not in (start_symbol, stop_symbol)
            },
            key=lambda symbol: (len(symbol), symbol)
        )

        if not coding_symbols:
            raise ValueError(
                "Codon table contains no coding symbols."
            )

        return "".join(coding_symbols)

    def validate_config(self):

        if not isinstance(self.min_length, int) or isinstance(self.min_length, bool):
            raise ValueError("Minimum length must be an integer.")

        if not isinstance(self.max_length, int) or isinstance(self.max_length, bool):
            raise ValueError("Maximum length must be an integer.")

        if self.min_length < 1:
            raise ValueError("Minimum sequence length must be positive.")

        if self.max_length < self.min_length:
            raise ValueError("Maximum length cannot be smaller than minimum.")

        if not 0 <= self.max_similarity <= 1:
            raise ValueError("Maximum similarity must be between 0 and 1.")

        if not isinstance(self.max_attempts, int) or isinstance(self.max_attempts, bool):
            raise ValueError("Maximum attempts must be an integer.")

        if self.max_attempts < 1:
            raise ValueError("Maximum attempts must be positive.")

    def calculate_similarity(self, sequence_a, sequence_b):

        maximum_length = max(len(sequence_a), len(sequence_b))

        if maximum_length == 0:
            return 1.0

        distance = Levenshtein.distance(
            sequence_a,
            sequence_b
        )

        return 1 - distance / maximum_length

    def generate_candidate(self):

        length = self.rng.randint(
            self.min_length,
            self.max_length
        )

        return "".join(
            self.rng.choices(self.alphabet, k=length)
        )

    def is_distinct(self, candidate):

        for existing in self.accepted_sequences:

            similarity = self.calculate_similarity(
                candidate,
                existing
            )

            if similarity > self.max_similarity:
                return False

        return True

    def generate_ideal_form(self):

        for _ in range(self.max_attempts):

            self.total_attempts += 1

            candidate = self.generate_candidate()

            if self.is_distinct(candidate):

                self.accepted_sequences.append(candidate)

                return (
                    f"{self.codon_data['start_symbol']}"
                    f"{candidate}"
                    f"{self.codon_data['stop_symbol']}"
                )

        raise RuntimeError(
            "Unable to generate sufficiently distinct ideal forms. "
            f"Generated {len(self.accepted_sequences)} forms after "
            f"{self.total_attempts} total attempts."
        )

    def generate_traits(self):

        self.accepted_sequences = []
        self.total_attempts = 0

        trait_data = {}

        for category, traits in self.trait_categories.items():

            trait_data[category] = {}

            for trait in traits:

                trait_data[category][trait] = [
                    self.generate_ideal_form()
                ]

        return trait_data

    def save(self):

        self.output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        trait_data = self.generate_traits()

        with open(self.output_path, "w", encoding="utf-8") as file:

            json.dump(trait_data, file, indent=4)

        return trait_data


if __name__ == "__main__":

    generator = TraitGenerator(seed=None)

    traits = generator.save()

    print("\nGENERATED IDEAL FORMS\n")

    for category, category_traits in traits.items():

        print(category.upper())

        for trait, ideal_forms in category_traits.items():
            print(f"  {trait}: {ideal_forms[0]}")

    print("\nCoding alphabet:", generator.alphabet)
    print("Alphabet size:", len(generator.alphabet))
    print("Total ideal forms:", len(generator.accepted_sequences))
    print("Total attempts:", generator.total_attempts)
    print("Saved to:", generator.output_path)
