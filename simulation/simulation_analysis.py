
import csv
import json
import statistics

from collections import defaultdict, Counter
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt

from config.game_config import create_game_config
from simulation.simulation_runner import SimulationRunner


# ==================================================
# CONFIGURATION
# ==================================================

GAMES_PER_BATCH = 10

BOT_STRATEGIES = [
    "random",
    "survival",
]

SEED = None

OUTPUT_ROOT = Path("simulation_results")


# ==================================================
# ANALYZER
# ==================================================

class SimulationAnalyzer:

    def __init__(self, results, output_dir):

        self.results = results
        self.output_dir = Path(output_dir)

        self.plot_dir = self.output_dir / "plots"
        self.csv_dir = self.output_dir / "csv"

        self.plot_dir.mkdir(parents=True, exist_ok=True)
        self.csv_dir.mkdir(parents=True, exist_ok=True)

        self.game_results = results["game_results"]

        self.bacterium_records = []
        self.turn_records = defaultdict(list)

        self._collect_data()

    # ----------------------------------------------
    # COLLECT DATA
    # ----------------------------------------------

    def _collect_data(self):

        for game_record in self.game_results:

            game_index = game_record["game_index"]
            seed = game_record["seed"]

            result = game_record["result"]

            for player_id, player_data in result["players"].items():

                metrics = player_data["metrics"]

                history = result["player_history"].get(player_id, [])

                death_turn = None

                for observation in history:

                    turn = observation["turn"]

                    self.turn_records[turn].append({
                        "game_index": game_index,
                        "player_id": player_id,
                        **observation,
                    })

                    if not observation["alive"] and death_turn is None:
                        death_turn = turn

                self.bacterium_records.append({
                    "game_index": game_index,
                    "seed": seed,
                    "player_id": player_id,
                    "strategy": player_data["strategy"],
                    "death_turn": death_turn,
                    **metrics,
                })

    # ----------------------------------------------
    # DESCRIPTIVE STATISTICS
    # ----------------------------------------------

    @staticmethod
    def _describe(values):

        values = [
            float(value)
            for value in values
            if value is not None
        ]

        if not values:
            return {
                "count": 0,
                "mean": None,
                "std": None,
                "min": None,
                "max": None,
            }

        return {
            "count": len(values),
            "mean": statistics.mean(values),
            "std": (
                statistics.stdev(values)
                if len(values) > 1
                else 0.0
            ),
            "min": min(values),
            "max": max(values),
        }

    def generate_statistics(self):

        fields = [
            "initial_atp",
            "final_atp",
            "turns_survived",
            "atp_gained",
            "atp_consumed",
            "movement_attempts",
            "successful_moves",
            "environment_transitions",
            "mutations",
            "mutation_categories_selected",
            "actual_trait_changes",
        ]

        descriptive = {}

        for field in fields:

            values = [
                record[field]
                for record in self.bacterium_records
            ]

            descriptive[field] = self._describe(values)

        death_reasons = Counter(
            record["death_reason"]
            for record in self.bacterium_records
            if record["death_reason"] is not None
        )

        survivors = sum(
            record["final_alive"]
            for record in self.bacterium_records
        )

        summary = {
            "games": len(self.game_results),
            "bacteria": len(self.bacterium_records),
            "survivors": survivors,
            "deaths": len(self.bacterium_records) - survivors,
            "survival_rate": (
                survivors / len(self.bacterium_records)
                if self.bacterium_records
                else 0.0
            ),
            "death_reasons": dict(death_reasons),
            "descriptive_statistics": descriptive,
        }

        return summary

    # ----------------------------------------------
    # EXPORT JSON
    # ----------------------------------------------

    def export_json(self):

        path = self.output_dir / "simulation_results.json"

        with path.open("w", encoding="utf-8") as file:

            json.dump(
                self.results,
                file,
                indent=4,
                default=str,
            )

        statistics_data = self.generate_statistics()

        path = self.output_dir / "summary_statistics.json"

        with path.open("w", encoding="utf-8") as file:

            json.dump(
                statistics_data,
                file,
                indent=4,
            )

    # ----------------------------------------------
    # EXPORT BACTERIUM CSV
    # ----------------------------------------------

    def export_bacterium_csv(self):

        path = self.csv_dir / "bacterium_statistics.csv"

        if not self.bacterium_records:
            return

        fields = [
            "game_index",
            "seed",
            "player_id",
            "strategy",
            "initial_atp",
            "final_atp",
            "turns_survived",
            "atp_gained",
            "atp_consumed",
            "movement_attempts",
            "successful_moves",
            "environment_transitions",
            "mutations",
            "mutation_categories_selected",
            "actual_trait_changes",
            "final_alive",
            "death_reason",
            "death_turn",
        ]

        with path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields,
                extrasaction="ignore",
            )

            writer.writeheader()
            writer.writerows(self.bacterium_records)

    # ----------------------------------------------
    # EXPORT PER-TURN CSV
    # ----------------------------------------------

    def export_turn_csv(self):

        path = self.csv_dir / "per_turn_statistics.csv"

        fields = [
            "turn",
            "observations",
            "mean_atp_start",
            "mean_atp_end",
            "mean_environmental_atp_change",
            "mean_movement_atp_cost",
            "mean_mutations",
            "mean_actual_trait_changes",
            "mean_environment_transitions",
            "movement_success_rate",
            "deaths",
        ]

        rows = []

        for turn in sorted(self.turn_records):

            observations = self.turn_records[turn]

            count = len(observations)

            rows.append({
                "turn": turn,
                "observations": count,

                "mean_atp_start": statistics.mean(
                    item["atp_start"]
                    for item in observations
                ),

                "mean_atp_end": statistics.mean(
                    item["atp_end"]
                    for item in observations
                ),

                "mean_environmental_atp_change": statistics.mean(
                    item["environmental_atp_change"]
                    for item in observations
                ),

                "mean_movement_atp_cost": statistics.mean(
                    item["movement_atp_cost"]
                    for item in observations
                ),

                "mean_mutations": statistics.mean(
                    item["mutations"]
                    for item in observations
                ),

                "mean_actual_trait_changes": statistics.mean(
                    item["actual_trait_changes"]
                    for item in observations
                ),

                "mean_environment_transitions": statistics.mean(
                    item["environment_transitions"]
                    for item in observations
                ),

                "movement_success_rate": (
                    sum(item["moved"] for item in observations)
                    / count
                ),

                "deaths": sum(
                    not item["alive"]
                    for item in observations
                ),
            })

        with path.open(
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

    # ----------------------------------------------
    # POPULATION SURVIVAL PLOT
    # ----------------------------------------------

    def plot_survival(self):

        plt.figure(figsize=(11, 6))

        all_curves = []

        for game_record in self.game_results:

            result = game_record["result"]
            history = result["population_history"]

            if not history:
                continue

            turns = [
                item["turn"]
                for item in history
            ]

            alive = [
                item["alive"]
                for item in history
            ]

            all_curves.append((turns, alive))

            plt.plot(
                turns,
                alive,
                alpha=0.4,
                label=f"Game {game_record['game_index']}",
            )

        if all_curves:

            max_turn = max(
                max(turns)
                for turns, _ in all_curves
            )

            mean_values = []

            for turn in range(max_turn + 1):

                values = []

                for turns, alive in all_curves:

                    value = alive[0]

                    for observed_turn, observed_alive in zip(
                        turns,
                        alive,
                    ):

                        if observed_turn <= turn:
                            value = observed_alive

                    values.append(value)

                mean_values.append(statistics.mean(values))

            plt.plot(
                range(max_turn + 1),
                mean_values,
                linewidth=3,
                label="Batch mean",
            )

        plt.xlabel("Turn")
        plt.ylabel("Living bacteria")
        plt.title("Population Survival Over Time")

        plt.grid(alpha=0.3)

        if all_curves:
            plt.legend(title="Simulation")

        plt.tight_layout()

        plt.savefig(
            self.plot_dir / "01_population_survival.png",
            dpi=300,
        )

        plt.close()

    # ----------------------------------------------
    # ATP TRAJECTORIES
    # ----------------------------------------------

    def plot_atp_trajectories(self):

        plt.figure(figsize=(12, 7))

        strategies = sorted({
            record["strategy"]
            for record in self.bacterium_records
        })

        for strategy in strategies:

            for game_record in self.game_results:

                result = game_record["result"]

                for player_id, history in result["player_history"].items():

                    player_data = result["players"].get(player_id)

                    if not player_data:
                        continue

                    if player_data["strategy"] != strategy:
                        continue

                    if not history:
                        continue

                    turns = [
                        item["turn"]
                        for item in history
                    ]

                    atp = [
                        item["atp_end"]
                        for item in history
                    ]

                    plt.plot(
                        turns,
                        atp,
                        alpha=0.35,
                        label=strategy,
                    )

        plt.xlabel("Turn")
        plt.ylabel("ATP")
        plt.title("Individual Bacterial ATP Trajectories")

        plt.grid(alpha=0.3)

        # One legend entry per strategy.
        handles, labels = plt.gca().get_legend_handles_labels()

        unique = {}

        for handle, label in zip(handles, labels):
            if label not in unique:
                unique[label] = handle

        if unique:
            plt.legend(
                unique.values(),
                unique.keys(),
                title="Bot strategy",
            )

        plt.tight_layout()

        plt.savefig(
            self.plot_dir / "02_atp_trajectories.png",
            dpi=300,
        )

        plt.close()

    # ----------------------------------------------
    # ATP GAINS AND COSTS
    # ----------------------------------------------

    def plot_energy_dynamics(self):

        turns = sorted(self.turn_records)

        if not turns:
            return

        gains = []
        costs = []

        for turn in turns:

            observations = self.turn_records[turn]

            gains.append(
                statistics.mean(
                    item["environmental_atp_change"]
                    for item in observations
                )
            )

            costs.append(
                statistics.mean(
                    item["movement_atp_cost"]
                    for item in observations
                )
            )

        plt.figure(figsize=(11, 6))

        plt.plot(
            turns,
            gains,
            label="Mean environmental ATP change",
        )

        plt.plot(
            turns,
            costs,
            label="Mean movement ATP cost",
        )

        plt.axhline(
            0,
            linewidth=0.8,
            label="Zero ATP change",
        )

        plt.xlabel("Turn")
        plt.ylabel("ATP per bacterium observation")
        plt.title("Environmental Energy Gains vs Movement Costs")

        plt.grid(alpha=0.3)
        plt.legend(title="Energy component")

        plt.tight_layout()

        plt.savefig(
            self.plot_dir / "03_energy_dynamics.png",
            dpi=300,
        )

        plt.close()

    # ----------------------------------------------
    # MUTATION ACTIVITY
    # ----------------------------------------------

    def plot_mutations(self):

        turns = sorted(self.turn_records)

        if not turns:
            return

        mutations = []
        changes = []

        for turn in turns:

            observations = self.turn_records[turn]

            mutations.append(
                sum(
                    item["mutations"]
                    for item in observations
                )
            )

            changes.append(
                sum(
                    item["actual_trait_changes"]
                    for item in observations
                )
            )

        plt.figure(figsize=(11, 6))

        plt.plot(
            turns,
            mutations,
            label="Mutation events",
        )

        plt.plot(
            turns,
            changes,
            label="Actual trait changes",
        )

        plt.xlabel("Turn")
        plt.ylabel("Total events across batch")
        plt.title("Mutation and Evolutionary Activity")

        plt.grid(alpha=0.3)
        plt.legend(title="Event type")

        plt.tight_layout()

        plt.savefig(
            self.plot_dir / "04_mutation_activity.png",
            dpi=300,
        )

        plt.close()

    # ----------------------------------------------
    # MOVEMENT AND EXPLORATION
    # ----------------------------------------------

    def plot_movement(self):

        turns = sorted(self.turn_records)

        if not turns:
            return

        transitions = []
        movement = []

        for turn in turns:

            observations = self.turn_records[turn]

            transitions.append(
                sum(
                    item["environment_transitions"]
                    for item in observations
                )
            )

            movement.append(
                sum(
                    item["moved"]
                    for item in observations
                )
            )

        plt.figure(figsize=(11, 6))

        plt.plot(
            turns,
            movement,
            label="Successful moves",
        )

        plt.plot(
            turns,
            transitions,
            label="Environmental transitions",
        )

        plt.xlabel("Turn")
        plt.ylabel("Total events across batch")
        plt.title("Movement and Environmental Exploration")

        plt.grid(alpha=0.3)
        plt.legend(title="Movement metric")

        plt.tight_layout()

        plt.savefig(
            self.plot_dir / "05_movement_exploration.png",
            dpi=300,
        )

        plt.close()

    # ----------------------------------------------
    # DEATH DISTRIBUTION
    # ----------------------------------------------

    def plot_deaths(self):

        death_turns = [
            record["death_turn"]
            for record in self.bacterium_records
            if record["death_turn"] is not None
        ]

        plt.figure(figsize=(10, 6))

        if death_turns:

            plt.hist(
                death_turns,
                bins="auto",
                label="Bacterial deaths",
                alpha=0.75,
            )

            plt.legend(title="Event")

        else:

            plt.text(
                0.5,
                0.5,
                "No bacterial deaths recorded",
                ha="center",
                va="center",
                transform=plt.gca().transAxes,
            )

        plt.xlabel("Turn of death")
        plt.ylabel("Number of bacteria")
        plt.title("Distribution of Bacterial Deaths")

        plt.grid(alpha=0.3)
        plt.tight_layout()

        plt.savefig(
            self.plot_dir / "06_death_distribution.png",
            dpi=300,
        )

        plt.close()

    # ----------------------------------------------
    # DEATH CAUSES
    # ----------------------------------------------

    def plot_death_causes(self):

        reasons = Counter(
            record["death_reason"]
            for record in self.bacterium_records
            if record["death_reason"] is not None
        )

        plt.figure(figsize=(9, 6))

        if reasons:

            plt.bar(
                list(reasons.keys()),
                list(reasons.values()),
                label="Number of deaths",
            )

            plt.legend(title="Event")

        else:

            plt.text(
                0.5,
                0.5,
                "No bacterial deaths recorded",
                ha="center",
                va="center",
                transform=plt.gca().transAxes,
            )

        plt.xlabel("Death reason")
        plt.ylabel("Number of bacteria")
        plt.title("Bacterial Death Causes")

        plt.xticks(rotation=20)
        plt.grid(axis="y", alpha=0.3)

        plt.tight_layout()

        plt.savefig(
            self.plot_dir / "07_death_causes.png",
            dpi=300,
        )

        plt.close()

    # ----------------------------------------------
    # GENERATE ALL PLOTS
    # ----------------------------------------------

    def generate_plots(self):

        self.plot_survival()
        self.plot_atp_trajectories()
        self.plot_energy_dynamics()
        self.plot_mutations()
        self.plot_movement()
        self.plot_deaths()
        self.plot_death_causes()

    # ----------------------------------------------
    # RUN ANALYSIS
    # ----------------------------------------------

    def run(self):

        print("\nExporting simulation data...")

        self.export_json()
        self.export_bacterium_csv()
        self.export_turn_csv()

        print("Generating plots...")

        self.generate_plots()

        summary = self.generate_statistics()

        print("\n========== SIMULATION ANALYSIS ==========")

        print(f"Games: {summary['games']}")
        print(f"Bacteria: {summary['bacteria']}")
        print(f"Survivors: {summary['survivors']}")
        print(f"Deaths: {summary['deaths']}")
        print(f"Survival rate: {summary['survival_rate']:.3f}")

        print("\nDeath reasons:")

        for reason, count in summary["death_reasons"].items():
            print(f"  {reason}: {count}")

        print("\nDescriptive statistics:")

        for metric, values in summary["descriptive_statistics"].items():

            print(
                f"{metric}: "
                f"mean={values['mean']}, "
                f"std={values['std']}, "
                f"min={values['min']}, "
                f"max={values['max']}"
            )

        print("\nOutput directory:")
        print(self.output_dir)


# ==================================================
# MAIN
# ==================================================

def main():

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output_dir = OUTPUT_ROOT / f"batch_{timestamp}"

    game_config = create_game_config(
        mode="Normal",
        player_count=2,
    )

    runner = SimulationRunner(
        game_config=game_config,
        games_per_batch=GAMES_PER_BATCH,
        bot_strategies=BOT_STRATEGIES,
        seed=SEED,
    )

    print("Running simulation batch...")

    results = runner.run()

    analyzer = SimulationAnalyzer(
        results=results,
        output_dir=output_dir,
    )

    analyzer.run()


if __name__ == "__main__":
    main()
