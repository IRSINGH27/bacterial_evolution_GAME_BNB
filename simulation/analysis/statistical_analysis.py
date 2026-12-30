
import csv
import math
import statistics

from pathlib import Path


# ==================================================
# CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESULTS_DIR = PROJECT_ROOT / "optimization_results"

OUTPUT_DIR = RESULTS_DIR / "analysis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


PARAMETERS = [
    "atp_multiplier",
    "energy_source_scale",
    "carbon_source_scale",
    "electron_donor_scale",
    "respiration_scale",
    "mutation_lambda",
]

# Exclude identifiers and non-numeric columns.
EXCLUDED_COLUMNS = {
    "trial_number",
    "simulation_seed",
    "game_seeds",
}


# ==================================================
# DATA LOADING
# ==================================================

def load_all_trials():

    all_trials = []

    run_directories = sorted(
        RESULTS_DIR.glob("run_*")
    )

    for run_dir in run_directories:

        csv_path = run_dir / "trials.csv"

        if not csv_path.exists():
            continue

        with csv_path.open(
            "r",
            encoding="utf-8",
            newline="",
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                if row.get("state") != "COMPLETE":
                    continue

                record = {
                    "run": run_dir.name,
                }

                for key, value in row.items():

                    if value is None or value == "":
                        record[key] = None
                        continue

                    try:
                        record[key] = float(value)
                    except (ValueError, TypeError):
                        record[key] = value

                all_trials.append(record)

    return all_trials


# ==================================================
# NUMERIC COLUMNS
# ==================================================

def get_numeric_columns(records):

    columns = set()

    for record in records:

        for key, value in record.items():

            if key in EXCLUDED_COLUMNS:
                continue

            if isinstance(value, (int, float)):
                if math.isfinite(value):
                    columns.add(key)

    return sorted(columns)


# ==================================================
# DESCRIPTIVE STATISTICS
# ==================================================

def calculate_statistics(values):

    values = [
        float(value)
        for value in values
        if value is not None and math.isfinite(float(value))
    ]

    if not values:
        return None

    sorted_values = sorted(values)

    return {
        "count": len(values),
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "std": (
            statistics.stdev(values)
            if len(values) > 1
            else 0.0
        ),
        "minimum": min(values),
        "q1": statistics.quantiles(
            values,
            n=4,
            method="inclusive",
        )[0] if len(values) > 1 else values[0],
        "q3": statistics.quantiles(
            values,
            n=4,
            method="inclusive",
        )[2] if len(values) > 1 else values[0],
        "maximum": max(values),
    }


def analyse_group(records, group_name):

    columns = get_numeric_columns(records)

    output = []

    for column in columns:

        values = [
            record[column]
            for record in records
            if isinstance(record.get(column), (int, float))
            and math.isfinite(record[column])
        ]

        stats = calculate_statistics(values)

        if stats is None:
            continue

        row = {
            "group": group_name,
            "metric": column,
        }

        row.update(stats)

        output.append(row)

    return output


# ==================================================
# PEARSON CORRELATION
# ==================================================

def pearson_correlation(x, y):

    if len(x) != len(y) or len(x) < 2:
        return None

    mean_x = statistics.mean(x)
    mean_y = statistics.mean(y)

    numerator = sum(
        (a - mean_x) * (b - mean_y)
        for a, b in zip(x, y)
    )

    denominator_x = sum(
        (a - mean_x) ** 2
        for a in x
    )

    denominator_y = sum(
        (b - mean_y) ** 2
        for b in y
    )

    denominator = math.sqrt(
        denominator_x * denominator_y
    )

    if denominator == 0:
        return None

    return numerator / denominator


def calculate_parameter_correlations(records):

    outcome_metrics = [
        "score",
        "survival_rate",
        "mean_final_atp",
        "mean_atp_gained",
        "mean_atp_consumed",
        "movement_success_rate",
        "mean_environment_transitions",
        "mean_mutations",
        "mean_actual_trait_changes",
    ]

    results = []

    for parameter in PARAMETERS:

        for metric in outcome_metrics:

            paired_values = [
                (record.get(parameter), record.get(metric))
                for record in records
                if isinstance(record.get(parameter), (int, float))
                and isinstance(record.get(metric), (int, float))
                and math.isfinite(record[parameter])
                and math.isfinite(record[metric])
            ]

            if len(paired_values) < 2:
                continue

            x = [pair[0] for pair in paired_values]
            y = [pair[1] for pair in paired_values]

            correlation = pearson_correlation(x, y)

            if correlation is None:
                continue

            results.append({
                "parameter": parameter,
                "metric": metric,
                "pearson_r": correlation,
                "observations": len(paired_values),
            })

    return results


# ==================================================
# CSV EXPORT
# ==================================================

def save_csv(filename, records):

    if not records:
        print(f"[WARNING] No data for {filename}")
        return

    output_path = OUTPUT_DIR / filename

    fieldnames = list(records[0].keys())

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(records)

    print(f"Saved: {output_path}")


# ==================================================
# MAIN
# ==================================================

def main():

    print("\n========== STATISTICAL ANALYSIS ==========")

    records = load_all_trials()

    if not records:
        raise RuntimeError(
            "No completed trials found."
        )

    runs = sorted({
        record["run"]
        for record in records
    })

    print(f"Optimization runs: {len(runs)}")
    print(f"Total completed trials: {len(records)}")

    # ------------------------------------------
    # Overall statistics
    # ------------------------------------------

    overall_stats = analyse_group(
        records,
        "ALL_RUNS",
    )

    save_csv(
        "descriptive_statistics.csv",
        overall_stats,
    )

    # ------------------------------------------
    # Individual run statistics
    # ------------------------------------------

    run_stats = []

    for run in runs:

        run_records = [
            record
            for record in records
            if record["run"] == run
        ]

        run_stats.extend(
            analyse_group(
                run_records,
                run,
            )
        )

    save_csv(
        "run_statistics.csv",
        run_stats,
    )

    # ------------------------------------------
    # Parameter correlations
    # ------------------------------------------

    correlations = calculate_parameter_correlations(
        records
    )

    save_csv(
        "parameter_correlations.csv",
        correlations,
    )

    # ------------------------------------------
    # Best trial per run
    # ------------------------------------------

    best_trials = []

    for run in runs:

        run_records = [
            record
            for record in records
            if record["run"] == run
            and isinstance(record.get("score"), (int, float))
        ]

        if not run_records:
            continue

        best = max(
            run_records,
            key=lambda record: record["score"],
        )

        best_trials.append({
            "run": run,
            "trial_number": best["trial_number"],
            "score": best["score"],
            **{
                parameter: best.get(parameter)
                for parameter in PARAMETERS
            },
        })

    save_csv(
        "best_trial_per_run.csv",
        best_trials,
    )

    # ------------------------------------------
    # Print summary
    # ------------------------------------------

    score_values = [
        record["score"]
        for record in records
        if isinstance(record.get("score"), (int, float))
    ]

    print("\n========== SUMMARY ==========")

    print(f"Runs: {len(runs)}")
    print(f"Trials: {len(records)}")
    print(f"Mean trial score: {statistics.mean(score_values):.4f}")
    print(f"Best trial score: {max(score_values):.4f}")
    print(f"Worst trial score: {min(score_values):.4f}")

    print("\nStatistical analysis complete.")


if __name__ == "__main__":
    main()
