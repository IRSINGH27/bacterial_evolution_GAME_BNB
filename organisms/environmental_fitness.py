
import csv
import math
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

ADVANTAGE = 1.0
NEUTRAL = 0.0
DISADVANTAGE = -1.0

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

    with config_path.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file, delimiter="\t")

        required_columns = {
            "trait_category",
            "trait",
        } | {
            environment.name.lower()
            for environment in Environment
        }

        if not reader.fieldnames:
            raise ValueError(
                "Environmental fitness TSV is empty."
            )

        missing_columns = (
            required_columns - set(reader.fieldnames)
        )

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
                    f"Unknown trait '{trait_id}' "
                    f"in category '{category}'."
                ) from error

            for environment in Environment:

                environment_column = environment.name.lower()

                try:
                    fitness_value = float(
                        row[environment_column]
                    )

                except (ValueError, TypeError):
                    raise ValueError(
                        f"Invalid fitness value for {trait_id} "
                        f"in {environment_column}."
                    )

                if not math.isfinite(fitness_value):
                    raise ValueError(
                        f"Fitness must be finite for {trait_id} "
                        f"in {environment_column}."
                    )

                category_table = (
                    fitness_table[environment][trait_class]
                )

                if trait in category_table:
                    raise ValueError(
                        f"Duplicate fitness entry: "
                        f"{category}, {trait_id}"
                    )

                category_table[trait] = fitness_value

    # Ensure every defined trait has an entry
    # in every environment.
    for environment, categories in fitness_table.items():

        for trait_class, trait_values in categories.items():

            expected_traits = set(trait_class)
            supplied_traits = set(trait_values)

            missing_traits = expected_traits - supplied_traits

            if missing_traits:
                raise ValueError(
                    f"Missing fitness entries for "
                    f"{environment.name}, "
                    f"{trait_class.__name__}: "
                    f"{[trait.value for trait in missing_traits]}"
                )

    return fitness_table


# --------------------------------------------------
# BASELINE FITNESS TABLE
# --------------------------------------------------

ENVIRONMENTAL_FITNESS = load_environmental_fitness()


# --------------------------------------------------
# FITNESS TABLE VALIDATION
# --------------------------------------------------

def validate_fitness_signs(
    candidate_fitness,
    reference_fitness=None,
):
    """
    Ensure candidate fitness values preserve the signs
    of the reference fitness table.

    Positive remains positive.
    Negative remains negative.
    Zero remains zero.
    """

    if reference_fitness is None:
        reference_fitness = ENVIRONMENTAL_FITNESS

    for environment in Environment:

        if environment not in candidate_fitness:
            raise ValueError(
                f"Missing environment: {environment}"
            )

        for trait_class in TRAIT_CATEGORIES.values():

            if trait_class not in candidate_fitness[environment]:
                raise ValueError(
                    f"Missing trait category: "
                    f"{trait_class.__name__}"
                )

            reference_values = (
                reference_fitness[environment][trait_class]
            )

            candidate_values = (
                candidate_fitness[environment][trait_class]
            )

            if set(candidate_values) != set(reference_values):
                raise ValueError(
                    f"Candidate fitness entries do not match "
                    f"the baseline for {environment.name}, "
                    f"{trait_class.__name__}."
                )

            for trait, reference_value in reference_values.items():

                candidate_value = candidate_values[trait]

                if (
                    not isinstance(candidate_value, (int, float))
                    or isinstance(candidate_value, bool)
                    or not math.isfinite(candidate_value)
                ):
                    raise ValueError(
                        f"Invalid fitness value for {trait} "
                        f"in {environment.name}."
                    )

                # Original zero must remain exactly zero.
                if reference_value == 0:

                    if candidate_value != 0:
                        raise ValueError(
                            f"Zero fitness must remain zero: "
                            f"{environment.name}, {trait.value}."
                        )

                # Original positive must remain positive.
                elif reference_value > 0:

                    if candidate_value <= 0:
                        raise ValueError(
                            f"Positive fitness must remain positive: "
                            f"{environment.name}, {trait.value}."
                        )

                # Original negative must remain negative.
                elif reference_value < 0:

                    if candidate_value >= 0:
                        raise ValueError(
                            f"Negative fitness must remain negative: "
                            f"{environment.name}, {trait.value}."
                        )

    return True


# --------------------------------------------------
# FITNESS TABLE COPY
# --------------------------------------------------

def copy_environmental_fitness(source=None):
    """
    Return an independent copy of the fitness table.

    Candidate simulations can modify their own table
    without changing the global baseline.
    """

    if source is None:
        source = ENVIRONMENTAL_FITNESS

    return {
        environment: {
            trait_class: trait_values.copy()
            for trait_class, trait_values in categories.items()
        }
        for environment, categories in source.items()
    }


# --------------------------------------------------
# FITNESS LOOKUP
# --------------------------------------------------

def get_trait_fitness(
    environment,
    trait,
    fitness_table=None,
):

    if fitness_table is None:
        fitness_table = ENVIRONMENTAL_FITNESS

    if environment not in fitness_table:
        raise ValueError(
            f"Unknown environment: {environment}"
        )

    trait_class = type(trait)

    if trait_class not in TRAIT_CATEGORIES.values():
        raise ValueError(
            f"Unknown trait type: {trait}"
        )

    try:
        return fitness_table[environment][trait_class][trait]

    except KeyError:
        raise ValueError(
            f"Trait not found in fitness table: {trait}"
        )


# --------------------------------------------------
# BACTERIUM FITNESS
# --------------------------------------------------

def get_bacterium_fitness(
    environment,
    bacterium,
    fitness_table=None,
):

    traits = bacterium.traits
    nutritional = traits.nutritional_strategy

    return {
        "energy_source": get_trait_fitness(
            environment,
            nutritional.energy_source,
            fitness_table,
        ),

        "carbon_source": get_trait_fitness(
            environment,
            nutritional.carbon_source,
            fitness_table,
        ),

        "electron_donor": get_trait_fitness(
            environment,
            nutritional.electron_donor,
            fitness_table,
        ),

        "respiration": get_trait_fitness(
            environment,
            traits.respiration_strategy,
            fitness_table,
        ),
    }


# --------------------------------------------------
# TOTAL FITNESS
# --------------------------------------------------

def get_total_fitness(
    environment,
    bacterium,
    fitness_table=None,
):

    fitness = get_bacterium_fitness(
        environment,
        bacterium,
        fitness_table,
    )

    return sum(fitness.values())
