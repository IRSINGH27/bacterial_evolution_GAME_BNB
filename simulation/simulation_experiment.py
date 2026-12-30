
from copy import deepcopy

from organisms.environmental_fitness import (
    copy_environmental_fitness,
    validate_fitness_signs,
)

from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    RespirationStrategy,
)

from simulation.simulation_runner import SimulationRunner


class SimulationExperiment:
    """
    Evaluates candidate parameter configurations using
    batches of independent bacterial evolution simulations.
    """

    FITNESS_CATEGORIES = {
        "energy_source": EnergySource,
        "carbon_source": CarbonSource,
        "electron_donor": ElectronDonor,
        "respiration": RespirationStrategy,
    }

    def __init__(
        self,
        game_config,
        games_per_batch=10,
        bot_strategies=None,
        seed=None,
    ):

        self.game_config = deepcopy(game_config)
        self.games_per_batch = games_per_batch
        self.bot_strategies = bot_strategies
        self.seed = seed

        # Store an independent baseline fitness table.
        self.reference_fitness = copy_environmental_fitness()

    # --------------------------------------------------
    # BUILD CANDIDATE FITNESS TABLE
    # --------------------------------------------------

    def _build_fitness_table(self, parameters):

        candidate = copy_environmental_fitness(
            self.reference_fitness
        )

        for category, trait_class in self.FITNESS_CATEGORIES.items():

            scale = float(
                parameters[f"{category}_scale"]
            )

            if scale <= 0:
                raise ValueError(
                    f"{category} scale must be positive."
                )

            for environment in candidate:

                trait_values = candidate[environment][trait_class]

                for trait, baseline_value in trait_values.items():

                    if baseline_value == 0:
                        continue

                    trait_values[trait] = (
                        baseline_value * scale
                    )

        # Ensure candidate fitness signs remain valid.
        validate_fitness_signs(
            candidate,
            reference_fitness=self.reference_fitness,
        )

        return candidate

    # --------------------------------------------------
    # BUILD CANDIDATE GAME CONFIGURATION
    # --------------------------------------------------

    def _build_game_config(self, parameters):

        candidate_config = deepcopy(
            self.game_config
        )

        # ATP fitness multiplier
        atp_multiplier = float(
            parameters["atp_multiplier"]
        )

        if atp_multiplier < 0:
            raise ValueError(
                "ATP multiplier cannot be negative."
            )

        candidate_config["environmental_effect"][
            "atp_fitness_multiplier"
        ] = atp_multiplier

        # Mutation distribution
        mutation_lambda = float(
            parameters["mutation_lambda"]
        )

        if mutation_lambda <= 0:
            raise ValueError(
                "Mutation lambda must be positive."
            )

        candidate_config["mutation"][
            "distribution"
        ]["lambda"] = mutation_lambda

        return candidate_config

    # --------------------------------------------------
    # CALCULATE ECOSYSTEM BALANCE SCORE
    # --------------------------------------------------

    @staticmethod
    def calculate_balance_score(aggregate):

        if not aggregate:
            return 0.0

        # 1. Survival
        survival_score = aggregate["survival_rate"]

        # 2. ATP homeostasis
        mean_atp = aggregate["mean_final_atp"]
        atp_target = 300.0

        atp_score = max(
            0.0,
            1.0 - abs(mean_atp - atp_target) / atp_target,
        )

        # 3. Environmental exploration
        transitions = aggregate[
            "mean_environment_transitions"
        ]

        exploration_target = 25.0

        exploration_score = min(
            transitions / exploration_target,
            1.0,
        )

        # 4. Actual trait evolution
        selected_categories = aggregate[
            "total_mutation_categories_selected"
        ]

        actual_changes = aggregate[
            "total_actual_trait_changes"
        ]

        evolution_score = (
            actual_changes / selected_categories
            if selected_categories > 0
            else 0.0
        )

        # Weighted ecosystem balance score
        score = (
            0.35 * survival_score
            + 0.25 * atp_score
            + 0.20 * exploration_score
            + 0.20 * evolution_score
        )

        return float(score)

    # --------------------------------------------------
    # EVALUATE CANDIDATE
    # --------------------------------------------------

    def evaluate(self, parameters):

        # Build candidate configuration.
        candidate_config = self._build_game_config(
            parameters
        )

        # Build candidate environmental fitness.
        candidate_fitness = self._build_fitness_table(
            parameters
        )

        # Run an independent simulation batch.
        runner = SimulationRunner(
            game_config=candidate_config,
            games_per_batch=self.games_per_batch,
            bot_strategies=self.bot_strategies,
            seed=None,
            fitness_table=candidate_fitness,
        )

        results = runner.run()

        aggregate = results["aggregate"]

        # Calculate candidate score.
        score = self.calculate_balance_score(
            aggregate
        )

        return {
            "parameters": deepcopy(parameters),
            "score": score,
            "aggregate": aggregate,
            "by_strategy": results["by_strategy"],
            "game_summary": results["game_summary"],
            "results": results,
        }
