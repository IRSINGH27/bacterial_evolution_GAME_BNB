
import json
import math
import random
from dataclasses import dataclass, replace
from pathlib import Path
from typing import List, Optional

from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    RespirationStrategy,
    MovementStrategy,
)


# -----------------------------
# MUTATION EVENT
# -----------------------------

@dataclass
class MutationEvent:
    magnitude: int
    affected_categories: List[str]
    details: List[str]


# -----------------------------
# MUTATION ENGINE
# -----------------------------

class MutationEngine:

    def __init__(
        self,
        seed: Optional[int] = None,
        config_path: Optional[str] = None,
    ):

        self.random = random.Random(seed)

        # Load mutation configuration.
        if config_path is None:
            config_path = (
                Path(__file__).resolve().parent.parent
                / "data"
                / "mutation.json"
            )

        self.config = self._load_config(config_path)

        mutation_config = self.config["mutation"]

        distribution = mutation_config["distribution"]
        deck = mutation_config["deck"]
        magnitude_config = mutation_config["magnitude"]

        # Read settings.
        self.distribution_type = distribution["type"]
        self.lambda_value = float(distribution["lambda"])

        self.deck_size = int(deck["size"])

        self.min_magnitude = int(magnitude_config["minimum"])
        self.max_magnitude = int(magnitude_config["maximum"])

        self.categories = mutation_config["mutable_categories"]

        # Validate settings.
        self._validate_config()

        # Generate mutation deck.
        self.mutation_deck = self._generate_mutation_deck()

    # -----------------------------
    # CONFIGURATION
    # -----------------------------

    @staticmethod
    def _load_config(config_path):

        config_path = Path(config_path)

        if not config_path.exists():
            raise FileNotFoundError(
                f"Mutation configuration not found: {config_path}"
            )

        with config_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _validate_config(self):

        if self.distribution_type != "poisson":
            raise ValueError(
                "Only Poisson mutation distributions are currently supported."
            )

        if self.lambda_value <= 0:
            raise ValueError("Poisson lambda must be greater than zero.")

        if self.deck_size <= 0:
            raise ValueError("Mutation deck size must be greater than zero.")

        if self.min_magnitude != 0:
            raise ValueError(
                "The current Poisson implementation requires minimum magnitude 0."
            )

        if self.max_magnitude < 0:
            raise ValueError("Maximum mutation magnitude cannot be negative.")

        if not self.categories:
            raise ValueError("At least one mutable category is required.")

        if len(set(self.categories)) != len(self.categories):
            raise ValueError("Duplicate mutation categories are not allowed.")

        if self.max_magnitude > len(self.categories):
            raise ValueError(
                "Maximum mutation magnitude cannot exceed the number "
                "of mutable categories."
            )

        supported_categories = {
            "energy_source",
            "carbon_source",
            "electron_donor",
            "respiration_strategy",
            "movement_strategy",
        }

        unsupported = set(self.categories) - supported_categories

        if unsupported:
            raise ValueError(
                f"Unsupported mutation categories: {unsupported}"
            )

    # -----------------------------
    # GENERATE MUTATION DECK
    # -----------------------------

    def _generate_mutation_deck(self):

        probabilities = [
            math.exp(-self.lambda_value)
            * (self.lambda_value ** k)
            / math.factorial(k)
            for k in range(self.max_magnitude + 1)
        ]

        # Normalize probabilities after applying magnitude cap.
        total_probability = sum(probabilities)

        probabilities = [
            probability / total_probability
            for probability in probabilities
        ]

        # Convert probabilities into integer card counts.
        card_counts = [
            round(probability * self.deck_size)
            for probability in probabilities
        ]

        # Correct rounding to maintain exact deck size.
        difference = self.deck_size - sum(card_counts)
        card_counts[0] += difference

        mutation_deck = []

        for magnitude, count in enumerate(card_counts):
            mutation_deck.extend([magnitude] * count)

        self.random.shuffle(mutation_deck)

        print("\nMutation deck generated:")

        for magnitude, count in enumerate(card_counts):
            print(f"  {magnitude} changes: {count} cards")

        print(f"  Total cards: {len(mutation_deck)}")

        return mutation_deck

    # -----------------------------
    # DRAW MUTATION CARD
    # -----------------------------

    def draw_mutation_card(self):

        if not self.mutation_deck:
            raise RuntimeError(
                "Mutation deck is empty. No cards remaining."
            )

        return self.mutation_deck.pop()

    # -----------------------------
    # APPLY MUTATION
    # -----------------------------

    def mutate(self, bacterium):

        magnitude = self.draw_mutation_card()

        event = MutationEvent(
            magnitude=magnitude,
            affected_categories=[],
            details=[],
        )

        event.details.append(
            f"Mutation card drawn: {magnitude} trait changes."
        )

        if magnitude == 0:
            event.details.append("No mutation occurred.")
            return event

        selected = self.random.sample(
            self.categories,
            magnitude,
        )

        old_traits = bacterium.traits
        new_traits = old_traits

        for category in selected:

            if category == "energy_source":

                old_value = new_traits.nutritional_strategy.energy_source
                new_value = self.random.choice(list(EnergySource))

                new_nutritional = replace(
                    new_traits.nutritional_strategy,
                    energy_source=new_value,
                )

                new_traits = replace(
                    new_traits,
                    nutritional_strategy=new_nutritional,
                )

            elif category == "carbon_source":

                old_value = new_traits.nutritional_strategy.carbon_source
                new_value = self.random.choice(list(CarbonSource))

                new_nutritional = replace(
                    new_traits.nutritional_strategy,
                    carbon_source=new_value,
                )

                new_traits = replace(
                    new_traits,
                    nutritional_strategy=new_nutritional,
                )

            elif category == "electron_donor":

                old_value = new_traits.nutritional_strategy.electron_donor
                new_value = self.random.choice(list(ElectronDonor))

                new_nutritional = replace(
                    new_traits.nutritional_strategy,
                    electron_donor=new_value,
                )

                new_traits = replace(
                    new_traits,
                    nutritional_strategy=new_nutritional,
                )

            elif category == "respiration_strategy":

                old_value = new_traits.respiration_strategy
                new_value = self.random.choice(list(RespirationStrategy))

                new_traits = replace(
                    new_traits,
                    respiration_strategy=new_value,
                )

            elif category == "movement_strategy":

                old_value = new_traits.movement_strategy
                new_value = self.random.choice(list(MovementStrategy))

                new_traits = replace(
                    new_traits,
                    movement_strategy=new_value,
                )

            event.affected_categories.append(category)

            event.details.append(
                f"{category}: {old_value.name} -> {new_value.name}"
            )

        bacterium.replace_traits(new_traits)

        return event
