import csv
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path
import secrets


from Engine.SimulationEngine.PopulationSimulationRunner import (
    PopulationSimulationRunner
)


class PopulationExperiment:

    def __init__(self, runner=None, output_dir=None):
        self.runner = runner or PopulationSimulationRunner(
            tile_count=60, initial_energy=100.0, max_turns=500
        )
        self.output_dir = (
            Path(output_dir) if output_dir is not None
            else Path(__file__).resolve().parents[2] / "simulation_results"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _write_csv(path, rows):
        if not rows:
            path.write_text("", encoding="utf-8")
            return
        # Flatten nested values for CSV readability.
        normalized = []
        for row in rows:
            normalized.append({
                key: (
                    json.dumps(value, ensure_ascii=False, default=str)
                    if isinstance(value, (dict, list, tuple)) else value
                )
                for key, value in row.items()
            })
        fields = list(normalized[0].keys())
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(normalized)

    @staticmethod
    def _summary(rows, field):
        values = [float(row[field]) for row in rows]
        if not values:
            return {"n": 0, "mean": 0, "median": 0, "stdev": 0, "min": 0, "max": 0}
        return {
            "n": len(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values),
            "max": max(values)
        }

    def run(
        self,
        initial_population=500,
        replicates=10,
        environment="deep_sea",
        max_turns=500,
        base_seed=None,
        experiment_name="deep_sea_population_screening"
    ):
        if replicates < 1:
            raise ValueError("replicates must be at least 1.")
        if initial_population < 1:
            raise ValueError("initial_population must be at least 1.")
        if max_turns < 1:
            raise ValueError("max_turns must be at least 1.")
        if base_seed is None:
            raise ValueError("base_seed must be an integer for reproducibility.")

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(
            c if c.isalnum() or c in "_-" else "_"
            for c in experiment_name
        )
        output_path = self.output_dir / f"{safe_name}_{stamp}"
        output_path.mkdir(parents=True, exist_ok=False)

        replicate_rows = []
        all_organisms = []
        all_lineages = []
        all_population_history = []
        all_mutations = []
        replicate_summaries = []

        for index in range(replicates):
            replicate_number = index + 1
            seed = secrets.randbelow(2**32)
            result = self.runner.run_population_replicate(
                seed=seed,
                initial_population=initial_population,
                environment=environment,
                max_turns=max_turns
            )

            replicate_dir = output_path / f"replicate_{index + 1:03d}"
            replicate_dir.mkdir()

            for row in result["organisms"]:
                row["replicate"] = index + 1
                all_organisms.append(row)
            for row in result["lineages"]:
                row["replicate"] = index + 1
                all_lineages.append(row)
            for row in result["mutation_events"]:
                row["replicate"] = index + 1
                all_mutations.append(row)
            for row in result["simulation"]["turn_history"]:
                all_population_history.append({
                    "replicate": index + 1,
                    **row
                })

            metrics = result["metrics"]
            pop = metrics["population"]
            evo = metrics["evolution"]
            phen = metrics["phenotype"]
            row = {
                "replicate": index + 1,
                "seed": seed,
                "environment": environment,
                "initial_population": pop["initial_population"],
                "final_population": pop["final_population"],
                "peak_population": pop["peak_population"],
                "mean_population": pop["mean_population"],
                "total_registered": pop["total_registered"],
                "total_births": pop["total_births"],
                "total_deaths": pop["total_deaths"],
                "extinct": pop["extinct"],
                "turns_completed": result["simulation"]["turns_completed"],
                "maximum_generation": evo["maximum_generation"],
                "mutation_events": evo["mutation_events"],
                "mean_genome_length": evo["mean_genome_length"],
                "mean_shannon_diversity": phen["mean_shannon_diversity"],
                "founder_lineages_surviving": sum(
                    not item["extinct"] for item in result["lineages"]
                ),
                "founder_lineages_extinct": sum(
                    item["extinct"] for item in result["lineages"]
                )
            }
            replicate_rows.append(row)
            replicate_summaries.append({
                "replicate": index + 1,
                "seed": seed,
                "metrics": result["metrics"],
                "simulation_statistics": {
                    key: value for key, value in result["simulation"].items()
                    if key not in ("events", "turn_history")
                },
                "ancestor_genome": result["ancestor_genome"]
            })

            self._write_csv(replicate_dir / "organisms.csv", result["organisms"])
            self._write_csv(replicate_dir / "lineages.csv", result["lineages"])
            self._write_csv(
                replicate_dir / "population_history.csv",
                result["simulation"]["turn_history"]
            )
            self._write_csv(
                replicate_dir / "mutation_history.csv",
                result["mutation_events"]
            )
            with (replicate_dir / "summary.json").open("w", encoding="utf-8") as f:
                json.dump(
                    {
                        "replicate": index + 1,
                        "seed": seed,
                        "metrics": result["metrics"],
                        "simulation_statistics": {
                            key: value for key, value in result["simulation"].items()
                            if key not in ("events", "turn_history")
                        },
                        "ancestor_genome": result["ancestor_genome"]
                    },
                    f, indent=2, default=str
                )

        self._write_csv(output_path / "replicate_metrics.csv", replicate_rows)
        self._write_csv(output_path / "organisms.csv", all_organisms)
        self._write_csv(output_path / "lineages.csv", all_lineages)
        self._write_csv(output_path / "population_history.csv", all_population_history)
        self._write_csv(output_path / "mutation_history.csv", all_mutations)

        numeric_fields = [
            "final_population", "peak_population", "mean_population",
            "total_births", "total_deaths", "maximum_generation",
            "mutation_events", "mean_genome_length",
            "mean_shannon_diversity", "founder_lineages_surviving",
            "founder_lineages_extinct"
        ]
        summary = {
            "experiment_name": experiment_name,
            "experiment_type": "multi_founder_population",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "environment": environment,
            "initial_population_per_replicate": initial_population,
            "replicates": replicates,
            "max_turns": max_turns,
            "base_seed": base_seed,
            "tile_count": self.runner.tile_count,
            "gene_duplication": False,
            "metrics": {
                field: self._summary(replicate_rows, field)
                for field in numeric_fields
            },
            "extinction_replicates": sum(bool(r["extinct"]) for r in replicate_rows),
            "replicate_count": len(replicate_rows)
        }
        with (output_path / "summary.json").open("w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, default=str)

        # Keep the event-level data too; useful for auditing the simulation.
        with (output_path / "replicate_summaries.json").open("w", encoding="utf-8") as f:
            json.dump(replicate_summaries, f, indent=2, default=str)

        return {
            "output_path": str(output_path),
            "summary": summary,
            "replicate_metrics": replicate_rows
        }
