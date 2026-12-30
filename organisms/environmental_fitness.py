
import csv
from pathlib import Path

from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    RespirationStrategy,
)
from world.environment import Environment


# --------------------------------------------------
# FITNESS VALUES
# --------------------------------------------------

ADVANTAGE = 1
NEUTRAL = 0
DISADVANTAGE = -1

VALID_FITNESS_VALUES = {
    ADVANTAGE,
    NEUTRAL,
    DISADVANTAGE,
}

TRAIT_CATEGORIES = {
    "energy_source": EnergySource,
    "carbon_source": CarbonSource,
    "electron_donor": ElectronDonor,
    "respiration": RespirationStrategy,
}


# --------------------------------------------------
# LOAD ENVIRONMENTAL FITNESS TSV
# --------------------------------------------------

def load_environmental_fitness(config_path=None):

    if config_path is None:
        config_path = (
            Path(__file__).resolve().parents[1]
            / "data"
            / "enviroments_fitness.tsv"
        )

    config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(
            f"Environmental fitness file not found: {config_path}"
        )

    fitness_table = {
        environment: {
            trait_class: {}
            for trait_class in TRAIT_CATEGORIES.values()
        }
        for environment in Environment
    }

    with config_path.open("r", encoding="utf-8", newline="") as file:

        reader = csv.DictReader(file, delimiter="\t")

        required_columns = {
            "trait_category",
            "trait",
        } | {
            environment.name.lower()
            for environment in Environment
        }

        if not reader.fieldnames:
            raise ValueError("Environmental fitness TSV is empty.")

        missing_columns = required_columns - set(reader.fieldnames)

        if missing_columns:
            raise ValueError(
                f"Missing TSV columns: {sorted(missing_columns)}"
            )

        for row in reader:

            category = row["trait_category"].strip()
            trait_id = row["trait"].strip()

            if category not in TRAIT_CATEGORIES:
                raise ValueError(
                    f"Unknown trait category in TSV: {category}"
                )

            trait_class = TRAIT_CATEGORIES[category]

            try:
                trait = trait_class(trait_id)
            except ValueError as error:
                raise ValueError(
                    f"Unknown trait '{trait_id}' in category '{category}'."
                ) from error

            for environment in Environment:

                environment_column = environment.name.lower()

                try:
                    fitness_value = int(row[environment_column])
                except (ValueError, TypeError):
                    raise ValueError(
                        f"Invalid fitness value for {trait_id} "
                        f"in {environment_column}."
                    )

                if fitness_value not in VALID_FITNESS_VALUES:
                    raise ValueError(
                        f"Fitness must be -1, 0, or 1. "
                        f"Found {fitness_value} for {trait_id} "
                        f"in {environment_column}."
                    )

                category_table = fitness_table[environment][trait_class]

                if trait in category_table:
                    raise ValueError(
                        f"Duplicate fitness entry: {category}, {trait_id}"
                    )

                category_table[trait] = fitness_value

    # Ensure every defined trait has an entry in every environment.
    for environment, categories in fitness_table.items():

        for trait_class, trait_values in categories.items():

            expected_traits = set(trait_class)
            supplied_traits = set(trait_values)

            missing_traits = expected_traits - supplied_traits

            if missing_traits:
                raise ValueError(
                    f"Missing fitness entries for "
                    f"{environment.name}, {trait_class.__name__}: "
                    f"{[trait.value for trait in missing_traits]}"
                )

    return fitness_table


# Load the table once when this module is imported.
ENVIRONMENTAL_FITNESS = load_environmental_fitness()


# --------------------------------------------------
# FITNESS LOOKUP
# --------------------------------------------------

def get_trait_fitness(environment, trait):

    if environment not in ENVIRONMENTAL_FITNESS:
        raise ValueError(f"Unknown environment: {environment}")

    trait_class = type(trait)

    if trait_class not in TRAIT_CATEGORIES.values():
        raise ValueError(f"Unknown trait type: {trait}")

    try:
        return ENVIRONMENTAL_FITNESS[environment][trait_class][trait]
    except KeyError:
        raise ValueError(
            f"Trait not found in fitness table: {trait}"
        )


# --------------------------------------------------
# BACTERIUM FITNESS
# --------------------------------------------------

def get_bacterium_fitness(environment, bacterium):

    traits = bacterium.traits
    nutritional = traits.nutritional_strategy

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
        "respiration": get_trait_fitness(
            environment, traits.respiration_strategy
        ),
    }


# --------------------------------------------------
# TOTAL FITNESS
# --------------------------------------------------

def get_total_fitness(environment, bacterium):

    fitness = get_bacterium_fitness(environment, bacterium)

    return sum(fitness.values())
