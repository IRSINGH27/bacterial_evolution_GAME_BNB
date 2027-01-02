
import json
import random

from dataclasses import dataclass, asdict
from pathlib import Path


# ==================================================
# DATA STRUCTURES
# ==================================================

@dataclass
class InteractionTraitResult:

    category: str
    trait: str
    sign: int

    organism_a_similarity: float
    organism_b_similarity: float

    combined_similarity: float

    organism_a_environmental_contribution: float
    organism_b_environmental_contribution: float


@dataclass
class InteractionReport:

    organism_a_id: str
    organism_b_id: str

    environment: str

    decision_a: str
    decision_b: str

    outcome: str

    trait_results: list

    def get_state(self):

        return {
            "organism_a_id": self.organism_a_id,
            "organism_b_id": self.organism_b_id,
            "environment": self.environment,
            "decision_a": self.decision_a,
            "decision_b": self.decision_b,
            "outcome": self.outcome,
            "trait_results": [
                asdict(result)
                for result in self.trait_results
            ]
        }


# ==================================================
# INTERACTION ENGINE
# ==================================================

class InteractionEngine:

    VALID_DECISIONS = {
        "cooperate",
        "defect"
    }

    def __init__(
        self,
        metabolism_engine,
        config_path=None,
        seed=None
    ):

        self.metabolism_engine = metabolism_engine

        self.random = random.Random(seed)

        config_directory = (
            Path(__file__).resolve().parent / "config"
        )

        if config_path is None:
            config_path = config_directory / "interaction.json"

        self.config_path = Path(config_path)

        self.config = self.load_config()

        self.fitness_table = (
            self.metabolism_engine.fitness_table
        )

        self._load_parameters()

        self.total_interactions = 0

        self.outcome_counts = {
            "cooperate_cooperate": 0,
            "cooperate_defect": 0,
            "defect_cooperate": 0,
            "defect_defect": 0
        }

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    def load_config(self):

        with open(
            self.config_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    def _load_parameters(self):

        config = self.config["interaction"]

        self.cooperation_probability = float(
            config["cooperation_probability"]
        )

        self.alpha = float(
            config["synergy_factor"]
        )

        self.unilateral_benefit_fraction = float(
            config["unilateral_benefit_fraction"]
        )

        self.maximum_similarity = float(
            config["maximum_similarity"]
        )

        if not 0.0 <= self.cooperation_probability <= 1.0:
            raise ValueError(
                "Cooperation probability must be between 0 and 1."
            )

        if not 0.0 <= self.alpha <= 1.0:
            raise ValueError(
                "Synergy factor must be between 0 and 1."
            )

        if not 0.0 <= self.unilateral_benefit_fraction <= 1.0:
            raise ValueError(
                "Unilateral benefit fraction must be between 0 and 1."
            )

        if not 0.0 < self.maximum_similarity <= 1.0:
            raise ValueError(
                "Maximum similarity must be greater than 0 and at most 1."
            )

    # --------------------------------------------------
    # ORGANISM VALIDATION
    # --------------------------------------------------

    def validate_organism(self, organism):

        if not organism.alive:
            raise ValueError(
                f"Organism {organism.organism_id} is dead."
            )

        if not isinstance(organism.traits, list):
            raise ValueError(
                "Organism traits must be a list."
            )

        observed_traits = set()

        for expressed_trait in organism.traits:

            if not isinstance(expressed_trait, dict):
                raise ValueError(
                    "Each expressed trait must be a dictionary."
                )

            required_fields = {
                "category",
                "trait",
                "similarity"
            }

            if not required_fields.issubset(
                expressed_trait.keys()
            ):
                raise ValueError(
                    "Expressed trait is missing required fields."
                )

            category = expressed_trait["category"]
            trait = expressed_trait["trait"]

            key = (category, trait)

            if key in observed_traits:
                raise ValueError(
                    f"Duplicate expressed trait: {key}"
                )

            observed_traits.add(key)

            similarity = float(
                expressed_trait["similarity"]
            )

            if not 0.0 <= similarity <= 1.0:
                raise ValueError(
                    f"Invalid trait similarity: {similarity}"
                )

        return True

    # --------------------------------------------------
    # TRAIT EXTRACTION
    # --------------------------------------------------

    def extract_traits(self, organism):

        trait_scores = {}

        for expressed_trait in organism.traits:

            if not expressed_trait.get("present", True):
                continue

            category = expressed_trait["category"]
            trait = expressed_trait["trait"]

            key = (category, trait)

            similarity = float(
                expressed_trait["similarity"]
            )

            trait_scores[key] = similarity

        return trait_scores

    # --------------------------------------------------
    # COOPERATION DECISIONS
    # --------------------------------------------------

    def choose_decision(self):

        if (
            self.random.random()
            < self.cooperation_probability
        ):
            return "cooperate"

        return "defect"

    def validate_decision(self, decision):

        if not isinstance(decision, str):
            raise ValueError(
                "Interaction decision must be a string."
            )

        decision = decision.lower()

        if decision not in self.VALID_DECISIONS:
            raise ValueError(
                f"Invalid interaction decision: {decision}"
            )

        return decision

    # --------------------------------------------------
    # BENEFICIAL TRAIT COMPLEMENTARITY
    # --------------------------------------------------

    def calculate_beneficial_similarity(
        self,
        similarity_a,
        similarity_b
    ):

        if similarity_a <= 0:
            return similarity_b

        if similarity_b <= 0:
            return similarity_a

        combined = (
            (similarity_a + similarity_b) / 2.0
            + self.alpha * min(
                similarity_a,
                similarity_b
            )
        )

        return min(
            self.maximum_similarity,
            combined
        )

    # --------------------------------------------------
    # NEGATIVE TRAIT REDUCTION
    # --------------------------------------------------

    def calculate_negative_similarity(
        self,
        similarity_a,
        similarity_b
    ):

        combined = (
            (similarity_a + similarity_b) / 2.0
            - self.alpha * min(
                similarity_a,
                similarity_b
            )
        )

        return max(0.0, combined)

    # --------------------------------------------------
    # MUTUAL COOPERATION
    # --------------------------------------------------

    def calculate_mutual_cooperation(
        self,
        similarity_a,
        similarity_b,
        sign
    ):

        if sign == 1:

            combined = self.calculate_beneficial_similarity(
                similarity_a,
                similarity_b
            )

            # Each organism receives half of the
            # combined beneficial metabolic system.

            effective_a = combined / 2.0
            effective_b = combined / 2.0

        elif sign == -1:

            combined = self.calculate_negative_similarity(
                similarity_a,
                similarity_b
            )

            # Both organisms experience the reduced
            # negative trait burden.

            effective_a = combined
            effective_b = combined

        else:

            effective_a = similarity_a
            effective_b = similarity_b

            combined = (
                similarity_a + similarity_b
            ) / 2.0

        return (
            combined,
            effective_a,
            effective_b
        )

    # --------------------------------------------------
    # ONE-SIDED COOPERATION
    # --------------------------------------------------

    def calculate_unilateral_cooperation(
        self,
        similarity_a,
        similarity_b,
        sign,
        decision_a
    ):

        # Start with each organism's own phenotype.

        effective_a = similarity_a
        effective_b = similarity_b

        if sign == 1:

            # Only positive traits are shared.
            # The defector receives a fraction of
            # the cooperator's contribution.

            if decision_a == "cooperate":

                effective_b = min(
                    self.maximum_similarity,
                    similarity_b
                    + self.unilateral_benefit_fraction
                    * similarity_a
                )

            else:

                effective_a = min(
                    self.maximum_similarity,
                    similarity_a
                    + self.unilateral_benefit_fraction
                    * similarity_b
                )

        # Negative traits remain unchanged.
        # Any compensation happens through the
        # organism's other positive contributions.

        combined = (
            effective_a + effective_b
        ) / 2.0

        return (
            combined,
            effective_a,
            effective_b
        )

    # --------------------------------------------------
    # MUTUAL DEFECTION
    # --------------------------------------------------

    def calculate_mutual_defection(
        self,
        similarity_a,
        similarity_b
    ):

        return (
            (similarity_a + similarity_b) / 2.0,
            similarity_a,
            similarity_b
        )

    # --------------------------------------------------
    # TRAIT-LEVEL INTERACTION
    # --------------------------------------------------

    def calculate_trait_results(
        self,
        organism_a,
        organism_b,
        decision_a,
        decision_b,
        environment
    ):

        traits_a = self.extract_traits(organism_a)
        traits_b = self.extract_traits(organism_b)

        all_traits = set(traits_a) | set(traits_b)

        results = []

        for category, trait in sorted(all_traits):

            key = (category, trait)

            if key not in self.fitness_table:
                continue

            if environment not in self.fitness_table[key]:
                raise ValueError(
                    f"Unknown environment: {environment}"
                )

            sign = self.fitness_table[key][environment]

            similarity_a = traits_a.get(key, 0.0)
            similarity_b = traits_b.get(key, 0.0)

            if (
                decision_a == "cooperate"
                and decision_b == "cooperate"
            ):

                (
                    combined,
                    effective_a,
                    effective_b
                ) = self.calculate_mutual_cooperation(
                    similarity_a,
                    similarity_b,
                    sign
                )

            elif decision_a != decision_b:

                (
                    combined,
                    effective_a,
                    effective_b
                ) = self.calculate_unilateral_cooperation(
                    similarity_a,
                    similarity_b,
                    sign,
                    decision_a
                )

            else:

                (
                    combined,
                    effective_a,
                    effective_b
                ) = self.calculate_mutual_defection(
                    similarity_a,
                    similarity_b
                )

            results.append(
                InteractionTraitResult(

                    category=category,
                    trait=trait,
                    sign=sign,

                    organism_a_similarity=effective_a,
                    organism_b_similarity=effective_b,

                    combined_similarity=combined,

                    organism_a_environmental_contribution=(
                        sign * effective_a
                    ),

                    organism_b_environmental_contribution=(
                        sign * effective_b
                    )
                )
            )

        return results

    # --------------------------------------------------
    # MAIN INTERACTION
    # --------------------------------------------------

    def interact(
        self,
        organism_a,
        organism_b,
        environment,
        decision_a=None,
        decision_b=None
    ):

        if organism_a.organism_id == organism_b.organism_id:
            raise ValueError(
                "An organism cannot interact with itself."
            )

        self.validate_organism(organism_a)
        self.validate_organism(organism_b)

        if decision_a is None:
            decision_a = self.choose_decision()

        if decision_b is None:
            decision_b = self.choose_decision()

        decision_a = self.validate_decision(decision_a)
        decision_b = self.validate_decision(decision_b)

        available_environments = (
            self.metabolism_engine.config
            ["metabolism"]["available_environments"]
        )

        if environment not in available_environments:
            raise ValueError(
                f"Unknown environment: {environment}"
            )

        trait_results = self.calculate_trait_results(
            organism_a,
            organism_b,
            decision_a,
            decision_b,
            environment
        )

        outcome = (
            f"{decision_a}_{decision_b}"
        )

        self.total_interactions += 1
        self.outcome_counts[outcome] += 1

        return InteractionReport(

            organism_a_id=organism_a.organism_id,
            organism_b_id=organism_b.organism_id,

            environment=environment,

            decision_a=decision_a,
            decision_b=decision_b,

            outcome=outcome,

            trait_results=trait_results
        )

    # --------------------------------------------------
    # STATISTICS
    # --------------------------------------------------

    def get_statistics(self):

        return {
            "total_interactions": self.total_interactions,
            "outcome_counts": self.outcome_counts.copy()
        }


# ==================================================
# TESTING
# ==================================================

if __name__ == "__main__":

    print(
        "InteractionEngine requires a MetabolismEngine instance."
    )
