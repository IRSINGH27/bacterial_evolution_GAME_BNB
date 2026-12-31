
from copy import deepcopy
import math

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

    Environmental fitness optimization:
    - Each non-zero environment-trait combination has
      an independent magnitude parameter.
    - Baseline signs are preserved.
    - Baseline zero values remain zero.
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

        self.reference_fitness = copy_environmental_fitness()

    # --------------------------------------------------
    # FITNESS PARAMETER NAMING
    # --------------------------------------------------

    @staticmethod
    def fitness_parameter_name(
        environment,
        category,
        trait,
    ):

        return (
            f"fitness_{environment.name.lower()}_"
            f"{category}_{trait.value}"
        )

    # --------------------------------------------------
    # GET OPTIMIZABLE FITNESS PARAMETERS
    # --------------------------------------------------

    def get_fitness_parameters(self):

        parameters = {}

        for environment, categories in self.reference_fitness.items():

            for category, trait_class in self.FITNESS_CATEGORIES.items():

                trait_values = categories[trait_class]

                for trait, baseline_value in trait_values.items():

                    if baseline_value == 0:
                        continue

                    parameter_name = self.fitness_parameter_name(
                        environment,
                        category,
                        trait,
                    )

                    parameters[parameter_name] = {
                        "environment": environment,
                        "category": category,
                        "trait": trait,
                        "baseline_value": baseline_value,
                    }

        return parameters

    # --------------------------------------------------
    # BUILD CANDIDATE FITNESS TABLE
    # --------------------------------------------------

    def _build_fitness_table(self, parameters):

        candidate = copy_environmental_fitness(
            self.reference_fitness
        )

        for environment, categories in self.reference_fitness.items():

            for category, trait_class in self.FITNESS_CATEGORIES.items():

                baseline_values = categories[trait_class]
                candidate_values = candidate[environment][trait_class]

                for trait, baseline_value in baseline_values.items():

                    if baseline_value == 0:
                        candidate_values[trait] = 0.0
                        continue

                    parameter_name = self.fitness_parameter_name(
                        environment,
                        category,
                        trait,
                    )

                    if parameter_name not in parameters:
                        raise ValueError(
                            f"Missing fitness parameter: {parameter_name}"
                        )

                    magnitude = float(parameters[parameter_name])

                    if not math.isfinite(magnitude) or magnitude <= 0:
                        raise ValueError(
                            f"Fitness magnitude must be finite "
                            f"and positive: {parameter_name}"
                        )

                    candidate_values[trait] = math.copysign(
                        magnitude,
                        baseline_value,
                    )

        validate_fitness_signs(
            candidate,
            reference_fitness=self.reference_fitness,
        )

        return candidate

    # --------------------------------------------------
    # BUILD CANDIDATE GAME CONFIGURATION
    # --------------------------------------------------

    def _build_game_config(self, parameters):

        candidate_config = deepcopy(self.game_config)

        # ATP fitness multiplier
        atp_multiplier = float(
            parameters["atp_multiplier"]
        )

        if not math.isfinite(atp_multiplier) or atp_multiplier < 0:
            raise ValueError(
                "ATP multiplier must be finite and non-negative."
            )

        candidate_config["environmental_effect"][
            "atp_fitness_multiplier"
        ] = atp_multiplier

        # Mutation distribution
        mutation_lambda = float(
            parameters["mutation_lambda"]
        )

        if not math.isfinite(mutation_lambda) or mutation_lambda <= 0:
            raise ValueError(
                "Mutation lambda must be finite and positive."
            )

        candidate_config["mutation"][
            "distribution"
        ]["lambda"] = mutation_lambda

        # Cooperation parameters
        cooperation_parameters = {
            "interaction_probability": (0.0, 1.0),
            "cooperation_probability": (0.0, 1.0),
            "max_contribution_fraction": (0.0, 0.5),
            "benefit_cost_ratio": (0.0, None),
        }

        for name, (minimum, maximum) in cooperation_parameters.items():

            value = float(parameters[name])

            if not math.isfinite(value):
                raise ValueError(
                    f"{name} must be finite."
                )

            if minimum is not None and value < minimum:
                raise ValueError(
                    f"{name} must be at least {minimum}."
                )

            if maximum is not None and value > maximum:
                raise ValueError(
                    f"{name} must not exceed {maximum}."
                )

            if name == "benefit_cost_ratio" and value <= 0:
                raise ValueError(
                    "benefit_cost_ratio must be positive."
                )

            candidate_config["cooperation"][name] = value

        max_interactions = parameters[
            "max_interactions_per_bacterium_per_round"
        ]

        if (
            not isinstance(max_interactions, int)
            or isinstance(max_interactions, bool)
            or max_interactions <= 0
        ):
            raise ValueError(
                "max_interactions_per_bacterium_per_round "
                "must be a positive integer."
            )

        candidate_config["cooperation"][
            "max_interactions_per_bacterium_per_round"
        ] = max_interactions

        return candidate_config

    # --------------------------------------------------
    # CALCULATE ECOSYSTEM BALANCE SCORE
    # --------------------------------------------------

    @staticmethod
    def calculate_balance_score(aggregate):

        if not aggregate:
            return 0.0

        survival_score = aggregate["survival_rate"]

        mean_atp = aggregate["mean_final_atp"]
        atp_target = 300.0

        atp_score = max(
            0.0,
            1.0 - abs(mean_atp - atp_target) / atp_target,
        )

        transitions = aggregate[
            "mean_environment_transitions"
        ]

        exploration_target = 25.0

        exploration_score = min(
            transitions / exploration_target,
            1.0,
        )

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

        candidate_config = self._build_game_config(
            parameters
        )

        candidate_fitness = self._build_fitness_table(
            parameters
        )

        runner = SimulationRunner(
            game_config=candidate_config,
            games_per_batch=self.games_per_batch,
            bot_strategies=self.bot_strategies,
            seed=None,
            fitness_table=candidate_fitness,
        )

        results = runner.run()

        aggregate = results["aggregate"]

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
