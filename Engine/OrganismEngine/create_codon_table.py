
import json
import warnings

from pathlib import Path


class CodonTableGenerator:

    MAX_ALPHABET_SIZE = 26

    def __init__(self, config_path=None, output_path=None):

        engine_dir = Path(__file__).parent

        self.config_path = Path(
            config_path or engine_dir / "config" / "genome.json"
        )

        self.output_path = Path(
            output_path or engine_dir / "config" / "codon_table.json"
        )

        self.config = self.load_config()

        settings = self.config["genome"]

        self.codon_size = settings["codon_size"]
        self.alphabet_size = settings["output_alphabet_size"]

        self.validate_config()

    def load_config(self):

        with open(self.config_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def validate_config(self):

        if not isinstance(self.codon_size, int) or isinstance(self.codon_size, bool):
            raise ValueError("Codon size must be an integer.")

        if self.codon_size < 2:
            raise ValueError("Codon size must be at least 2.")

        if not isinstance(self.alphabet_size, int) or isinstance(self.alphabet_size, bool):
            raise ValueError("Alphabet size must be an integer.")

        if not 3 <= self.alphabet_size <= self.MAX_ALPHABET_SIZE:

            raise ValueError(
                f"Alphabet size must be between 3 and "
                f"{self.MAX_ALPHABET_SIZE}."
            )

        total_codons = 2 ** self.codon_size

        available_coding_codons = total_codons - 2

        coding_symbols = self.alphabet_size - 2

        required_codons = coding_symbols * 2

        if available_coding_codons < required_codons:

            message = (
                "\nDegeneracy requirements cannot be satisfied.\n"
                f"Codon size: {self.codon_size} bits\n"
                f"Total codons: {total_codons}\n"
                f"Available coding codons: {available_coding_codons}\n"
                f"Coding symbols requested: {coding_symbols}\n"
                f"Minimum codons required: {required_codons}\n"
                "Each coding symbol requires at least two codons.\n"
            )

            warnings.warn(message, RuntimeWarning)

            raise ValueError(
                "Invalid genetic code configuration. "
                "Increase codon size or reduce alphabet size."
            )

    def generate(self):

        total_codons = 2 ** self.codon_size

        binary_codons = [
            format(i, f"0{self.codon_size}b")
            for i in range(total_codons)
        ]

        alphabet = [
            chr(ord("A") + i)
            for i in range(self.alphabet_size)
        ]

        start_symbol = alphabet[0]
        stop_symbol = alphabet[-1]

        start_codon = binary_codons[0]
        stop_codon = binary_codons[-1]

        coding_symbols = alphabet[1:-1]

        coding_codons = binary_codons[1:-1]

        codon_table = {
            start_codon: start_symbol,
            stop_codon: stop_symbol
        }

        codons_per_symbol, remainder = divmod(
            len(coding_codons),
            len(coding_symbols)
        )

        index = 0

        for symbol_index, symbol in enumerate(coding_symbols):

            allocation = codons_per_symbol

            if symbol_index < remainder:
                allocation += 1

            for _ in range(allocation):

                codon = coding_codons[index]

                codon_table[codon] = symbol

                index += 1

        self.verify_degeneracy(codon_table, coding_symbols)

        return {
            "codon_size": self.codon_size,
            "output_alphabet_size": self.alphabet_size,
            "start_symbol": start_symbol,
            "stop_symbol": stop_symbol,
            "start_codon": start_codon,
            "stop_codon": stop_codon,
            "codon_table": codon_table
        }

    def verify_degeneracy(self, codon_table, coding_symbols):

        for symbol in coding_symbols:

            codon_count = sum(
                value == symbol
                for value in codon_table.values()
            )

            if codon_count < 2:

                raise RuntimeError(
                    f"Degeneracy validation failed for symbol {symbol}."
                )

    def save(self):

        codon_data = self.generate()

        self.output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(self.output_path, "w", encoding="utf-8") as file:

            json.dump(codon_data, file, indent=4)

        return codon_data


if __name__ == "__main__":

    generator = CodonTableGenerator()

    codon_data = generator.save()

    print("\nGENERATED CODON TABLE\n")

    for codon, symbol in codon_data["codon_table"].items():
        print(f"{codon} -> {symbol}")

    print("\nCodon size:", codon_data["codon_size"])
    print("Alphabet size:", codon_data["output_alphabet_size"])
    print("START:", codon_data["start_codon"], "-> A")
    print("STOP:", codon_data["stop_codon"], "->", codon_data["stop_symbol"])
    print("Saved to:", generator.output_path)
