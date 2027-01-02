
import csv
import json
import statistics

from pathlib import Path
from datetime import datetime, timezone

from Engine.SimulationEngine.SimulationRunner import SimulationRunner


class SimulationExperiment:

    def __init__(
        self,
        runner=None,
        output_dir=None
    ):

        self.runner = runner or SimulationRunner()

        self.output_dir = (
            Path(output_dir)
            if output_dir is not None
            else (
                Path(__file__).resolve().parents[2]
                / "simulation_results"
            )
        )

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    # ======================================================
    # STATISTICAL HELPERS
    # ======================================================

    @staticmethod
    def _mean(values):

        values = list(values)

        if not values:
            return 0.0

        return statistics.mean(values)

    @staticmethod
    def _median(values):

        values = list(values)

        if not values:
            return 0.0

        return statistics.median(values)

    @staticmethod
    def _stdev(values):

        values = list(values)

        if len(values) < 2:
            return 0.0

        return statistics.stdev(values)

    @classmethod
    def summarize_values(cls, values):

        values = list(values)

        return {
            "n": len(values),
            "mean": cls._mean(values),
            "median": cls._median(values),
            "stdev": cls._stdev(values),
            "minimum": min(values, default=0.0),
            "maximum": max(values, default=0.0)
        }

    # ======================================================
    # EXTRACT REPLICATE METRICS
    # ======================================================

    @staticmethod
    def extract_metrics(result):

        metrics = result["metrics"]

        population = metrics["population"]
        energy = metrics["energy"]
        evolution = metrics["evolution"]
        phenotype = metrics["phenotype"]

        return {
            "seed": result["seed"],
            "environment": result["environment"],

            "turns_completed": result["simulation"][
                "turns_completed"
            ],

            "extinct": population["extinct"],
            "final_population": population["final_population"],
            "peak_population": population["peak_population"],
            "mean_population": population["mean_population"],
            "total_births": population["total_births"],
            "total_deaths": population["total_deaths"],
            "persistence_fraction": population[
                "persistence_fraction"
            ],

            "final_mean_energy": energy[
                "final_mean_energy"
            ],

            "mean_energy_over_time": energy[
                "mean_energy_over_time"
            ],

            "maximum_generation": evolution[
                "maximum_generation"
            ],

            "mutation_events": evolution[
                "mutation_events"
            ],

            "total_turn_mutations": evolution[
                "total_turn_mutations"
            ],

            "mean_genome_length": evolution[
                "mean_genome_length"
            ],

            "mean_shannon_diversity": phenotype[
                "mean_shannon_diversity"
            ]
        }

    # ======================================================
    # CONTROLLED ENVIRONMENT EXPERIMENT
    # ======================================================

    def run_controlled_experiment(
        self,
        replicate_count=10,
        base_seed=None,
        environments=None,
        max_turns=None,
        experiment_name="controlled_environment"
    ):

        raw_results = self.runner.run_paired_replicates(
            replicate_count=replicate_count,
            base_seed=base_seed,
            environments=environments,
            max_turns=max_turns
        )

        summary = self.summarize_paired_results(
            raw_results
        )

        output = {
            "experiment_name": experiment_name,
            "experiment_type": "controlled_environment",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "replicate_count": replicate_count,
            "base_seed": base_seed,
            "max_turns": (
                max_turns
                if max_turns is not None
                else self.runner.max_turns
            ),
            "environments": (
                environments
                if environments is not None
                else self.runner.ENVIRONMENTS
            ),
            "summary": summary,
            "replicates": raw_results
        }

        self.save_experiment(
            output,
            experiment_name
        )

        return output

    # ======================================================
    # SPATIAL EXPERIMENT
    # ======================================================

    def run_spatial_experiment(
        self,
        replicate_count=10,
        base_seed=None,
        max_turns=None,
        experiment_name="spatial_experiment"
    ):

        raw_results = self.runner.run_spatial_replicates(
            replicate_count=replicate_count,
            base_seed=base_seed,
            max_turns=max_turns
        )

        rows = [
            self.extract_metrics(result)
            for result in raw_results
        ]

        summary = self.summarize_rows(rows)

        output = {
            "experiment_name": experiment_name,
            "experiment_type": "spatial",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "replicate_count": replicate_count,
            "base_seed": base_seed,
            "max_turns": (
                max_turns
                if max_turns is not None
                else self.runner.max_turns
            ),
            "summary": summary,
            "replicates": raw_results
        }

        self.save_experiment(
            output,
            experiment_name
        )

        return output

    # ======================================================
    # SUMMARIZE PAIRED ENVIRONMENT RESULTS
    # ======================================================

    def summarize_paired_results(self, raw_results):

        environment_rows = {}

        for replicate in raw_results:

            for environment, result in (
                replicate["environments"].items()
            ):

                row = self.extract_metrics(result)

                environment_rows.setdefault(
                    environment,
                    []
                ).append(row)

        return {
            environment: self.summarize_rows(rows)
            for environment, rows in environment_rows.items()
        }

    # ======================================================
    # SUMMARIZE ROWS
    # ======================================================

    def summarize_rows(self, rows):

        numeric_fields = [
            "turns_completed",
            "final_population",
            "peak_population",
            "mean_population",
            "total_births",
            "total_deaths",
            "persistence_fraction",
            "final_mean_energy",
            "mean_energy_over_time",
            "maximum_generation",
            "mutation_events",
            "total_turn_mutations",
            "mean_genome_length",
            "mean_shannon_diversity"
        ]

        summary = {}

        for field in numeric_fields:

            summary[field] = self.summarize_values(
                row[field]
                for row in rows
            )

        extinct_count = sum(
            bool(row["extinct"])
            for row in rows
        )

        summary["extinction_count"] = extinct_count

        summary["extinction_fraction"] = (
            extinct_count / len(rows)
            if rows else 0.0
        )

        summary["replicate_count"] = len(rows)

        return summary

    # ======================================================
    # PAIRED DIFFERENCES
    # ======================================================

    def calculate_paired_differences(
        self,
        experiment_output,
        reference_environment="deep_sea"
    ):

        replicates = experiment_output["replicates"]

        differences = {}

        for environment in experiment_output["environments"]:

            if environment == reference_environment:
                continue

            values = {
                "final_population": [],
                "persistence_fraction": [],
                "total_births": [],
                "maximum_generation": [],
                "mean_shannon_diversity": []
            }

            for replicate in replicates:

                treatments = replicate["environments"]

                if (
                    reference_environment not in treatments
                    or environment not in treatments
                ):
                    continue

                reference = self.extract_metrics(
                    treatments[reference_environment]
                )

                treatment = self.extract_metrics(
                    treatments[environment]
                )

                for metric in values:

                    values[metric].append(
                        treatment[metric] - reference[metric]
                    )

            differences[environment] = {
                metric: self.summarize_values(metric_values)
                for metric, metric_values in values.items()
            }

        return {
            "reference_environment": reference_environment,
            "differences": differences
        }

    # ======================================================
    # SAVE RESULTS
    # ======================================================

    def save_experiment(
        self,
        experiment_output,
        experiment_name
    ):

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S")

        safe_name = "".join(
            character
            if character.isalnum() or character in "_-"
            else "_"
            for character in experiment_name
        )

        output_path = (
            self.output_dir
            / f"{safe_name}_{timestamp}"
        )

        output_path.mkdir(
            parents=True,
            exist_ok=False
        )

        # ----------------------------------------------
        # Complete raw JSON
        # ----------------------------------------------

        json_path = output_path / "results.json"

        with json_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                experiment_output,
                file,
                indent=4,
                default=str
            )

        # ----------------------------------------------
        # Flat replicate CSV
        # ----------------------------------------------

        csv_rows = []

        if experiment_output["experiment_type"] == (
            "controlled_environment"
        ):

            for replicate in experiment_output["replicates"]:

                for environment, result in (
                    replicate["environments"].items()
                ):

                    row = self.extract_metrics(result)

                    row["replicate"] = replicate["replicate"]

                    csv_rows.append(row)

        else:

            for replicate in experiment_output["replicates"]:

                row = self.extract_metrics(replicate)

                row["replicate"] = replicate["replicate"]

                csv_rows.append(row)

        if csv_rows:

            csv_path = output_path / "replicate_metrics.csv"

            with csv_path.open(
                "w",
                newline="",
                encoding="utf-8"
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=list(csv_rows[0].keys())
                )

                writer.writeheader()
                writer.writerows(csv_rows)

        # ----------------------------------------------
        # Summary JSON
        # ----------------------------------------------

        summary_path = output_path / "summary.json"

        with summary_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                experiment_output["summary"],
                file,
                indent=4,
                default=str
            )

        return output_path
