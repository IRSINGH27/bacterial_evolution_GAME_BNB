
from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
)
from world.environment import Environment


# Fitness values
ADVANTAGE = 1
NEUTRAL = 0
DISADVANTAGE = -1


# --------------------------------------------------
# ENVIRONMENTAL FITNESS TABLE
# --------------------------------------------------

ENVIRONMENTAL_FITNESS = {

    Environment.DEEP_SEA: {
        EnergySource: {
            EnergySource.PHOTOTROPHY: DISADVANTAGE,
            EnergySource.CHEMOTROPHY: ADVANTAGE,
        },
        CarbonSource: {
            CarbonSource.AUTOTROPHY: NEUTRAL,
            CarbonSource.HETEROTROPHY: ADVANTAGE,
        },
        ElectronDonor: {
            ElectronDonor.LITHOTROPHY: ADVANTAGE,
            ElectronDonor.ORGANOTROPHY: NEUTRAL,
        },
    },

    Environment.OPEN_OCEAN: {
        EnergySource: {
            EnergySource.PHOTOTROPHY: ADVANTAGE,
            EnergySource.CHEMOTROPHY: NEUTRAL,
        },
        CarbonSource: {
            CarbonSource.AUTOTROPHY: ADVANTAGE,
            CarbonSource.HETEROTROPHY: NEUTRAL,
        },
        ElectronDonor: {
            ElectronDonor.LITHOTROPHY: NEUTRAL,
            ElectronDonor.ORGANOTROPHY: NEUTRAL,
        },
    },

    # Island represents terrestrial habitat
    Environment.ISLAND: {
        EnergySource: {
            EnergySource.PHOTOTROPHY: ADVANTAGE,
            EnergySource.CHEMOTROPHY: NEUTRAL,
        },
        CarbonSource: {
            CarbonSource.AUTOTROPHY: ADVANTAGE,
            CarbonSource.HETEROTROPHY: NEUTRAL,
        },
        ElectronDonor: {
            ElectronDonor.LITHOTROPHY: NEUTRAL,
            ElectronDonor.ORGANOTROPHY: ADVANTAGE,
        },
    },
}


# --------------------------------------------------
# FITNESS LOOKUP
# --------------------------------------------------

def get_trait_fitness(environment, trait):

    if environment not in ENVIRONMENTAL_FITNESS:
        raise ValueError(f"Unknown environment: {environment}")

    for category, trait_values in ENVIRONMENTAL_FITNESS[environment].items():

        if isinstance(trait, category):
            return trait_values[trait]

    raise ValueError(f"Trait not found in fitness table: {trait}")


# --------------------------------------------------
# BACTERIUM FITNESS
# --------------------------------------------------

def get_bacterium_fitness(environment, bacterium):

    nutritional = bacterium.traits.nutritional_strategy

    return {
        "energy_source": get_trait_fitness(
            environment, nutritional.energy_source
        ),
        "carbon_source": get_trait_fitness(
            environment, nutritional.carbon_source
        ),
        "electron_donor": get_trait_fitness(
            environment, nutritional.electron_donor
        ),
    }


def get_total_fitness(environment, bacterium):

    fitness = get_bacterium_fitness(environment, bacterium)

    return sum(fitness.values())
