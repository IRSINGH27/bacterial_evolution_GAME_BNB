
import csv
import json
import optuna

from datetime import datetime
from pathlib import Path

from config.game_config import create_game_config
from simulation.simulation_experiment import SimulationExperiment


class SimulationOptimizer:
    """
    Bayesian parameter optimization using Optuna TPE.

    Saves every trial, including parameters, scores,
    simulation metrics and random seeds.
    """

    def __init__(
        self,
        experiment,
        n_trials=50,
        seed=None,
        output_dir=None,
    ):

        if not isinstance(experiment, SimulationExperiment):
            raise ValueError(
                "experiment must be a SimulationExperiment."
            )

        if (
            not isinstance(n_trials, int)
            or isinstance(n_trials, bool)
            or n_trials <= 0
        ):
            raise ValueError(
                "n_trials must be a positive integer."
            )

        self.experiment = experiment
        self.n_trials = n_trials
        self.seed = None

        # ------------------------------------------
        # OPTUNA SAMPLER
        # ------------------------------------------

        sampler = optuna.samplers.TPESampler()

        self.study = optuna.create_study(
            direction="maximize",
            sampler=sampler,
        )

        # ------------------------------------------
        # OUTPUT DIRECTORY
        # ------------------------------------------

        if output_dir is None:

            project_root = Path(__file__).resolve().parent.parent

            output_dir = project_root / "optimization_results"

        self.base_output_dir = Path(output_dir)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        self.run_dir = (
            self.base_output_dir / f"run_{timestamp}"
        )

        self.run_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    # --------------------------------------------------
    # PARAMETER SEARCH SPACE
    # --------------------------------------------------

    @staticmethod
    def suggest_parameters(trial):

        parameters = {
            "atp_multiplier": trial.suggest_float(
                "atp_multiplier",
                0.25,
                5.0,
            ),

            "energy_source_scale": trial.suggest_float(
                "energy_source_scale",
                0.25,
                3.0,
            ),

            "carbon_source_scale": trial.suggest_float(
                "carbon_source_scale",
                0.25,
                3.0,
            ),

            "electron_donor_scale": trial.suggest_float(
                "electron_donor_scale",
                0.25,
                3.0,
            ),

            "respiration_scale": trial.suggest_float(
                "respiration_scale",
                0.25,
                3.0,
            ),

            "mutation_lambda": trial.suggest_float(
                "mutation_lambda",
                0.25,
                3.0,
            ),
        }

        return parameters

    # --------------------------------------------------
    # OBJECTIVE FUNCTION
    # --------------------------------------------------

    def objective(self, trial):

        parameters = self.suggest_parameters(trial)

        evaluation = self.experiment.evaluate(
            parameters
        )

        score = evaluation["score"]

        # ------------------------------------------
        # STORE METRICS IN OPTUNA TRIAL
        # ------------------------------------------

        trial.set_user_attr(
            "aggregate",
            evaluation["aggregate"],
        )

        trial.set_user_attr(
            "game_summary",
            evaluation["game_summary"],
        )

        # ------------------------------------------
        # STORE SIMULATION SEEDS
        # ------------------------------------------

        simulation_results = evaluation.get(
            "results",
            {},
        )

        trial.set_user_attr(
            "simulation_seed",
            simulation_results.get("seed"),
        )

        trial.set_user_attr(
            "game_seeds",
            simulation_results.get("game_seeds", []),
        )

        return score

    # --------------------------------------------------
    # CONVERT TRIAL TO RECORD
    # --------------------------------------------------

    @staticmethod
    def trial_to_record(trial):

        record = {
            "trial_number": trial.number,
            "state": trial.state.name,
            "score": trial.value,
            "parameters": trial.params,
            "aggregate": trial.user_attrs.get(
                "aggregate",
                {},
            ),
            "game_summary": trial.user_attrs.get(
                "game_summary",
                {},
            ),
            "simulation_seed": trial.user_attrs.get(
                "simulation_seed"
            ),
            "game_seeds": trial.user_attrs.get(
                "game_seeds",
                [],
            ),
        }

        return record

    # --------------------------------------------------
    # COLLECT ALL TRIALS
    # --------------------------------------------------

    def collect_trials(self):

        return [
            self.trial_to_record(trial)
            for trial in self.study.trials
        ]

    # --------------------------------------------------
    # SAVE CSV
    # --------------------------------------------------

    def save_csv(self, records):

        output_path = self.run_dir / "trials.csv"

        parameter_names = [
            "atp_multiplier",
            "energy_source_scale",
            "carbon_source_scale",
            "electron_donor_scale",
            "respiration_scale",
            "mutation_lambda",
        ]

        aggregate_names = sorted({
            key
            for record in records
            for key in record["aggregate"]
        })

        fieldnames = [
            "trial_number",
            "state",
            "score",
            "simulation_seed",
            "game_seeds",
        ] + parameter_names + aggregate_names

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

            for record in records:

                row = {
                    "trial_number": record["trial_number"],
                    "state": record["state"],
                    "score": record["score"],
                    "simulation_seed": record["simulation_seed"],
                    "game_seeds": json.dumps(
                        record["game_seeds"]
                    ),
                }

                row.update(record["parameters"])
                row.update(record["aggregate"])

                writer.writerow(row)

        print(f"CSV saved: {output_path}")

    # --------------------------------------------------
    # SAVE JSON
    # --------------------------------------------------

    def save_json(self, records):

        output_path = self.run_dir / "trials.json"

        with output_path.open(
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                records,
                file,
                indent=4,
                default=str,
            )

        print(f"JSON saved: {output_path}")

    # --------------------------------------------------
    # SAVE BEST RESULT
    # --------------------------------------------------

    def save_best_result(self):

        best_trial = self.study.best_trial

        best_result = self.trial_to_record(
            best_trial
        )

        output_path = self.run_dir / "best_result.json"

        with output_path.open(
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                best_result,
                file,
                indent=4,
                default=str,
            )

        print(f"Best result saved: {output_path}")

    # --------------------------------------------------
    # SAVE READABLE LOG
    # --------------------------------------------------

    def save_log(self):

        results = self.get_results()

        lines = []

        lines.append("========== OPTIMIZATION RESULTS ==========")
        lines.append("")

        lines.append(
            f"Completed trials: {results['total_trials']}"
        )

        lines.append(
            f"Best balance score: {results['best_score']:.6f}"
        )

        lines.append("")
        lines.append("Best parameters:")

        for name, value in results["best_parameters"].items():

            lines.append(
                f"  {name}: {value:.6f}"
            )

        lines.append("")
        lines.append("Best aggregate metrics:")

        for name, value in results["best_aggregate"].items():

            lines.append(
                f"  {name}: {value}"
            )

        output_path = self.run_dir / "optimization_log.txt"

        output_path.write_text(
            "\n".join(lines),
            encoding="utf-8",
        )

        print(f"Log saved: {output_path}")

    # --------------------------------------------------
    # EXPORT ALL RESULTS
    # --------------------------------------------------

    def export_results(self):

        records = self.collect_trials()

        self.save_csv(records)
        self.save_json(records)
        self.save_best_result()
        self.save_log()

        print("\n========== EXPORT COMPLETE ==========")
        print(f"Output directory: {self.run_dir}")

    # --------------------------------------------------
    # RUN OPTIMIZATION
    # --------------------------------------------------

    def optimize(self):

        print("\n========== BAYESIAN OPTIMIZATION ==========")

        print(f"Trials: {self.n_trials}")
        print(f"Output: {self.run_dir}")

        self.study.optimize(
            self.objective,
            n_trials=self.n_trials,
        )

        self.export_results()

        return self.get_results()

    # --------------------------------------------------
    # RESULTS
    # --------------------------------------------------

    def get_results(self):

        best_trial = self.study.best_trial

        return {
            "best_score": best_trial.value,

            "best_parameters": best_trial.params,

            "best_aggregate": best_trial.user_attrs.get(
                "aggregate"
            ),

            "best_game_summary": best_trial.user_attrs.get(
                "game_summary"
            ),

            "total_trials": len(self.study.trials),

            "study": self.study,
        }

    # --------------------------------------------------
    # PRINT RESULTS
    # --------------------------------------------------

    def print_results(self):

        results = self.get_results()

        print("\n========== OPTIMIZATION RESULTS ==========")

        print(
            f"Completed trials: {results['total_trials']}"
        )

        print(
            f"Best balance score: {results['best_score']:.4f}"
        )

        print("\nBest parameters:")

        for name, value in results["best_parameters"].items():

            print(f"  {name}: {value:.4f}")

        print("\nBest aggregate metrics:")

        for name, value in results["best_aggregate"].items():

            if isinstance(value, float):
                print(f"  {name}: {value:.4f}")
            else:
                print(f"  {name}: {value}")


# ------------------------------------------------------
# MAIN
# ------------------------------------------------------

if __name__ == "__main__":

    game_config = create_game_config(
        mode="Normal",
        player_count=2,
    )

    experiment = SimulationExperiment(
        game_config=game_config,
        games_per_batch=10,
        bot_strategies=["random", "survival"],
        seed=None,
    )

    optimizer = SimulationOptimizer(
        experiment=experiment,
        n_trials=50,
        seed=None,
    )

    optimizer.optimize()

    optimizer.print_results()
