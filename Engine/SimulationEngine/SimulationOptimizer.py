
import argparse
import csv
import json
import math
import statistics
import tempfile

from datetime import datetime, timezone
from pathlib import Path

from Engine.SimulationEngine.SimulationRunner import SimulationRunner


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class SimulationOptimizer:
    """
    Optimizes biological parameters using repeated, paired
    simulations across multiple environments.

    The biological engines are not modified. Each trial receives
    temporary copies of the metabolism and replication configs.

    Optimization direction: minimize loss.
    """

    # ======================================================
    # INITIAL PARAMETER SEARCH SPACE
    # ======================================================

    PARAMETER_SPACE = {
        "atp_yield_multiplier": {
            "low": 1.0,
            "high": 100.0,
            "log": True
        },

        "replication_cost_multiplier": {
            "low": 0.1,
            "high": 3.0,
            "log": True
        },

        "division_threshold": {
            "low": 100.0,
            "high": 300.0,
            "log": False
        },

        "daughter_initial_energy": {
            "low": 25.0,
            "high": 150.0,
            "log": False
        }
    }

    # ======================================================
    # ENVIRONMENT SUCCESS THRESHOLDS
    # ======================================================

    MIN_REPRODUCTION_RATE = 0.50
    MIN_PERSISTENCE = 0.80
    MIN_GROWTH_RATE = 0.50

    # Penalty applied when the selected environmental
    # success requirement is not met.
    ENVIRONMENT_FAILURE_PENALTY = 2.0

    # ======================================================
    # INITIALIZATION
    # ======================================================

    def __init__(
        self,
        config_path=None,
        output_dir=None
    ):

        self.config_path = (
            Path(config_path)
            if config_path is not None
            else (
                PROJECT_ROOT
                / "Engine"
                / "SimulationEngine"
                / "config"
                / "optimization.json"
            )
        )

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Optimization config not found: "
                f"{self.config_path}"
            )

        with self.config_path.open(
            "r",
            encoding="utf-8"
        ) as file:
            self.config = json.load(file)

        self.optimization_config = self.config.get(
            "optimization",
            {}
        )

        self.environments = self.optimization_config.get(
            "environments",
            SimulationRunner.ENVIRONMENTS
        )

        self.environment_mode = (
            self.optimization_config.get(
                "environment_mode",
                "most_environments"
            )
        )

        self.minimum_successful_environments = (
            self.optimization_config.get(
                "minimum_successful_environments",
                3
            )
        )

        self.replicates_per_environment = int(
            self.optimization_config.get(
                "replicates_per_environment",
                10
            )
        )

        self.max_turns = int(
            self.optimization_config.get(
                "max_turns",
                100
            )
        )

        self.objectives = self.optimization_config.get(
            "objectives",
            {}
        )

        self._validate_config()

        self.base_runner = SimulationRunner()

        self.output_dir = (
            Path(output_dir)
            if output_dir is not None
            else PROJECT_ROOT / "optimization_results"
        )

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.trial_results = []

    # ======================================================
    # VALIDATION
    # ======================================================

    def _validate_config(self):

        valid_modes = {
            "all_environments",
            "at_least_one",
            "most_environments"
        }

        if self.environment_mode not in valid_modes:
            raise ValueError(
                f"Invalid environment_mode: "
                f"{self.environment_mode}"
            )

        if not self.environments:
            raise ValueError(
                "At least one environment is required."
            )

        invalid = [
            environment
            for environment in self.environments
            if environment not in SimulationRunner.ENVIRONMENTS
        ]

        if invalid:
            raise ValueError(
                f"Invalid environments: {invalid}"
            )

        if self.replicates_per_environment < 1:
            raise ValueError(
                "replicates_per_environment must be at least 1."
            )

        if self.max_turns < 1:
            raise ValueError(
                "max_turns must be at least 1."
            )

        if self.environment_mode == "most_environments":

            if not (
                1 <= self.minimum_successful_environments
                <= len(self.environments)
            ):
                raise ValueError(
                    "minimum_successful_environments must "
                    "be between 1 and the number of environments."
                )

        active_objectives = [
            enabled
            for enabled in self.objectives.values()
            if enabled
        ]

        if not any(active_objectives):
            raise ValueError(
                "At least one optimization objective "
                "must be enabled."
            )

    # ======================================================
    # PARAMETER SAMPLING
    # ======================================================

    def suggest_parameters(self, trial):

        atp = trial.suggest_float(
            "atp_yield_multiplier",
            self.PARAMETER_SPACE[
                "atp_yield_multiplier"
            ]["low"],
            self.PARAMETER_SPACE[
                "atp_yield_multiplier"
            ]["high"],
            log=True
        )

        replication_cost = trial.suggest_float(
            "replication_cost_multiplier",
            self.PARAMETER_SPACE[
                "replication_cost_multiplier"
            ]["low"],
            self.PARAMETER_SPACE[
                "replication_cost_multiplier"
            ]["high"],
            log=True
        )

        division_threshold = trial.suggest_float(
            "division_threshold",
            self.PARAMETER_SPACE[
                "division_threshold"
            ]["low"],
            self.PARAMETER_SPACE[
                "division_threshold"
            ]["high"]
        )

        # Keep daughter energy below the division threshold.
        daughter_maximum = min(
            self.PARAMETER_SPACE[
                "daughter_initial_energy"
            ]["high"],
            division_threshold - 1.0
        )

        daughter_energy = trial.suggest_float(
            "daughter_initial_energy",
            self.PARAMETER_SPACE[
                "daughter_initial_energy"
            ]["low"],
            daughter_maximum
        )

        return {
            "atp_yield_multiplier": atp,
            "replication_cost_multiplier": replication_cost,
            "division_threshold": division_threshold,
            "daughter_initial_energy": daughter_energy
        }

    # ======================================================
    # TEMPORARY CONFIGURATION FILES
    # ======================================================

    @staticmethod
    def _read_json(path):

        with Path(path).open(
            "r",
            encoding="utf-8"
        ) as file:
            return json.load(file)

    @staticmethod
    def _write_json(data, path):

        with Path(path).open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                data,
                file,
                indent=4
            )

    def create_trial_configs(
        self,
        parameters,
        temporary_directory
    ):

        temporary_directory = Path(
            temporary_directory
        )

        metabolism_config = self._read_json(
            self.base_runner.metabolism_config_path
        )

        replication_config = self._read_json(
            self.base_runner.replication_config_path
        )

        metabolism = metabolism_config["metabolism"]

        replication = replication_config["replication"]

        metabolism["atp_yield"]["multiplier"] = (
            parameters["atp_yield_multiplier"]
        )

        metabolism["replication_cost"]["multiplier"] = (
            parameters["replication_cost_multiplier"]
        )

        replication["division_threshold"] = (
            parameters["division_threshold"]
        )

        replication["daughter_initial_energy"] = (
            parameters["daughter_initial_energy"]
        )

        metabolism_path = (
            temporary_directory / "metabolism.json"
        )

        replication_path = (
            temporary_directory / "replication.json"
        )

        self._write_json(
            metabolism_config,
            metabolism_path
        )

        self._write_json(
            replication_config,
            replication_path
        )

        return metabolism_path, replication_path

    # ======================================================
    # ENERGY STABILITY
    # ======================================================

    @staticmethod
    def calculate_energy_instability(energy_history):
        """
        Calculates temporal energy variability.

        Uses coefficient of variation, normalized to [0, 1).

        Lower values indicate more stable mean energy.
        """

        values = [
            float(value)
            for value in energy_history
            if math.isfinite(float(value))
        ]

        if len(values) < 2:
            return 1.0

        mean_absolute_energy = statistics.mean(
            abs(value)
            for value in values
        )

        if mean_absolute_energy <= 1e-12:
            return 1.0

        standard_deviation = statistics.pstdev(values)

        coefficient_of_variation = (
            standard_deviation / mean_absolute_energy
        )

        return (
            coefficient_of_variation
            / (1.0 + coefficient_of_variation)
        )

    # ======================================================
    # REPLICATE EXTRACTION
    # ======================================================

    @staticmethod
    def extract_replicate_data(result):

        metrics = result["metrics"]

        population = metrics["population"]
        energy = metrics["energy"]
        evolution = metrics["evolution"]

        energy_history = energy.get(
            "energy_history",
            []
        )

        return {
            "seed": result["seed"],

            "extinct": population["extinct"],

            "final_population": population[
                "final_population"
            ],

            "peak_population": population[
                "peak_population"
            ],

            "total_births": population[
                "total_births"
            ],

            "persistence_fraction": population[
                "persistence_fraction"
            ],

            "maximum_generation": evolution[
                "maximum_generation"
            ],

            "final_mean_energy": energy[
                "final_mean_energy"
            ],

            "energy_instability": (
                SimulationOptimizer.calculate_energy_instability(
                    energy_history
                )
            )
        }

    # ======================================================
    # ENVIRONMENT SCORING
    # ======================================================

    def score_environment(self, replicate_rows):

        if not replicate_rows:
            raise ValueError(
                "Cannot score an environment with no replicates."
            )

        replicate_count = len(replicate_rows)

        reproduction_rate = sum(
            row["total_births"] > 0
            for row in replicate_rows
        ) / replicate_count

        growth_rate = sum(
            row["final_population"] > 1
            for row in replicate_rows
        ) / replicate_count

        mean_persistence = statistics.mean(
            row["persistence_fraction"]
            for row in replicate_rows
        )

        mean_births = statistics.mean(
            row["total_births"]
            for row in replicate_rows
        )

        mean_final_population = statistics.mean(
            row["final_population"]
            for row in replicate_rows
        )

        mean_peak_population = statistics.mean(
            row["peak_population"]
            for row in replicate_rows
        )

        mean_generation = statistics.mean(
            row["maximum_generation"]
            for row in replicate_rows
        )

        mean_energy_instability = statistics.mean(
            row["energy_instability"]
            for row in replicate_rows
        )

        component_losses = {}

        if self.objectives.get(
            "successful_reproduction",
            True
        ):

            component_losses["reproduction"] = (
                1.0 - reproduction_rate
            )

        if self.objectives.get(
            "population_persistence",
            True
        ):

            component_losses["persistence"] = (
                1.0 - mean_persistence
            )

        if self.objectives.get(
            "population_growth",
            True
        ):

            component_losses["growth"] = (
                1.0 - growth_rate
            )

        if self.objectives.get(
            "energy_stability",
            True
        ):

            component_losses["energy_stability"] = (
                mean_energy_instability
            )

        environment_loss = statistics.mean(
            component_losses.values()
        )

        # An environment is successful only when all enabled
        # biological success conditions are satisfied.

        success_conditions = []

        if self.objectives.get(
            "successful_reproduction",
            True
        ):

            success_conditions.append(
                reproduction_rate >= self.MIN_REPRODUCTION_RATE
            )

        if self.objectives.get(
            "population_persistence",
            True
        ):

            success_conditions.append(
                mean_persistence >= self.MIN_PERSISTENCE
            )

        if self.objectives.get(
            "population_growth",
            True
        ):

            success_conditions.append(
                growth_rate >= self.MIN_GROWTH_RATE
            )

        environment_success = all(
            success_conditions
        )

        extinction_rate = sum(
            row["extinct"]
            for row in replicate_rows
        ) / replicate_count

        return {
            "replicate_count": replicate_count,

            "environment_success": environment_success,

            "reproduction_success_rate": reproduction_rate,

            "growth_success_rate": growth_rate,

            "mean_persistence": mean_persistence,

            "mean_births": mean_births,

            "mean_final_population": mean_final_population,

            "mean_peak_population": mean_peak_population,

            "mean_maximum_generation": mean_generation,

            "extinction_rate": extinction_rate,

            "mean_energy_instability": (
                mean_energy_instability
            ),

            "component_losses": component_losses,

            "environment_loss": environment_loss
        }

    # ======================================================
    # ENVIRONMENT MODE
    # ======================================================

    def get_required_successful_environments(self):

        if self.environment_mode == "all_environments":
            return len(self.environments)

        if self.environment_mode == "at_least_one":
            return 1

        return self.minimum_successful_environments

    # ======================================================
    # COMPLETE TRIAL
    # ======================================================

    def evaluate_trial(
        self,
        parameters,
        base_seed
    ):

        with tempfile.TemporaryDirectory(
            prefix="bacterial_trial_"
        ) as temporary_directory:

            metabolism_path, replication_path = (
                self.create_trial_configs(
                    parameters,
                    temporary_directory
                )
            )

            runner = SimulationRunner(
                max_turns=self.max_turns,
                metabolism_config_path=str(
                    metabolism_path
                ),
                replication_config_path=str(
                    replication_path
                )
            )

            raw_results = runner.run_paired_replicates(
                replicate_count=self.replicates_per_environment,
                base_seed=base_seed,
                environments=self.environments,
                max_turns=self.max_turns
            )

        # --------------------------------------------------
        # Collect results by environment
        # --------------------------------------------------

        environment_rows = {
            environment: []
            for environment in self.environments
        }

        for replicate in raw_results:

            for environment, result in (
                replicate["environments"].items()
            ):

                row = self.extract_replicate_data(
                    result
                )

                row["replicate"] = replicate["replicate"]

                environment_rows[environment].append(
                    row
                )

        # --------------------------------------------------
        # Score each environment
        # --------------------------------------------------

        environment_scores = {}

        for environment, rows in environment_rows.items():

            environment_scores[environment] = (
                self.score_environment(rows)
            )

        successful_environment_count = sum(
            score["environment_success"]
            for score in environment_scores.values()
        )

        required_successes = (
            self.get_required_successful_environments()
        )

        # --------------------------------------------------
        # Aggregate loss
        # --------------------------------------------------

        mean_environment_loss = statistics.mean(
            score["environment_loss"]
            for score in environment_scores.values()
        )

        environmental_shortfall = max(
            0,
            required_successes - successful_environment_count
        )

        environmental_penalty = (
            self.ENVIRONMENT_FAILURE_PENALTY
            * environmental_shortfall
            / required_successes
        )

        total_loss = (
            mean_environment_loss
            + environmental_penalty
        )

        return {
            "loss": total_loss,

            "mean_environment_loss": mean_environment_loss,

            "environmental_penalty": environmental_penalty,

            "successful_environment_count": (
                successful_environment_count
            ),

            "required_successful_environments": (
                required_successes
            ),

            "environment_mode": self.environment_mode,

            "environment_scores": environment_scores
        }

    # ======================================================
    # SAVE RESULTS
    # ======================================================

    def save_results(
        self,
        study,
        base_seed
    ):

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S")

        output_path = (
            self.output_dir
            / f"optimization_{timestamp}"
        )

        output_path.mkdir(
            parents=True,
            exist_ok=False
        )

        # --------------------------------------------------
        # Trial summary
        # --------------------------------------------------

        trial_summary_path = (
            output_path / "trials.json"
        )

        with trial_summary_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.trial_results,
                file,
                indent=4
            )

        # --------------------------------------------------
        # Flat trial CSV
        # --------------------------------------------------

        if self.trial_results:

            csv_path = output_path / "trials.csv"

            fields = [
                "trial",
                "loss",
                "atp_yield_multiplier",
                "replication_cost_multiplier",
                "division_threshold",
                "daughter_initial_energy",
                "successful_environment_count",
                "required_successful_environments",
                "environmental_penalty"
            ]

            with csv_path.open(
                "w",
                newline="",
                encoding="utf-8"
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=fields
                )

                writer.writeheader()

                for result in self.trial_results:

                    row = {
                        "trial": result["trial"],
                        "loss": result["loss"],
                        **result["parameters"],
                        "successful_environment_count": (
                            result[
                                "successful_environment_count"
                            ]
                        ),
                        "required_successful_environments": (
                            result[
                                "required_successful_environments"
                            ]
                        ),
                        "environmental_penalty": (
                            result["environmental_penalty"]
                        )
                    }

                    writer.writerow(row)

        # --------------------------------------------------
        # Environment-level metrics
        # --------------------------------------------------

        environment_csv_path = (
            output_path / "environment_metrics.csv"
        )

        environment_fields = [
            "trial",
            "environment",
            "environment_success",
            "reproduction_success_rate",
            "growth_success_rate",
            "mean_persistence",
            "mean_births",
            "mean_final_population",
            "mean_peak_population",
            "mean_maximum_generation",
            "extinction_rate",
            "mean_energy_instability",
            "environment_loss"
        ]

        with environment_csv_path.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=environment_fields
            )

            writer.writeheader()

            for result in self.trial_results:

                for environment, score in (
                    result["environment_scores"].items()
                ):

                    row = {
                        "trial": result["trial"],
                        "environment": environment,
                        **{
                            field: score[field]
                            for field in environment_fields
                            if field in score
                        }
                    }

                    writer.writerow(row)

        # --------------------------------------------------
        # Best trial
        # --------------------------------------------------

        best_result = {
            "base_seed": base_seed,
            "environment_mode": self.environment_mode,
            "best_trial": study.best_trial.number,
            "best_loss": study.best_value,
            "best_parameters": study.best_params,
            "best_environment_scores": (
                study.best_trial.user_attrs.get(
                    "environment_scores",
                    {}
                )
            )
        }

        best_path = output_path / "best_trial.json"

        with best_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                best_result,
                file,
                indent=4
            )

        # --------------------------------------------------
        # Optuna trial dataframe
        # --------------------------------------------------

        study.trials_dataframe().to_csv(
            output_path / "optuna_trials.csv",
            index=False
        )

        return output_path

    # ======================================================
    # OPTUNA OPTIMIZATION
    # ======================================================

    def run_optimization(
        self,
        n_trials=50,
        base_seed=12345,
        sampler_seed=12345
    ):

        try:
            import optuna

        except ImportError as error:

            raise ImportError(
                "Optuna is required. Install it using:\n"
                "pip install optuna"
            ) from error

        if n_trials < 1:
            raise ValueError(
                "n_trials must be at least 1."
            )

        self.trial_results = []

        sampler = optuna.samplers.TPESampler(
            seed=sampler_seed
        )

        study = optuna.create_study(
            direction="minimize",
            sampler=sampler
        )

        def objective(trial):

            parameters = self.suggest_parameters(
                trial
            )

            result = self.evaluate_trial(
                parameters=parameters,
                base_seed=base_seed
            )

            trial.set_user_attr(
                "environment_scores",
                result["environment_scores"]
            )

            trial.set_user_attr(
                "successful_environment_count",
                result["successful_environment_count"]
            )

            trial_result = {
                "trial": trial.number,
                "loss": result["loss"],
                "parameters": parameters,
                "successful_environment_count": (
                    result["successful_environment_count"]
                ),
                "required_successful_environments": (
                    result[
                        "required_successful_environments"
                    ]
                ),
                "environmental_penalty": (
                    result["environmental_penalty"]
                ),
                "environment_scores": (
                    result["environment_scores"]
                )
            }

            self.trial_results.append(
                trial_result
            )

            print("\n" + "=" * 65)
            print(f"TRIAL {trial.number}")
            print("=" * 65)

            print("Parameters:")

            for name, value in parameters.items():
                print(f"  {name:<35} {value:.5f}")

            print(f"\nLoss: {result['loss']:.5f}")

            print(
                "Successful environments: "
                f"{result['successful_environment_count']}/"
                f"{len(self.environments)}"
            )

            for environment, score in (
                result["environment_scores"].items()
            ):

                print(
                    f"\n{environment.upper()}: "
                    f"{'SUCCESS' if score['environment_success'] else 'FAIL'}"
                )

                print(
                    "  Reproduction rate: "
                    f"{score['reproduction_success_rate']:.2%}"
                )

                print(
                    "  Growth rate: "
                    f"{score['growth_success_rate']:.2%}"
                )

                print(
                    "  Persistence: "
                    f"{score['mean_persistence']:.2%}"
                )

                print(
                    "  Mean final population: "
                    f"{score['mean_final_population']:.2f}"
                )

                print(
                    "  Mean births: "
                    f"{score['mean_births']:.2f}"
                )

                print(
                    "  Energy instability: "
                    f"{score['mean_energy_instability']:.4f}"
                )

                print(
                    "  Environment loss: "
                    f"{score['environment_loss']:.4f}"
                )

            return result["loss"]

        study.optimize(
            objective,
            n_trials=n_trials,
            n_jobs=1
        )

        output_path = self.save_results(
            study=study,
            base_seed=base_seed
        )

        print("\n" + "=" * 65)
        print("OPTIMIZATION COMPLETE")
        print("=" * 65)

        print(f"Best trial: {study.best_trial.number}")
        print(f"Best loss: {study.best_value:.6f}")

        print("\nBest parameters:")

        for name, value in study.best_params.items():
            print(f"  {name:<35} {value:.6f}")

        print(f"\nResults saved to:\n{output_path}")

        return study, output_path


# ==========================================================
# COMMAND LINE ENTRY POINT
# ==========================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Optimize bacterial biological parameters "
            "using repeated simulations."
        )
    )

    parser.add_argument(
        "--trials",
        type=int,
        default=50,
        help="Number of Optuna trials."
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=12345,
        help="Base simulation seed."
    )

    parser.add_argument(
        "--sampler-seed",
        type=int,
        default=12345,
        help="Optuna sampler seed."
    )

    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to optimization.json."
    )

    args = parser.parse_args()

    optimizer = SimulationOptimizer(
        config_path=args.config
    )

    optimizer.run_optimization(
        n_trials=args.trials,
        base_seed=args.seed,
        sampler_seed=args.sampler_seed
    )


if __name__ == "__main__":
    main()
