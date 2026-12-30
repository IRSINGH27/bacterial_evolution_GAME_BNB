
import csv
import re
import statistics

from collections import Counter
from pathlib import Path


# ==================================================
# CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

LOG_FILES = [
    PROJECT_ROOT / "review_run1.txt",
    PROJECT_ROOT / "review_run2.txt",
    PROJECT_ROOT / "review_run3.txt",
]

OUTPUT_DIR = PROJECT_ROOT / "optimization_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CATEGORIES = [0, 1, 2, 3]


# ==================================================
# PARSE MUTATION DECKS
# ==================================================

def parse_decks(filepath):

    if not filepath.exists():
        print(f"[WARNING] Missing file: {filepath.name}")
        return []

    text = filepath.read_text(
        encoding="utf-8",
        errors="replace",
    )

    pattern = re.compile(
        r"Mutation deck generated:\s*(.*?)Total cards:\s*(\d+)",
        re.DOTALL,
    )

    decks = []

    for match in pattern.finditer(text):

        block = match.group(1)
        total_cards = int(match.group(2))

        distribution = {}

        for line in block.splitlines():

            category_match = re.search(
                r"(\d+)\s+changes:\s*(\d+)\s+cards",
                line,
            )

            if category_match:

                category = int(category_match.group(1))
                count = int(category_match.group(2))

                distribution[category] = count

        if not distribution:
            continue

        # Ignore incomplete or malformed deck records.
        if sum(distribution.values()) != total_cards:
            continue

        if set(distribution) != set(CATEGORIES):
            continue

        decks.append({
            "run": filepath.stem,
            "deck_number": len(decks) + 1,
            "total_cards": total_cards,
            "distribution": distribution,
            "signature": tuple(
                distribution[c]
                for c in CATEGORIES
            ),
        })

    return decks


# ==================================================
# ANALYSE ONE RUN
# ==================================================

def analyse_run(run_name, decks):

    print(f"\n========== {run_name} ==========")

    if not decks:
        print("No valid mutation decks found.")
        return None

    signatures = [
        deck["signature"]
        for deck in decks
    ]

    frequency = Counter(signatures)

    unique_count = len(frequency)
    repeated_count = len(decks) - unique_count

    repeat_percentage = (
        repeated_count / len(decks) * 100
    )

    print(f"Total decks: {len(decks)}")
    print(f"Unique distributions: {unique_count}")
    print(f"Repeated distributions: {repeated_count}")
    print(f"Repeat percentage: {repeat_percentage:.2f}%")

    print("\nCategory statistics:")

    for category in CATEGORIES:

        values = [
            deck["distribution"][category]
            for deck in decks
        ]

        mean_value = statistics.mean(values)

        std_value = (
            statistics.stdev(values)
            if len(values) > 1
            else 0.0
        )

        print(
            f"{category} changes: "
            f"mean={mean_value:.2f}, "
            f"SD={std_value:.2f}, "
            f"min={min(values)}, "
            f"max={max(values)}"
        )

    print("\nMost frequent distributions:")

    for signature, count in frequency.most_common(5):

        print(
            f"{signature}: "
            f"{count} occurrences"
        )

    return {
        "run": run_name,
        "total_decks": len(decks),
        "unique_distributions": unique_count,
        "repeated_distributions": repeated_count,
        "repeat_percentage": repeat_percentage,
        "frequency": frequency,
    }


# ==================================================
# SAVE INDIVIDUAL DECK DATA
# ==================================================

def save_deck_data(all_decks):

    output_path = OUTPUT_DIR / "mutation_deck_data.csv"

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        fieldnames = [
            "run",
            "deck_number",
            "total_cards",
            "zero_changes",
            "one_change",
            "two_changes",
            "three_changes",
            "signature",
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()

        for deck in all_decks:

            distribution = deck["distribution"]

            writer.writerow({
                "run": deck["run"],
                "deck_number": deck["deck_number"],
                "total_cards": deck["total_cards"],
                "zero_changes": distribution[0],
                "one_change": distribution[1],
                "two_changes": distribution[2],
                "three_changes": distribution[3],
                "signature": str(deck["signature"]),
            })

    print(f"\nDeck data saved: {output_path}")


# ==================================================
# MAIN
# ==================================================

def main():

    all_decks = []
    run_results = []

    print("\n========== MUTATION DECK RANDOMNESS ANALYSIS ==========")

    for filepath in LOG_FILES:

        decks = parse_decks(filepath)

        all_decks.extend(decks)

        result = analyse_run(
            filepath.stem,
            decks,
        )

        if result is not None:
            run_results.append(result)

    if not all_decks:
        print("\nNo valid mutation decks found.")
        return

    # ----------------------------------------------
    # Overall analysis
    # ----------------------------------------------

    all_signatures = [
        deck["signature"]
        for deck in all_decks
    ]

    overall_frequency = Counter(all_signatures)

    print("\n========== OVERALL ANALYSIS ==========")

    print(f"Total decks: {len(all_decks)}")

    print(
        f"Unique distributions: "
        f"{len(overall_frequency)}"
    )

    print(
        f"Exact repeat percentage: "
        f"{(1 - len(overall_frequency) / len(all_decks)) * 100:.2f}%"
    )

    # ----------------------------------------------
    # Compare runs
    # ----------------------------------------------

    print("\n========== RUN COMPARISON ==========")

    for i, first in enumerate(run_results):

        for second in run_results[i + 1:]:

            first_signatures = set(first["frequency"])
            second_signatures = set(second["frequency"])

            shared = first_signatures & second_signatures
            union = first_signatures | second_signatures

            jaccard = (
                len(shared) / len(union)
                if union
                else 0.0
            )

            print(
                f"{first['run']} vs {second['run']}: "
                f"shared={len(shared)}, "
                f"Jaccard={jaccard:.4f}"
            )

    # ----------------------------------------------
    # Save results
    # ----------------------------------------------

    save_deck_data(all_decks)

    print("\nAnalysis complete.")


if __name__ == "__main__":
    main()
