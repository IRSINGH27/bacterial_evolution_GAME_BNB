
import random
import math
from dataclasses import dataclass, replace
from typing import List, Optional

from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    MovementStrategy,
)


# -----------------------------
# MUTATION SETTINGS
# -----------------------------

LAMBDA = 1.0
DECK_SIZE = 100
MAX_MUTATION_MAGNITUDE = 3


@dataclass
class MutationEvent:
    magnitude: int
    affected_categories: List[str]
    details: List[str]


class MutationEngine:

    def __init__(self, seed: Optional[int] = None):

        self.random = random.Random(seed)

        # -----------------------------
        # GENERATE FINITE MUTATION DECK
        # -----------------------------

        if LAMBDA <= 0:
            raise ValueError("LAMBDA must be greater than zero.")

        if DECK_SIZE <= 0:
            raise ValueError("DECK_SIZE must be greater than zero.")

        if MAX_MUTATION_MAGNITUDE < 0:
            raise ValueError("Maximum mutation magnitude cannot be negative.")

        # Calculate Poisson probabilities.
        probabilities = [
            math.exp(-LAMBDA)
            * (LAMBDA ** k)
            / math.factorial(k)
            for k in range(MAX_MUTATION_MAGNITUDE + 1)
        ]

        # Normalize probabilities to account for the magnitude cap.
        total_probability = sum(probabilities)

        probabilities = [
            p / total_probability
            for p in probabilities
        ]

        # Convert probabilities into integer card counts.
        card_counts = [
            round(p * DECK_SIZE)
            for p in probabilities
        ]

        # Correct rounding so the deck has exactly DECK_SIZE cards.
        difference = DECK_SIZE - sum(card_counts)
        card_counts[0] += difference

        # Create the deck.
        self.mutation_deck = []

        for magnitude, count in enumerate(card_counts):
            self.mutation_deck.extend([magnitude] * count)

        # Shuffle the deck.
        self.random.shuffle(self.mutation_deck)

        print("\nMutation deck generated:")
        for magnitude, count in enumerate(card_counts):
            print(f"  {magnitude} changes: {count} cards")

        print(f"  Total cards: {len(self.mutation_deck)}")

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
            details=[]
        )

        event.details.append(
            f"Mutation card drawn: {magnitude} trait changes."
        )

        if magnitude == 0:
            event.details.append("No mutation occurred.")
            return event

        # Four independently mutable trait categories.
        categories = [
            "energy_source",
            "carbon_source",
            "electron_donor",
            "movement_strategy",
        ]

        # Select categories without replacement.
        selected = self.random.sample(
            categories,
            magnitude
        )

        old_traits = bacterium.traits
        new_traits = old_traits

        for category in selected:

            if category == "energy_source":

                old_value = (
                    new_traits.nutritional_strategy.energy_source
                )

                new_value = self.random.choice(
                    list(EnergySource)
                )

                new_nutritional = replace(
                    new_traits.nutritional_strategy,
                    energy_source=new_value
                )

                new_traits = replace(
                    new_traits,
                    nutritional_strategy=new_nutritional
                )

            elif category == "carbon_source":

                old_value = (
                    new_traits.nutritional_strategy.carbon_source
                )

                new_value = self.random.choice(
                    list(CarbonSource)
                )

                new_nutritional = replace(
                    new_traits.nutritional_strategy,
                    carbon_source=new_value
                )

                new_traits = replace(
                    new_traits,
                    nutritional_strategy=new_nutritional
                )

            elif category == "electron_donor":

                old_value = (
                    new_traits.nutritional_strategy.electron_donor
                )

                new_value = self.random.choice(
                    list(ElectronDonor)
                )

                new_nutritional = replace(
                    new_traits.nutritional_strategy,
                    electron_donor=new_value
                )

                new_traits = replace(
                    new_traits,
                    nutritional_strategy=new_nutritional
                )

            else:

                old_value = new_traits.movement_strategy

                new_value = self.random.choice(
                    list(MovementStrategy)
                )

                new_traits = replace(
                    new_traits,
                    movement_strategy=new_value
                )

            event.affected_categories.append(category)

            event.details.append(
                f"{category}: {old_value.name} -> {new_value.name}"
            )

        # Apply updated traits.
        bacterium.replace_traits(new_traits)

        return event
