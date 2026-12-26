
from dataclasses import dataclass

from organisms.environmental_fitness import (
    get_bacterium_fitness,
    get_total_fitness,
)


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

ATP_FITNESS_MULTIPLIER = 2.0


# --------------------------------------------------
# ENVIRONMENTAL EVENT
# --------------------------------------------------

@dataclass
class EnvironmentalEvent:
    environment: str
    trait_fitness: dict
    total_fitness: int
    multiplier: float
    atp_adjustment: float
    actual_atp_change: float


# --------------------------------------------------
# ENVIRONMENTAL ENGINE
# --------------------------------------------------

class EnvironmentalEffectEngine:

    def __init__(self, multiplier=ATP_FITNESS_MULTIPLIER):
        if multiplier < 0:
            raise ValueError("ATP multiplier cannot be negative.")

        self.multiplier = multiplier

    def evaluate(self, bacterium, environment):

        if not bacterium.alive:
            return None

        fitness = get_bacterium_fitness(environment, bacterium)
        total_fitness = sum(fitness.values())

        atp_adjustment = total_fitness * self.multiplier

        actual_change = bacterium.adjust_atp(atp_adjustment)

        return EnvironmentalEvent(
            environment=environment.name,
            trait_fitness=fitness,
            total_fitness=total_fitness,
            multiplier=self.multiplier,
            atp_adjustment=atp_adjustment,
            actual_atp_change=actual_change,
        )
    