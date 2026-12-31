
from collections import Counter
from copy import deepcopy
from itertools import product
import csv
import json
import math
import random

from datetime import datetime
from pathlib import Path

from config.game_config import validate_game_config

from organisms.environmental_fitness import (
    copy_environmental_fitness,
    validate_fitness_signs,
)

from simulation.simulation_game import SimulationGame


MAX_SEED = 2**32 - 1

ENERGY_SOURCES = ("phototrophy", "chemotrophy")
CARBON_SOURCES = ("autotrophy", "heterotrophy")
ELECTRON_DONORS = ("lithotrophy", "organotrophy")

RESPIRATION_STRATEGIES = ("aerobic", "anaerobic")

MOVEMENT_STRATEGIES = (
    "flagella",
    "non_motile",
    "shape_advantage",
)

NUTRITIONAL_STRATEGIES = tuple(
    f"{energy}+{carbon}+{donor}"
    for energy, carbon, donor in product(
        ENERGY_SOURCES,
        CARBON_SOURCES,
        ELECTRON_DONORS,
    )
)

COMPLETE_PHENOTYPES = tuple(
    f"{nutritional}+{respiration}+{movement}"
    for nutritional in NUTRITIONAL_STRATEGIES
    for respiration in RESPIRATION_STRATEGIES
    for movement in MOVEMENT_STRATEGIES
)


class SimulationRunner:
    """
    Runs independent SimulationGame instances and aggregates
    biological, evolutionary, nutritional and cooperation measurements.

    Saves:
    - Batch summary JSON
    - Individual player metrics CSV
    - Complete game results JSON
    """

    def __init__(
        self,
        game_config,
        games_per_batch=10,
        bot_strategies=None,
        seed=None,
        fitness_table=None,
        output_dir=None,
    ):

        if not isinstance(game_config, dict):
            raise ValueError(
                "Game configuration must be a dictionary."
            )

        self.game_config = deepcopy(game_config)
        validate_game_config(self.game_config)

        if (
            not isinstance(games_per_batch, int)
            or isinstance(games_per_batch, bool)
            or games_per_batch <= 0
        ):
            raise ValueError(
                "games_per_batch must be a positive integer."
            )

        self.games_per_batch = games_per_batch
        self.player_count = self.game_config["game"]["player_count"]

        if bot_strategies is None:
            bot_strategies = ["random"] * self.player_count

        elif isinstance(bot_strategies, str):
            bot_strategies = [bot_strategies] * self.player_count

        if len(bot_strategies) != self.player_count:
            raise ValueError(
                "Bot strategy count must match configured player count."
            )

        if not all(
            isinstance(strategy, str) and strategy.strip()
            for strategy in bot_strategies
        ):
            raise ValueError(
                "Every bot strategy must be a non-empty string."
            )

        self.bot_strategies = [
            strategy.lower().strip()
            for strategy in bot_strategies
        ]

        self.fitness_table = copy_environmental_fitness(
            fitness_table
        )

        validate_fitness_signs(self.fitness_table)

        if seed is None:
            seed = self.game_config["game"].get("seed")

        if seed is None:
            seed = random.SystemRandom().randint(
                0,
                MAX_SEED - games_per_batch + 1,
            )

        if (
            not isinstance(seed, int)
            or isinstance(seed, bool)
            or not 0 <= seed <= MAX_SEED
        ):
            raise ValueError(
                f"Seed must be an integer between 0 and {MAX_SEED}."
            )

        if seed + games_per_batch - 1 > MAX_SEED:
            raise ValueError(
                "The batch would exceed the maximum supported seed."
            )

        self.seed = seed

        self.game_seeds = [
            self.seed + index
            for index in range(self.games_per_batch)
        ]

        self.game_results = []
        self.results = None

        # OUTPUT DIRECTORY

        if output_dir is None:
            project_root = Path(__file__).resolve().parent.parent
            output_dir = project_root / "simulation_results"

        self.base_output_dir = Path(output_dir)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        self.batch_dir = (
            self.base_output_dir
            / f"batch_{timestamp}_seed_{self.seed}"
        )

    # --------------------------------------------------
    # RUN INDIVIDUAL GAMES
    # --------------------------------------------------

    def _run_games(self):

        self.game_results = []

        for game_index, game_seed in enumerate(self.game_seeds):

            print(
                f"Running game {game_index + 1}/"
                f"{self.games_per_batch} "
                f"(seed={game_seed})"
            )

            game = SimulationGame(
                game_config=self.game_config,
                bot_strategies=self.bot_strategies,
                seed=game_seed,
                fitness_table=self.fitness_table,
            )

            game_result = game.run()

            self.game_results.append({
                "game_index": game_index,
                "seed": game_seed,
                "result": game_result,
            })

    # --------------------------------------------------
    # COLLECT PLAYER METRICS
    # --------------------------------------------------

    def _collect_player_metrics(self):

        records = []

        for game_record in self.game_results:

            for player_id, player_data in (
                game_record["result"]["players"].items()
            ):

                records.append({
                    "game_index": game_record["game_index"],
                    "seed": game_record["seed"],
                    "player_id": player_id,
                    "strategy": player_data["strategy"],
                    "metrics": player_data["metrics"],
                })

        return records

    # --------------------------------------------------
    # DIVERSITY
    # --------------------------------------------------

    @staticmethod
    def _calculate_diversity(counts, total):

        if total == 0:
            return {
                "richness": 0,
                "shannon_entropy": 0.0,
                "normalized_shannon_entropy": 0.0,
            }

        probabilities = [
            count / total
            for count in counts.values()
            if count > 0
        ]

        entropy = -sum(
            probability * math.log(probability)
            for probability in probabilities
        )

        richness = len(probabilities)

        normalized_entropy = (
            entropy / math.log(richness)
            if richness > 1
            else 0.0
        )

        return {
            "richness": richness,
            "shannon_entropy": entropy,
            "normalized_shannon_entropy": normalized_entropy,
        }

    # --------------------------------------------------
    # NUTRITIONAL AND PHENOTYPE AGGREGATION
    # --------------------------------------------------

    @staticmethod
    def _aggregate_phenotypes(records):

        total_bacteria = len(records)

        if total_bacteria == 0:
            return {}

        survivors = [
            record
            for record in records
            if record["metrics"]["final_alive"]
        ]

        total_survivors = len(survivors)

        initial_nutritional = Counter()
        final_nutritional = Counter()
        survivor_nutritional = Counter()

        initial_categories = {
            category: Counter()
            for category in (
                "energy_source",
                "carbon_source",
                "electron_donor",
                "respiration_strategy",
                "movement_strategy",
            )
        }

        final_categories = {
            category: Counter()
            for category in initial_categories
        }

        survivor_categories = {
            category: Counter()
            for category in initial_categories
        }

        initial_complete_phenotypes = Counter()
        final_complete_phenotypes = Counter()
        survivor_complete_phenotypes = Counter()

        initial_strategy_survival = Counter()
        initial_strategy_deaths = Counter()

        nutritional_transitions = Counter()
        phenotype_transitions = Counter()
        trait_transitions = Counter()

        nutritional_strategy_changes = 0
        phenotype_changes = 0
        actual_trait_changes = 0

        for record in records:

            metrics = record["metrics"]

            initial = metrics.get("initial_traits")
            final = metrics.get("final_traits")

            if not initial or not final:
                continue

            initial_strategy = initial["nutritional_strategy"]
            final_strategy = final["nutritional_strategy"]

            initial_nutritional[initial_strategy] += 1
            final_nutritional[final_strategy] += 1

            initial_complete_phenotypes[
                initial["complete_phenotype"]
            ] += 1

            final_complete_phenotypes[
                final["complete_phenotype"]
            ] += 1

            for category in initial_categories:

                initial_categories[category][
                    initial[category]
                ] += 1

                final_categories[category][
                    final[category]
                ] += 1

            initial_strategy_survival[initial_strategy] += (
                1 if metrics["final_alive"] else 0
            )

            if not metrics["final_alive"]:
                initial_strategy_deaths[initial_strategy] += 1

            if metrics["final_alive"]:

                survivor_nutritional[final_strategy] += 1

                survivor_complete_phenotypes[
                    final["complete_phenotype"]
                ] += 1

                for category in survivor_categories:

                    survivor_categories[category][
                        final[category]
                    ] += 1

            nutritional_strategy_changes += metrics.get(
                "nutritional_strategy_changes",
                0,
            )

            phenotype_changes += metrics.get(
                "phenotype_changes",
                0,
            )

            actual_trait_changes += metrics.get(
                "actual_trait_changes",
                0,
            )

            nutritional_transitions.update(
                metrics.get(
                    "nutritional_strategy_transitions",
                    {},
                )
            )

            phenotype_transitions.update(
                metrics.get(
                    "phenotype_transitions",
                    {},
                )
            )

            trait_transitions.update(
                metrics.get(
                    "trait_transition_counts",
                    {},
                )
            )

        result = {
            "total_bacteria_with_phenotype_data": (
                sum(initial_nutritional.values())
            ),
            "total_survivors_with_phenotype_data": (
                sum(survivor_nutritional.values())
            ),

            "total_nutritional_strategy_changes": (
                nutritional_strategy_changes
            ),

            "mean_nutritional_strategy_changes": (
                nutritional_strategy_changes / total_bacteria
            ),

            "total_phenotype_changes": phenotype_changes,

            "mean_phenotype_changes": (
                phenotype_changes / total_bacteria
            ),

            "total_actual_trait_changes_from_mutations": (
                actual_trait_changes
            ),

            "nutritional_strategy_transitions": (
                dict(nutritional_transitions)
            ),

            "phenotype_transitions": dict(phenotype_transitions),

            "trait_transition_counts": dict(trait_transitions),
        }

        # STRATEGY FREQUENCIES

        for strategy in NUTRITIONAL_STRATEGIES:

            key = strategy.replace("+", "_")

            initial_count = initial_nutritional[strategy]
            final_count = final_nutritional[strategy]
            survivor_count = survivor_nutritional[strategy]

            initial_frequency = (
                initial_count / total_bacteria
            )

            final_frequency = (
                final_count / total_bacteria
            )

            survivor_frequency = (
                survivor_count / total_survivors
                if total_survivors
                else 0.0
            )

            survival_rate = (
                initial_strategy_survival[strategy] / initial_count
                if initial_count
                else 0.0
            )

            result[f"initial_strategy_count_{key}"] = initial_count
            result[f"initial_strategy_frequency_{key}"] = initial_frequency

            result[f"final_strategy_count_{key}"] = final_count
            result[f"final_strategy_frequency_{key}"] = final_frequency

            result[f"survivor_strategy_count_{key}"] = survivor_count
            result[f"survivor_strategy_frequency_{key}"] = survivor_frequency

            result[f"survival_rate_initial_strategy_{key}"] = survival_rate

            result[f"deaths_initial_strategy_{key}"] = (
                initial_strategy_deaths[strategy]
            )

        # INDIVIDUAL TRAIT FREQUENCIES

        for category, possible_values in (
            ("energy_source", ENERGY_SOURCES),
            ("carbon_source", CARBON_SOURCES),
            ("electron_donor", ELECTRON_DONORS),
            ("respiration_strategy", RESPIRATION_STRATEGIES),
            ("movement_strategy", MOVEMENT_STRATEGIES),
        ):

            for value in possible_values:

                initial_count = initial_categories[category][value]
                final_count = final_categories[category][value]
                survivor_count = survivor_categories[category][value]

                key = f"{category}_{value}"

                result[f"initial_frequency_{key}"] = (
                    initial_count / total_bacteria
                )

                result[f"final_frequency_{key}"] = (
                    final_count / total_bacteria
                )

                result[f"survivor_frequency_{key}"] = (
                    survivor_count / total_survivors
                    if total_survivors
                    else 0.0
                )

        # COMPLETE PHENOTYPE FREQUENCIES

        for phenotype in COMPLETE_PHENOTYPES:

            key = phenotype.replace("+", "_")

            result[f"initial_complete_phenotype_frequency_{key}"] = (
                initial_complete_phenotypes[phenotype] / total_bacteria
            )

            result[f"final_complete_phenotype_frequency_{key}"] = (
                final_complete_phenotypes[phenotype] / total_bacteria
            )

            result[f"survivor_complete_phenotype_frequency_{key}"] = (
                survivor_complete_phenotypes[phenotype]
                / total_survivors
                if total_survivors
                else 0.0
            )

        # NUTRITIONAL STRATEGY DIVERSITY

        initial_diversity = SimulationRunner._calculate_diversity(
            initial_nutritional,
            sum(initial_nutritional.values()),
        )

        final_diversity = SimulationRunner._calculate_diversity(
            final_nutritional,
            sum(final_nutritional.values()),
        )

        survivor_diversity = SimulationRunner._calculate_diversity(
            survivor_nutritional,
            sum(survivor_nutritional.values()),
        )

        for label, diversity in (
            ("initial", initial_diversity),
            ("final", final_diversity),
            ("survivor", survivor_diversity),
        ):

            result[f"{label}_nutritional_strategy_richness"] = (
                diversity["richness"]
            )

            result[f"{label}_nutritional_strategy_shannon_entropy"] = (
                diversity["shannon_entropy"]
            )

            result[
                f"{label}_nutritional_strategy_normalized_shannon_entropy"
            ] = diversity["normalized_shannon_entropy"]

        # COMPLETE PHENOTYPE DIVERSITY

        complete_initial_diversity = (
            SimulationRunner._calculate_diversity(
                initial_complete_phenotypes,
                sum(initial_complete_phenotypes.values()),
            )
        )

        complete_final_diversity = (
            SimulationRunner._calculate_diversity(
                final_complete_phenotypes,
                sum(final_complete_phenotypes.values()),
            )
        )

        complete_survivor_diversity = (
            SimulationRunner._calculate_diversity(
                survivor_complete_phenotypes,
                sum(survivor_complete_phenotypes.values()),
            )
        )

        for label, diversity in (
            ("initial", complete_initial_diversity),
            ("final", complete_final_diversity),
            ("survivor", complete_survivor_diversity),
        ):

            result[f"{label}_complete_phenotype_richness"] = (
                diversity["richness"]
            )

            result[f"{label}_complete_phenotype_shannon_entropy"] = (
                diversity["shannon_entropy"]
            )

            result[
                f"{label}_complete_phenotype_normalized_shannon_entropy"
            ] = diversity["normalized_shannon_entropy"]

        return result

    # --------------------------------------------------
    # AGGREGATE METRICS
    # --------------------------------------------------

    @staticmethod
    def _aggregate_metrics(records):

        total_bacteria = len(records)

        if total_bacteria == 0:
            return {}

        totals = Counter()
        death_reasons = Counter()

        for record in records:

            metrics = record["metrics"]

            if metrics["final_alive"]:
                totals["survivors"] += 1
                totals["survivor_atp"] += metrics["final_atp"]
            else:
                reason = metrics["death_reason"] or "Unknown"
                death_reasons[reason] += 1

            for key in (
                "atp_gained",
                "atp_consumed",
                "final_atp",
                "turns_survived",
                "movement_attempts",
                "successful_moves",
                "environment_transitions",
                "mutations",
                "mutation_categories_selected",
                "actual_trait_changes",
                "cooperation_interactions",
                "cooperation_decisions",
                "defection_decisions",
                "cooperation_atp_balance",
            ):
                totals[key] += metrics.get(key, 0)

        total_alive = totals["survivors"]

        total_decisions = (
            totals["cooperation_decisions"]
            + totals["defection_decisions"]
        )

        total_interactions = (
            totals["cooperation_interactions"] / 2
        )

        total_atp_balance = (
            totals["atp_gained"] - totals["atp_consumed"]
        )

        movement_attempts = totals["movement_attempts"]

        aggregate = {
            "total_bacteria": total_bacteria,
            "total_survivors": total_alive,
            "survival_rate": total_alive / total_bacteria,

            "mean_turns_survived": (
                totals["turns_survived"] / total_bacteria
            ),

            "mean_final_atp": (
                totals["final_atp"] / total_bacteria
            ),

            "mean_survivor_atp": (
                totals["survivor_atp"] / total_alive
                if total_alive else 0.0
            ),

            "mean_atp_gained": (
                totals["atp_gained"] / total_bacteria
            ),

            "mean_atp_consumed": (
                totals["atp_consumed"] / total_bacteria
            ),

            "mean_atp_balance": (
                total_atp_balance / total_bacteria
            ),

            "total_atp_gained": totals["atp_gained"],
            "total_atp_consumed": totals["atp_consumed"],

            "total_movement_attempts": movement_attempts,
            "total_successful_moves": totals["successful_moves"],

            "movement_success_rate": (
                totals["successful_moves"] / movement_attempts
                if movement_attempts else 0.0
            ),

            "total_environment_transitions": (
                totals["environment_transitions"]
            ),

            "mean_environment_transitions": (
                totals["environment_transitions"] / total_bacteria
            ),

            "total_mutations": totals["mutations"],

            "mean_mutations": (
                totals["mutations"] / total_bacteria
            ),

            "total_mutation_categories_selected": (
                totals["mutation_categories_selected"]
            ),

            "mean_mutation_categories_selected": (
                totals["mutation_categories_selected"]
                / total_bacteria
            ),

            "total_actual_trait_changes": (
                totals["actual_trait_changes"]
            ),

            "mean_actual_trait_changes": (
                totals["actual_trait_changes"] / total_bacteria
            ),

            "total_cooperation_interactions": total_interactions,

            "mean_cooperation_interactions_per_bacterium": (
                total_interactions / total_bacteria
            ),

            "total_cooperation_decisions": (
                totals["cooperation_decisions"]
            ),

            "total_defection_decisions": (
                totals["defection_decisions"]
            ),

            "total_decisions": total_decisions,

            "cooperation_rate": (
                totals["cooperation_decisions"] / total_decisions
                if total_decisions else 0.0
            ),

            "defection_rate": (
                totals["defection_decisions"] / total_decisions
                if total_decisions else 0.0
            ),

            "total_cooperation_atp_balance": (
                totals["cooperation_atp_balance"]
            ),

            "mean_cooperation_atp_balance_per_bacterium": (
                totals["cooperation_atp_balance"] / total_bacteria
            ),

            "mean_cooperation_atp_balance_per_interaction": (
                totals["cooperation_atp_balance"] / total_interactions
                if total_interactions else 0.0
            ),

            "death_reasons": dict(death_reasons),
        }

        aggregate.update(
            SimulationRunner._aggregate_phenotypes(records)
        )

        return aggregate

    # --------------------------------------------------
    # AGGREGATE BY STRATEGY
    # --------------------------------------------------

    def _aggregate_by_strategy(self, records):

        strategy_records = {}

        for record in records:

            strategy = record["strategy"]

            strategy_records.setdefault(
                strategy,
                [],
            ).append(record)

        return {
            strategy: self._aggregate_metrics(strategy_data)
            for strategy, strategy_data in strategy_records.items()
        }

    # --------------------------------------------------
    # AGGREGATE GAME-LEVEL RESULTS
    # --------------------------------------------------

    def _aggregate_game_results(self):

        total_winners = 0
        total_rounds = 0
        total_survivors = 0

        total_interactions = 0
        total_mutual_cooperation = 0
        total_mutual_defection = 0
        total_unilateral = 0

        for game_record in self.game_results:

            result = game_record["result"]

            if result["winner"] is not None:
                total_winners += 1

            total_rounds += result["rounds_completed"]
            total_survivors += result["survivor_count"]

            cooperation = result.get(
                "cooperation_summary",
                {},
            )

            total_interactions += cooperation.get(
                "total_interactions",
                0,
            )

            total_mutual_cooperation += cooperation.get(
                "mutual_cooperation",
                0,
            )

            total_mutual_defection += cooperation.get(
                "mutual_defection",
                0,
            )

            total_unilateral += cooperation.get(
                "unilateral_cooperation",
                0,
            )

        return {
            "total_games": self.games_per_batch,
            "games_with_winner": total_winners,

            "games_without_winner": (
                self.games_per_batch - total_winners
            ),

            "mean_rounds_completed": (
                total_rounds / self.games_per_batch
            ),

            "mean_survivors_per_game": (
                total_survivors / self.games_per_batch
            ),

            "total_cooperation_interactions": total_interactions,

            "mean_cooperation_interactions_per_game": (
                total_interactions / self.games_per_batch
            ),

            "mutual_cooperation": total_mutual_cooperation,
            "mutual_defection": total_mutual_defection,
            "unilateral_cooperation": total_unilateral,
        }

    # --------------------------------------------------
    # SAVE BATCH SUMMARY
    # --------------------------------------------------

    def _save_batch_summary(self):

        summary = {
            "created_at": datetime.now().astimezone().isoformat(),
            "seed": self.seed,
            "game_seeds": self.game_seeds,
            "games_per_batch": self.games_per_batch,
            "bot_strategies": self.bot_strategies,
            "game_config": self.game_config,
            "game_summary": self.results["game_summary"],
            "aggregate": self.results["aggregate"],
            "by_strategy": self.results["by_strategy"],
        }

        output_path = self.batch_dir / "batch_summary.json"

        with output_path.open(
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                summary,
                file,
                indent=4,
                default=str,
            )

        print(f"Batch summary saved: {output_path}")

    # --------------------------------------------------
    # SAVE PLAYER METRICS
    # --------------------------------------------------

    def _save_player_metrics(self, records):

        output_path = self.batch_dir / "player_metrics.csv"

        fieldnames = [
            "game_index",
            "seed",
            "player_id",
            "strategy",
        ]

        metric_names = sorted({
            key
            for record in records
            for key in record["metrics"]
        })

        fieldnames.extend(metric_names)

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
                    "game_index": record["game_index"],
                    "seed": record["seed"],
                    "player_id": record["player_id"],
                    "strategy": record["strategy"],
                }

                row.update(record["metrics"])

                writer.writerow(row)

        print(f"Player metrics saved: {output_path}")

    # --------------------------------------------------
    # SAVE COMPLETE GAME RESULTS
    # --------------------------------------------------

    def _save_game_results(self):

        output_path = self.batch_dir / "game_results.json"

        with output_path.open(
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                self.game_results,
                file,
                indent=4,
                default=str,
            )

        print(f"Game results saved: {output_path}")

    # --------------------------------------------------
    # SAVE ALL BATCH OUTPUTS
    # --------------------------------------------------

    def save_results(self, records):

        self.batch_dir.mkdir(
            parents=True,
            exist_ok=False,
        )

        self._save_batch_summary()
        self._save_player_metrics(records)
        self._save_game_results()

        print("\n========== BATCH SAVED ==========")
        print(f"Output directory: {self.batch_dir}")

    # --------------------------------------------------
    # RUN BATCH
    # --------------------------------------------------

    def run(self):

        if self.results is not None:
            return self.results

        self._run_games()

        records = self._collect_player_metrics()

        aggregate = self._aggregate_metrics(records)
        by_strategy = self._aggregate_by_strategy(records)
        game_summary = self._aggregate_game_results()

        self.results = {
            "seed": self.seed,
            "games_per_batch": self.games_per_batch,
            "game_seeds": list(self.game_seeds),
            "bot_strategies": self.bot_strategies,
            "game_summary": game_summary,
            "aggregate": aggregate,
            "by_strategy": by_strategy,
            "game_results": self.game_results,
        }

        self.save_results(records)

        return self.results
