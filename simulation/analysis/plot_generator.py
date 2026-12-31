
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

BASE_PARAMETERS = [
    "atp_multiplier",
    "mutation_lambda",
    "interaction_probability",
    "cooperation_probability",
    "max_contribution_fraction",
    "benefit_cost_ratio",
    "max_interactions_per_bacterium_per_round",
]

CORE_BIOLOGICAL_METRICS = [
    "survival_rate",
    "mean_final_atp",
    "mean_survivor_atp",
    "mean_atp_gained",
    "mean_atp_consumed",
    "mean_atp_balance",
    "movement_success_rate",
    "mean_environment_transitions",
    "mean_mutations",
    "mean_actual_trait_changes",
    "mean_nutritional_strategy_changes",
    "mean_phenotype_changes",
    "initial_nutritional_strategy_richness",
    "final_nutritional_strategy_richness",
    "survivor_nutritional_strategy_richness",
    "initial_nutritional_strategy_shannon_entropy",
    "final_nutritional_strategy_shannon_entropy",
    "survivor_nutritional_strategy_shannon_entropy",
    "initial_nutritional_strategy_normalized_shannon_entropy",
    "final_nutritional_strategy_normalized_shannon_entropy",
    "survivor_nutritional_strategy_normalized_shannon_entropy",
    "initial_complete_phenotype_richness",
    "final_complete_phenotype_richness",
    "survivor_complete_phenotype_richness",
    "initial_complete_phenotype_normalized_shannon_entropy",
    "final_complete_phenotype_normalized_shannon_entropy",
    "survivor_complete_phenotype_normalized_shannon_entropy",
]

NUTRITIONAL_PREFIXES = (
    "initial_strategy_frequency_",
    "final_strategy_frequency_",
    "survivor_strategy_frequency_",
    "survival_rate_initial_strategy_",
)

TRAIT_PREFIXES = (
    "initial_frequency_",
    "final_frequency_",
    "survivor_frequency_",
)

PHENOTYPE_PREFIXES = (
    "initial_complete_phenotype_frequency_",
    "final_complete_phenotype_frequency_",
    "survivor_complete_phenotype_frequency_",
)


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
# COLUMN DISCOVERY
# ==================================================

def get_numeric_columns(records):

    columns = set()

    for record in records:

        for key, value in record.items():

            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            ):
                columns.add(key)

    return columns


def discover_parameters(records):

    numeric_columns = get_numeric_columns(records)

    parameters = [
        name
        for name in BASE_PARAMETERS
        if name in numeric_columns
    ]

    fitness_parameters = sorted(
        name
        for name in numeric_columns
        if name.startswith("fitness_")
    )

    return parameters + fitness_parameters


def discover_biological_metrics(records, parameters):

    numeric_columns = get_numeric_columns(records)

    excluded = {
        "trial_number",
        "score",
        "simulation_seed",
        "game_seeds",
    }

    excluded.update(parameters)

    excluded.update({
        "total_bacteria",
        "total_survivors",
        "total_survivors_with_phenotype_data",
        "total_bacteria_with_phenotype_data",
    })

    return sorted(
        numeric_columns - excluded
    )


def discover_metric_groups(metrics):

    nutritional = [
        metric
        for metric in metrics
        if metric.startswith(NUTRITIONAL_PREFIXES)
    ]

    traits = [
        metric
        for metric in metrics
        if metric.startswith(TRAIT_PREFIXES)
    ]

    phenotypes = [
        metric
        for metric in metrics
        if metric.startswith(PHENOTYPE_PREFIXES)
    ]

    diversity = [
        metric
        for metric in metrics
        if (
            "richness" in metric
            or "entropy" in metric
        )
    ]

    return {
        "nutritional": nutritional,
        "traits": traits,
        "phenotypes": phenotypes,
        "diversity": diversity,
    }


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


def get_paired_values(records, first, second):

    paired = []

    for record in records:

        x = record.get(first)
        y = record.get(second)

        if (
            isinstance(x, (int, float))
            and isinstance(y, (int, float))
            and math.isfinite(x)
            and math.isfinite(y)
        ):
            paired.append((x, y))

    return paired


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


def safe_filename(value):

    return (
        value.replace("+", "_")
        .replace(" ", "_")
        .replace("/", "_")
        .replace(":", "_")
    )


# ==================================================
# CORRELATION
# ==================================================

def pearson_correlation(x, y):

    if len(x) < 2:
        return None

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
        return None

    return numerator / denominator


def calculate_correlation(records, first, second):

    paired = get_paired_values(
        records,
        first,
        second,
    )

    if len(paired) < 2:
        return None

    x = [item[0] for item in paired]
    y = [item[1] for item in paired]

    return pearson_correlation(x, y)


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

            current_best = max(current_best, score)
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
    plt.xticks(rotation=20)
    plt.grid(axis="y", alpha=0.3)

    save_figure("score_distribution.png")


# ==================================================
# 3. PARAMETER VS SCORE
# ==================================================

def plot_parameter_relationships(records, parameters):

    for parameter in parameters:

        paired = get_paired_values(
            records,
            parameter,
            "score",
        )

        if len(paired) < 2:
            continue

        x = [item[0] for item in paired]
        y = [item[1] for item in paired]

        plt.figure(figsize=(8, 6))

        plt.scatter(
            x,
            y,
            alpha=0.65,
        )

        plt.xlabel(parameter)
        plt.ylabel("Balance score")
        plt.title(f"{parameter} vs Ecosystem Balance Score")
        plt.grid(alpha=0.3)

        save_figure(
            f"parameter_vs_score_{safe_filename(parameter)}.png"
        )


# ==================================================
# 4. PARAMETER VS BIOLOGICAL METRICS
# ==================================================

def plot_parameter_vs_biology(
    records,
    parameters,
    metrics,
):

    for parameter in parameters:

        for metric in metrics:

            paired = get_paired_values(
                records,
                parameter,
                metric,
            )

            if len(paired) < 2:
                continue

            x = [item[0] for item in paired]
            y = [item[1] for item in paired]

            plt.figure(figsize=(8, 6))

            plt.scatter(
                x,
                y,
                alpha=0.65,
            )

            plt.xlabel(parameter)
            plt.ylabel(metric)
            plt.title(f"{parameter} vs {metric}")
            plt.grid(alpha=0.3)

            save_figure(
                f"{safe_filename(parameter)}_vs_{safe_filename(metric)}.png"
            )


# ==================================================
# 5. BIOLOGICAL METRIC DISTRIBUTIONS
# ==================================================

def plot_biological_distributions(records, metrics):

    runs = sorted({
        record["run"]
        for record in records
    })

    for metric in metrics:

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
        plt.title(f"{metric} Across Optimization Runs")
        plt.xticks(rotation=20)
        plt.grid(axis="y", alpha=0.3)

        save_figure(
            f"distribution_{safe_filename(metric)}.png"
        )


# ==================================================
# 6. NUTRITIONAL STRATEGY ANALYSIS
# ==================================================

def plot_nutritional_strategy_frequencies(records, metrics):

    selected = [
        metric
        for metric in metrics
        if metric.startswith((
            "initial_strategy_frequency_",
            "final_strategy_frequency_",
            "survivor_strategy_frequency_",
        ))
    ]

    if not selected:
        print("No nutritional strategy frequency metrics found.")
        return

    for metric in selected:

        values = get_values(records, metric)

        if not values:
            continue

        plt.figure(figsize=(9, 5))

        plt.hist(
            values,
            bins=15,
            alpha=0.75,
        )

        plt.xlabel(metric)
        plt.ylabel("Optimization trials")
        plt.title(f"Distribution of {metric}")
        plt.grid(alpha=0.3)

        save_figure(
            f"strategy_distribution_{safe_filename(metric)}.png"
        )


# ==================================================
# 7. INITIAL STRATEGY SURVIVAL
# ==================================================

def plot_strategy_survival(records, metrics):

    selected = [
        metric
        for metric in metrics
        if metric.startswith("survival_rate_initial_strategy_")
    ]

    if not selected:
        print("No initial strategy survival metrics found.")
        return

    labels = []
    means = []

    for metric in selected:

        values = get_values(records, metric)

        if not values:
            continue

        labels.append(
            metric.replace("survival_rate_initial_strategy_", "")
        )

        means.append(
            sum(values) / len(values)
        )

    if not means:
        return

    plt.figure(figsize=(12, 6))

    plt.bar(labels, means)

    plt.xlabel("Initial nutritional strategy")
    plt.ylabel("Mean survival rate")
    plt.title("Survival Rate by Initial Nutritional Strategy")
    plt.xticks(rotation=45, ha="right")
    plt.ylim(0, 1)
    plt.grid(axis="y", alpha=0.3)

    save_figure("initial_strategy_survival.png")


# ==================================================
# 8. PHENOTYPE DIVERSITY
# ==================================================

def plot_diversity_metrics(records, metrics):

    selected = [
        metric
        for metric in metrics
        if (
            "richness" in metric
            or "normalized_shannon_entropy" in metric
        )
    ]

    for metric in selected:

        paired = get_paired_values(
            records,
            "score",
            metric,
        )

        if len(paired) < 2:
            continue

        x = [item[0] for item in paired]
        y = [item[1] for item in paired]

        plt.figure(figsize=(8, 6))

        plt.scatter(
            x,
            y,
            alpha=0.65,
        )

        plt.xlabel("Balance score")
        plt.ylabel(metric)
        plt.title(f"Balance Score vs {metric}")
        plt.grid(alpha=0.3)

        save_figure(
            f"score_vs_{safe_filename(metric)}.png"
        )


# ==================================================
# 9. CORRELATION HEATMAP
# ==================================================

def plot_correlation_heatmap(
    records,
    parameters,
    metrics,
):

    columns = parameters + ["score"] + [
        metric
        for metric in metrics
        if metric not in parameters and metric != "score"
    ]

    columns = list(dict.fromkeys(columns))

    if len(columns) < 2:
        return

    matrix = []

    for first in columns:

        row = []

        for second in columns:

            correlation = calculate_correlation(
                records,
                first,
                second,
            )

            row.append(
                correlation if correlation is not None else 0.0
            )

        matrix.append(row)

    size = max(12, min(24, len(columns) * 0.35))

    fig, ax = plt.subplots(
        figsize=(size, size * 0.8)
    )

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
        rotation=90,
        fontsize=7,
    )

    ax.set_yticklabels(
        columns,
        fontsize=7,
    )

    # Avoid unreadable annotation on very large matrices.
    if len(columns) <= 45:

        for i in range(len(columns)):

            for j in range(len(columns)):

                ax.text(
                    j,
                    i,
                    f"{matrix[i][j]:.2f}",
                    ha="center",
                    va="center",
                    fontsize=5,
                )

    ax.set_title(
        "Optimization Parameters and Biological Metric Correlations"
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Pearson correlation",
    )

    save_figure("correlation_heatmap.png")


# ==================================================
# 10. PARAMETER-METRIC CORRELATION CSV
# ==================================================

def export_parameter_correlations(
    records,
    parameters,
    metrics,
):

    output_path = OUTPUT_DIR / "parameter_biology_correlations.csv"

    fields = [
        "parameter",
        "biological_metric",
        "pearson_correlation",
        "sample_count",
    ]

    rows = []

    for parameter in parameters:

        for metric in metrics:

            paired = get_paired_values(
                records,
                parameter,
                metric,
            )

            if len(paired) < 2:
                continue

            correlation = pearson_correlation(
                [item[0] for item in paired],
                [item[1] for item in paired],
            )

            if correlation is None:
                continue

            rows.append({
                "parameter": parameter,
                "biological_metric": metric,
                "pearson_correlation": correlation,
                "sample_count": len(paired),
            })

    rows.sort(
        key=lambda row: abs(row["pearson_correlation"]),
        reverse=True,
    )

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved: {output_path}")


# ==================================================
# MAIN
# ==================================================

def main():

    print("\n========== OPTIMIZATION ANALYSIS ==========")

    records = load_trials()

    if not records:
        raise RuntimeError(
            "No completed trial data found."
        )

    parameters = discover_parameters(records)

    biological_metrics = discover_biological_metrics(
        records,
        parameters,
    )

    groups = discover_metric_groups(
        biological_metrics
    )

    print(f"Completed trials loaded: {len(records)}")
    print(f"Optimization parameters discovered: {len(parameters)}")
    print(f"Biological metrics discovered: {len(biological_metrics)}")

    print("\nOptimization parameters:")

    for parameter in parameters:
        print(f"  {parameter}")

    print("\nMetric groups:")
    print(f"  Nutritional metrics: {len(groups['nutritional'])}")
    print(f"  Trait metrics: {len(groups['traits'])}")
    print(f"  Complete phenotype metrics: {len(groups['phenotypes'])}")
    print(f"  Diversity metrics: {len(groups['diversity'])}")

    if len(parameters) < 27:
        print(
            "\nWARNING: Fewer than 27 optimization parameters "
            "were discovered. Check whether the trials.csv files "
            "were generated by the updated optimizer."
        )

    if not groups["nutritional"]:
        print(
            "\nWARNING: No nutritional metrics found. "
            "The loaded optimization trials may predate the "
            "updated SimulationRunner."
        )

    plot_convergence(records)

    plot_score_distribution(records)

    plot_parameter_relationships(
        records,
        parameters,
    )

    plot_parameter_vs_biology(
        records,
        parameters,
        biological_metrics,
    )

    plot_biological_distributions(
        records,
        biological_metrics,
    )

    plot_nutritional_strategy_frequencies(
        records,
        biological_metrics,
    )

    plot_strategy_survival(
        records,
        biological_metrics,
    )

    plot_diversity_metrics(
        records,
        biological_metrics,
    )

    plot_correlation_heatmap(
        records,
        parameters,
        biological_metrics,
    )

    export_parameter_correlations(
        records,
        parameters,
        biological_metrics,
    )

    print("\nAnalysis complete.")
    print(f"Plots and correlation data: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
