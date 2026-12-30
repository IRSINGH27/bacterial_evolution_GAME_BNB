from dataclasses import dataclass

from config.settings import ATP_FITNESS_MULTIPLIER
from organisms.environmental_fitness import get_bacterium_fitness


@dataclass
class EnvironmentalEvent:
    environment: str
    trait_fitness: dict
    total_fitness: float
    multiplier: float
    atp_adjustment: float
    actual_atp_change: float


class EnvironmentalEffectEngine:

    def __init__(
        self,
        multiplier=ATP_FITNESS_MULTIPLIER,
        fitness_table=None,
    ):
        self.multiplier = float(multiplier)
        self.fitness_table = fitness_table

        if self.multiplier < 0:
            raise ValueError(
                "ATP fitness multiplier cannot be negative."
            )

    def evaluate(self, bacterium, environment):

        if not bacterium.alive:
            return None

        fitness = get_bacterium_fitness(
            environment,
            bacterium,
            fitness_table=self.fitness_table,
        )

        total_fitness = sum(fitness.values())

        atp_adjustment = (
            total_fitness * self.multiplier
        )

        actual_change = bacterium.adjust_atp(
            atp_adjustment
        )

        return EnvironmentalEvent(
            environment=environment,
            trait_fitness=fitness,
            total_fitness=total_fitness,
            multiplier=self.multiplier,
            atp_adjustment=atp_adjustment,
            actual_atp_change=actual_change,
        )