
from collections import Counter
from copy import deepcopy
import random

from config.game_config import validate_game_config
from organisms.environmental_fitness import (
    copy_environmental_fitness,
    validate_fitness_signs,
)
from simulation.simulation_game import SimulationGame


MAX_SEED = 2**32 - 1


class SimulationRunner:
    """
    Runs multiple independent SimulationGame instances
    and aggregates their results.

    Supports candidate-specific fitness tables.
    Parameter optimization is handled separately.
    """

    def __init__(
        self,
        game_config,
        games_per_batch=10,
        bot_strategies=None,
        seed=None,
        fitness_table=None,
    ):

        # ------------------------------------------
        # VALIDATE GAME CONFIGURATION
        # ------------------------------------------

        if not isinstance(game_config, dict):
            raise ValueError(
                "Game configuration must be a dictionary."
            )

        self.game_config = deepcopy(game_config)

        validate_game_config(self.game_config)

        # ------------------------------------------
        # VALIDATE BATCH SIZE
        # ------------------------------------------

        if (
            not isinstance(games_per_batch, int)
            or isinstance(games_per_batch, bool)
            or games_per_batch <= 0
        ):
            raise ValueError(
                "games_per_batch must be a positive integer."
            )

        self.games_per_batch = games_per_batch

        self.player_count = (
            self.game_config["game"]["player_count"]
        )

        # ------------------------------------------
        # BOT STRATEGIES
        # ------------------------------------------

        if bot_strategies is None:

            bot_strategies = ["random"] * self.player_count

        elif isinstance(bot_strategies, str):

            bot_strategies = [
                bot_strategies
            ] * self.player_count

        if len(bot_strategies) != self.player_count:
            raise ValueError(
                "The number of bot strategies must match "
                "the configured player count."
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

        # ------------------------------------------
        # CANDIDATE FITNESS TABLE
        # ------------------------------------------

        self.fitness_table = copy_environmental_fitness(
            fitness_table
        )

        validate_fitness_signs(
            self.fitness_table
        )

        # ------------------------------------------
        # RANDOM SEED
        # ------------------------------------------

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
                "The requested batch would exceed the maximum "
                "supported random seed."
            )

        self.seed = seed

        # ------------------------------------------
        # RUN STATE
        # ------------------------------------------

        self.game_results = []

        self.results = None

    # --------------------------------------------------
    # GENERATE GAME SEEDS
    # --------------------------------------------------

    def _generate_seeds(self):
        """Generate independent random seeds for each game."""
        import secrets

        return [
            secrets.randbelow(2**32)
            for _ in range(self.games_per_batch)
        ]

    # --------------------------------------------------
    # RUN INDIVIDUAL GAMES
    # --------------------------------------------------

    def _run_games(self):
        """Execute all games in the batch."""

        seeds = self._generate_seeds()

        self.game_results = []

        for game_index, game_seed in enumerate(seeds):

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
        """Flatten player metrics across all games."""

        records = []

        for game_record in self.game_results:

            game_index = game_record["game_index"]
            game_seed = game_record["seed"]

            players = game_record["result"]["players"]

            for player_id, player_data in players.items():

                records.append({
                    "game_index": game_index,
                    "seed": game_seed,
                    "player_id": player_id,
                    "strategy": player_data["strategy"],
                    "metrics": player_data["metrics"],
                })

        return records

    # --------------------------------------------------
    # AGGREGATE METRICS
    # --------------------------------------------------

    @staticmethod
    def _aggregate_metrics(records):
        """
        Calculate aggregate metrics for a collection
        of bacterium simulation records.
        """

        total_bacteria = len(records)

        if total_bacteria == 0:
            return {}

        total_alive = 0

        total_atp_gained = 0.0
        total_atp_consumed = 0.0
        total_final_atp = 0.0

        total_survivor_atp = 0.0
        survivor_count = 0

        total_turns_survived = 0

        total_movement_attempts = 0
        total_successful_moves = 0

        total_environment_transitions = 0

        total_mutations = 0
        total_mutation_categories_selected = 0
        total_actual_trait_changes = 0

        death_reasons = Counter()

        for record in records:

            metrics = record["metrics"]

            # --------------------------------------
            # SURVIVAL
            # --------------------------------------

            if metrics["final_alive"]:

                total_alive += 1

                total_survivor_atp += metrics["final_atp"]

                survivor_count += 1

            else:

                reason = metrics["death_reason"] or "Unknown"

                death_reasons[reason] += 1

            # --------------------------------------
            # ATP
            # --------------------------------------

            total_atp_gained += metrics["atp_gained"]

            total_atp_consumed += metrics["atp_consumed"]

            total_final_atp += metrics["final_atp"]

            # --------------------------------------
            # SURVIVAL DURATION
            # --------------------------------------

            total_turns_survived += (
                metrics["turns_survived"]
            )

            # --------------------------------------
            # MOVEMENT
            # --------------------------------------

            total_movement_attempts += (
                metrics["movement_attempts"]
            )

            total_successful_moves += (
                metrics["successful_moves"]
            )

            # --------------------------------------
            # EVOLUTIONARY ACTIVITY
            # --------------------------------------

            total_environment_transitions += (
                metrics["environment_transitions"]
            )

            total_mutations += metrics["mutations"]

            total_mutation_categories_selected += (
                metrics["mutation_categories_selected"]
            )

            total_actual_trait_changes += (
                metrics["actual_trait_changes"]
            )

        # ------------------------------------------
        # DERIVED METRICS
        # ------------------------------------------

        total_atp_balance = (
            total_atp_gained - total_atp_consumed
        )

        movement_success_rate = (
            total_successful_moves / total_movement_attempts
            if total_movement_attempts > 0
            else 0.0
        )

        return {
            "total_bacteria": total_bacteria,

            "total_survivors": total_alive,

            "survival_rate": (
                total_alive / total_bacteria
            ),

            "mean_final_atp": (
                total_final_atp / total_bacteria
            ),

            "mean_survivor_atp": (
                total_survivor_atp / survivor_count
                if survivor_count > 0
                else 0.0
            ),

            "mean_atp_gained": (
                total_atp_gained / total_bacteria
            ),

            "mean_atp_consumed": (
                total_atp_consumed / total_bacteria
            ),

            "mean_atp_balance": (
                total_atp_balance / total_bacteria
            ),

            "mean_turns_survived": (
                total_turns_survived / total_bacteria
            ),

            "total_movement_attempts": (
                total_movement_attempts
            ),

            "total_successful_moves": (
                total_successful_moves
            ),

            "movement_success_rate": movement_success_rate,

            "mean_environment_transitions": (
                total_environment_transitions / total_bacteria
            ),

            "mean_mutations": (
                total_mutations / total_bacteria
            ),

            "mean_mutation_categories_selected": (
                total_mutation_categories_selected / total_bacteria
            ),

            "mean_actual_trait_changes": (
                total_actual_trait_changes / total_bacteria
            ),

            "total_environment_transitions": (
                total_environment_transitions
            ),

            "total_mutations": total_mutations,

            "total_mutation_categories_selected": (
                total_mutation_categories_selected
            ),

            "total_actual_trait_changes": (
                total_actual_trait_changes
            ),

            "death_reasons": dict(death_reasons),
        }

    # --------------------------------------------------
    # AGGREGATE BY STRATEGY
    # --------------------------------------------------

    def _aggregate_by_strategy(self, records):
        """Calculate separate metrics for each bot strategy."""

        strategy_records = {}

        for record in records:

            strategy = record["strategy"]

            if strategy not in strategy_records:
                strategy_records[strategy] = []

            strategy_records[strategy].append(record)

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

        for game_record in self.game_results:

            result = game_record["result"]

            if result["winner"] is not None:
                total_winners += 1

            total_rounds += result["rounds_completed"]

            total_survivors += result["survivor_count"]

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
        }

    # --------------------------------------------------
    # RUN BATCH
    # --------------------------------------------------

    def run(self):
        """
        Run the complete batch and return aggregated results.

        Repeated calls return the original batch results
        rather than executing the games again.
        """

        if self.results is not None:
            return self.results

        # ------------------------------------------
        # EXECUTE GAMES
        # ------------------------------------------

        self._run_games()

        # ------------------------------------------
        # COLLECT METRICS
        # ------------------------------------------

        records = self._collect_player_metrics()

        # ------------------------------------------
        # AGGREGATE
        # ------------------------------------------

        aggregate = self._aggregate_metrics(records)

        by_strategy = self._aggregate_by_strategy(records)

        game_summary = self._aggregate_game_results()

        # ------------------------------------------
        # FINAL RESULTS
        # ------------------------------------------

        self.results = {
            "seed": self.seed,

            "games_per_batch": self.games_per_batch,

            "game_seeds": self._generate_seeds(),

            "bot_strategies": self.bot_strategies,

            "game_summary": game_summary,

            "aggregate": aggregate,

            "by_strategy": by_strategy,

            "game_results": self.game_results,
        }

        return self.results
