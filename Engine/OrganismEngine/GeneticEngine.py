
import json

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class GeneSequence:
    start: int
    end: Optional[int]
    frame: int
    raw_sequence: str
    translated_sequence: str
    pseudoSeq: bool
    remainder: str = ""


class Genome:

    def __init__(self, seq: str = "", codon_table_path=None):

        engine_dir = Path(__file__).parent

        self.codon_table_path = Path(
            codon_table_path or engine_dir / "config" / "codon_table.json"
        )

        self.seq = seq

        self.load_codon_table()

        self.genes = []

    def load_codon_table(self):

        with open(self.codon_table_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.codon_length = data["codon_size"]

        self.start_symbol = data["start_symbol"]
        self.stop_symbol = data["stop_symbol"]

        self.start_codon = data["start_codon"]
        self.stop_codon = data["stop_codon"]

        self.codon_table = data["codon_table"]

    def validate(self, sequence: Optional[str] = None) -> bool:

        sequence = self.seq if sequence is None else sequence

        return all(base in "01" for base in sequence)

    def translate(self, sequence: str) -> tuple[str, str]:

        translated = []

        complete_length = (
            len(sequence) // self.codon_length
        ) * self.codon_length

        for i in range(0, complete_length, self.codon_length):

            codon = sequence[
                i:i + self.codon_length
            ]

            translated.append(
                self.codon_table[codon]
            )

        remainder = sequence[complete_length:]

        return "".join(translated), remainder

    def find_genes(self, sequence: Optional[str] = None):

        sequence = self.seq if sequence is None else sequence

        if not self.validate(sequence):

            raise ValueError(
                "Genome must contain only binary characters."
            )

        self.genes = []

        for frame in range(self.codon_length):

            open_genes = []

            for position in range(
                frame,
                len(sequence) - self.codon_length + 1,
                self.codon_length
            ):

                codon = sequence[
                    position:position + self.codon_length
                ]

                if codon == self.start_codon:

                    open_genes.append(position)

                elif codon == self.stop_codon and open_genes:

                    for start in open_genes:

                        coding_start = start + self.codon_length

                        raw = sequence[coding_start:position]

                        translated, remainder = self.translate(raw)

                        self.genes.append(
                            GeneSequence(
                                start=start,
                                end=position,
                                frame=frame,
                                raw_sequence=raw,
                                translated_sequence=translated,
                                pseudoSeq=(
                                    len(raw) % self.codon_length != 0
                                ),
                                remainder=remainder
                            )
                        )

                    open_genes.clear()

            for start in open_genes:

                coding_start = start + self.codon_length

                raw = sequence[coding_start:]

                translated, remainder = self.translate(raw)

                self.genes.append(
                    GeneSequence(
                        start=start,
                        end=None,
                        frame=frame,
                        raw_sequence=raw,
                        translated_sequence=translated,
                        pseudoSeq=True,
                        remainder=remainder
                    )
                )

        self.genes.sort(
            key=lambda gene: (
                gene.start,
                -(
                    gene.end
                    if gene.end is not None
                    else len(sequence)
                )
            )
        )

        return self.genes

    def get_genes(self):
        return self.genes


if __name__ == "__main__":

    genome = Genome()

    start = genome.start_codon
    stop = genome.stop_codon

    genome_sequence = (
        "10101010"

        # Gene 1
        + start
        + "000100100011"
        + stop

        + "10110101"

        # Gene 2
        + start
        + "0001011001111010"
        + stop

        + "10101010"

        # Gene 3: incomplete coding region
        + start
        + "000100101"

        + "10101010"
    )

    genome.seq = genome_sequence

    genes = genome.find_genes()

    print("FULL GENOME")
    print(genome_sequence)
    print("Genome length:", len(genome_sequence))

    print("\nDETECTED GENES")

    for index, gene in enumerate(genes, start=1):

        print(f"\nGene {index}")
        print("Start position:      ", gene.start)
        print("End position:        ", gene.end)
        print("Reading frame:       ", gene.frame)
        print("Raw sequence:        ", gene.raw_sequence)
        print("Translated sequence: ", gene.translated_sequence)
        print("PseudoSeq:           ", gene.pseudoSeq)
        print("Remainder:           ", gene.remainder)
