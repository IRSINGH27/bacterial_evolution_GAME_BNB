
import csv
import math

from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


# ==================================================
# CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESULTS_DIR = PROJECT_ROOT / "optimization_results"

OUTPUT_DIR = RESULTS_DIR / "analysis" / "plots"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


PARAMETERS = [
    "atp_multiplier",
    "energy_source_scale",
    "carbon_source_scale",
    "electron_donor_scale",
    "respiration_scale",
    "mutation_lambda",
]

BIOLOGICAL_METRICS = [
    "survival_rate",
    "mean_final_atp",
    "mean_atp_gained",
    "mean_atp_consumed",
    "movement_success_rate",
    "mean_environment_transitions",
    "mean_mutations",
    "mean_actual_trait_changes",
]


# ==================================================
# DATA LOADING
# ==================================================

def load_trials():

    records = []

    for run_dir in sorted(RESULTS_DIR.glob("run_*")):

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
                        number = float(value)

                        record[key] = (
                            number
                            if math.isfinite(number)
                            else None
                        )

                    except (ValueError, TypeError):
                        record[key] = value

                records.append(record)

    return records


# ==================================================
# HELPERS
# ==================================================

def get_values(records, column):

    return [
        record[column]
        for record in records
        if isinstance(record.get(column), (int, float))
        and math.isfinite(record[column])
    ]


def save_figure(filename):

    path = OUTPUT_DIR / filename

    plt.tight_layout()
    plt.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    print(f"Saved: {path}")


# ==================================================
# 1. OPTIMIZATION CONVERGENCE
# ==================================================

def plot_convergence(records):

    plt.figure(figsize=(10, 6))

    runs = sorted({
        record["run"]
        for record in records
    })

    for run in runs:

        run_records = sorted(
            [
                record
                for record in records
                if record["run"] == run
            ],
            key=lambda record: record["trial_number"],
        )

        trials = []
        scores = []

        for record in run_records:

            if record.get("score") is None:
                continue

            trials.append(record["trial_number"])
            scores.append(record["score"])

        if not scores:
            continue

        best_so_far = []
        current_best = float("-inf")

        for score in scores:

            current_best = max(
                current_best,
                score,
            )

            best_so_far.append(current_best)

        plt.plot(
            trials,
            scores,
            marker=".",
            alpha=0.35,
            label=f"{run} trial score",
        )

        plt.plot(
            trials,
            best_so_far,
            linewidth=2,
            label=f"{run} best so far",
        )

    plt.xlabel("Trial number")
    plt.ylabel("Balance score")
    plt.title("Bayesian Optimization Convergence")
    plt.legend(fontsize=8)
    plt.grid(alpha=0.3)

    save_figure("optimization_convergence.png")


# ==================================================
# 2. SCORE DISTRIBUTION
# ==================================================

def plot_score_distribution(records):

    plt.figure(figsize=(9, 6))

    runs = sorted({
        record["run"]
        for record in records
    })

    data = []

    labels = []

    for run in runs:

        run_records = [
            record
            for record in records
            if record["run"] == run
        ]

        scores = get_values(
            run_records,
            "score",
        )

        if scores:
            data.append(scores)
            labels.append(run)

    if not data:
        plt.close()
        return

    plt.boxplot(
        data,
        tick_labels=labels,
        showmeans=True,
    )

    plt.ylabel("Balance score")
    plt.title("Balance Score Distribution Across Runs")
    plt.grid(axis="y", alpha=0.3)

    plt.xticks(rotation=20)

    save_figure("score_distribution.png")


# ==================================================
# 3. PARAMETER VS BALANCE SCORE
# ==================================================

def plot_parameter_relationships(records):

    for parameter in PARAMETERS:

        x = []
        y = []

        for record in records:

            parameter_value = record.get(parameter)
            score = record.get("score")

            if (
                isinstance(parameter_value, (int, float))
                and isinstance(score, (int, float))
            ):

                x.append(parameter_value)
                y.append(score)

        if len(x) < 2:
            continue

        plt.figure(figsize=(8, 6))

        plt.scatter(
            x,
            y,
            alpha=0.65,
        )

        plt.xlabel(parameter)
        plt.ylabel("Balance score")
        plt.title(
            f"{parameter} vs Ecosystem Balance Score"
        )

        plt.grid(alpha=0.3)

        save_figure(
            f"parameter_vs_score_{parameter}.png"
        )


# ==================================================
# 4. PARAMETER VS BIOLOGICAL METRICS
# ==================================================

def plot_parameter_vs_biology(records):

    selected_metrics = [
        "survival_rate",
        "mean_final_atp",
        "mean_environment_transitions",
        "mean_actual_trait_changes",
    ]

    for parameter in PARAMETERS:

        for metric in selected_metrics:

            x = []
            y = []

            for record in records:

                parameter_value = record.get(parameter)
                metric_value = record.get(metric)

                if (
                    isinstance(parameter_value, (int, float))
                    and isinstance(metric_value, (int, float))
                ):

                    x.append(parameter_value)
                    y.append(metric_value)

            if len(x) < 2:
                continue

            plt.figure(figsize=(8, 6))

            plt.scatter(
                x,
                y,
                alpha=0.65,
            )

            plt.xlabel(parameter)
            plt.ylabel(metric)

            plt.title(
                f"{parameter} vs {metric}"
            )

            plt.grid(alpha=0.3)

            save_figure(
                f"{parameter}_vs_{metric}.png"
            )


# ==================================================
# 5. BIOLOGICAL METRIC DISTRIBUTIONS
# ==================================================

def plot_biological_distributions(records):

    runs = sorted({
        record["run"]
        for record in records
    })

    for metric in BIOLOGICAL_METRICS:

        data = []
        labels = []

        for run in runs:

            run_records = [
                record
                for record in records
                if record["run"] == run
            ]

            values = get_values(
                run_records,
                metric,
            )

            if values:
                data.append(values)
                labels.append(run)

        if not data:
            continue

        plt.figure(figsize=(9, 6))

        plt.boxplot(
            data,
            tick_labels=labels,
            showmeans=True,
        )

        plt.ylabel(metric)
        plt.title(
            f"{metric} Across Optimization Runs"
        )

        plt.xticks(rotation=20)
        plt.grid(axis="y", alpha=0.3)

        save_figure(
            f"distribution_{metric}.png"
        )


# ==================================================
# 6. PARAMETER CORRELATION HEATMAP
# ==================================================

def pearson_correlation(x, y):

    if len(x) < 2:
        return 0.0

    mean_x = sum(x) / len(x)
    mean_y = sum(y) / len(y)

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
        return 0.0

    return numerator / denominator


def plot_correlation_heatmap(records):

    columns = PARAMETERS + [
        "score",
        "survival_rate",
        "mean_final_atp",
        "mean_environment_transitions",
        "mean_actual_trait_changes",
    ]

    matrix = []

    for first in columns:

        row = []

        for second in columns:

            paired = [
                (record.get(first), record.get(second))
                for record in records
                if isinstance(record.get(first), (int, float))
                and isinstance(record.get(second), (int, float))
            ]

            if not paired:
                correlation = 0.0

            else:

                x = [pair[0] for pair in paired]
                y = [pair[1] for pair in paired]

                correlation = pearson_correlation(x, y)

            row.append(correlation)

        matrix.append(row)

    fig, ax = plt.subplots(figsize=(13, 10))

    image = ax.imshow(
        matrix,
        vmin=-1,
        vmax=1,
        aspect="auto",
    )

    ax.set_xticks(range(len(columns)))
    ax.set_yticks(range(len(columns)))

    ax.set_xticklabels(
        columns,
        rotation=45,
        ha="right",
    )

    ax.set_yticklabels(columns)

    for i in range(len(columns)):

        for j in range(len(columns)):

            ax.text(
                j,
                i,
                f"{matrix[i][j]:.2f}",
                ha="center",
                va="center",
                fontsize=7,
            )

    ax.set_title(
        "Parameter and Biological Metric Correlations"
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Pearson correlation",
    )

    save_figure("correlation_heatmap.png")


# ==================================================
# MAIN
# ==================================================

def main():

    print("\n========== PLOT GENERATION ==========")

    records = load_trials()

    if not records:
        raise RuntimeError(
            "No completed trial data found."
        )

    print(f"Trials loaded: {len(records)}")

    plot_convergence(records)

    plot_score_distribution(records)

    plot_parameter_relationships(records)

    plot_parameter_vs_biology(records)

    plot_biological_distributions(records)

    plot_correlation_heatmap(records)

    print("\nPlot generation complete.")


if __name__ == "__main__":
    main()
