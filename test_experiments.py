
import secrets
from pathlib import Path
from datetime import datetime

from Engine.SimulationEngine.SimulationRunner import SimulationRunner
from Engine.SimulationEngine.SimulationExperiment import SimulationExperiment


# ============================================================
# CONFIGURATION
# ============================================================

CONFIG = {
    "tile_count": 60,
    "initial_energy": 100.0,
    "max_turns": 100,
    "replicate_count": 10,

    "environments": [
        "deep_sea",
        "open_ocean",
        "shallow_ocean",
        "island"
    ],

    "reference_environment": "deep_sea",

    "output_dir": "simulation_results"
}


# ============================================================
# USER INPUT
# ============================================================

def select_experiment():

    print("\n" + "=" * 55)
    print("BACTERIAL EVOLUTION SIMULATION")
    print("=" * 55)

    print("\nSelect simulation type:")
    print("1. Controlled environmental experiments")
    print("2. Spatial heterogeneous experiment")
    print("3. Both")

    while True:

        choice = input("\nSelection [1-3]: ").strip()

        if choice in {"1", "2", "3"}:
            return choice

        print("Invalid selection. Choose 1, 2 or 3.")


def get_integer_input(prompt, default, minimum=1):

    while True:

        value = input(
            f"{prompt} [{default}]: "
        ).strip()

        if not value:
            return default

        try:
            value = int(value)

            if value < minimum:
                print(f"Enter a value >= {minimum}.")
                continue

            return value

        except ValueError:
            print("Enter a valid integer.")


def get_seed():

    print("\nSeed selection:")
    print("1. Generate random seed")
    print("2. Enter seed manually")

    while True:

        choice = input("Selection [1-2]: ").strip()

        if choice == "1":
            return secrets.randbelow(2**32)

        if choice == "2":

            while True:

                try:
                    seed = int(input("Enter seed: "))

                    if 0 <= seed < 2**32:
                        return seed

                    print("Seed must be between 0 and 2^32 - 1.")

                except ValueError:
                    print("Enter a valid integer.")

        print("Invalid selection.")


# ============================================================
# DISPLAY
# ============================================================

def section(title):

    print("\n" + "=" * 70)
    print(title.upper())
    print("=" * 70)


def print_environment_summary(summary):

    section("Controlled environment summary")

    print(
        f"{'Environment':<18}"
        f"{'Extinction':>12}"
        f"{'Persistence':>13}"
        f"{'Final pop.':>12}"
        f"{'Peak pop.':>12}"
        f"{'Max gen.':>10}"
    )

    print("-" * 70)

    for environment, metrics in summary.items():

        print(
            f"{environment:<18}"
            f"{metrics['extinction_fraction']:>11.1%}"
            f"{metrics['persistence_fraction']['mean']:>13.3f}"
            f"{metrics['final_population']['mean']:>12.2f}"
            f"{metrics['peak_population']['mean']:>12.2f}"
            f"{metrics['maximum_generation']['mean']:>10.2f}"
        )


def print_spatial_summary(summary):

    section("Spatial experiment summary")

    for key in [
        "extinction_fraction",
        "final_population",
        "peak_population",
        "mean_population",
        "total_births",
        "total_deaths",
        "persistence_fraction",
        "maximum_generation",
        "mean_shannon_diversity"
    ]:

        value = summary[key]

        if isinstance(value, dict):
            print(
                f"{key:<30}"
                f"Mean: {value['mean']:.3f} "
                f"SD: {value['stdev']:.3f}"
            )
        else:
            print(f"{key:<30}{value}")


# ============================================================
# MAIN
# ============================================================

def main():

    choice = select_experiment()

    replicate_count = get_integer_input(
        "Number of replicates",
        CONFIG["replicate_count"]
    )

    max_turns = get_integer_input(
        "Maximum turns per simulation",
        CONFIG["max_turns"]
    )

    base_seed = get_seed()

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    print("\nExperiment settings")
    print("-" * 40)
    print("Replicates:", replicate_count)
    print("Maximum turns:", max_turns)
    print("Base seed:", base_seed)
    print("Tile count:", CONFIG["tile_count"])

    runner = SimulationRunner(
        tile_count=CONFIG["tile_count"],
        initial_energy=CONFIG["initial_energy"],
        max_turns=max_turns
    )

    experiment = SimulationExperiment(
        runner=runner,
        output_dir=CONFIG["output_dir"]
    )

    # --------------------------------------------------------
    # Controlled environmental experiment
    # --------------------------------------------------------

    if choice in {"1", "3"}:

        section("Running controlled experiments")

        controlled_name = (
            f"controlled_{timestamp}"
        )

        controlled = experiment.run_controlled_experiment(
            replicate_count=replicate_count,
            base_seed=base_seed,
            environments=CONFIG["environments"],
            max_turns=max_turns,
            experiment_name=controlled_name
        )

        print_environment_summary(
            controlled["summary"]
        )

        paired = experiment.calculate_paired_differences(
            controlled,
            reference_environment=CONFIG[
                "reference_environment"
            ]
        )

        section("Paired differences")

        for environment, metrics in (
            paired["differences"].items()
        ):

            print(f"\n{environment} relative to "
                  f"{CONFIG['reference_environment']}")

            for metric, values in metrics.items():

                print(
                    f"{metric:<30}"
                    f"Mean difference: {values['mean']:.3f}"
                )

    # --------------------------------------------------------
    # Spatial experiment
    # --------------------------------------------------------

    if choice in {"2", "3"}:

        section("Running spatial experiments")

        spatial_name = f"spatial_{timestamp}"

        spatial = experiment.run_spatial_experiment(
            replicate_count=replicate_count,
            base_seed=(base_seed + 500000) % (2**32),
            max_turns=max_turns,
            experiment_name=spatial_name
        )

        print_spatial_summary(
            spatial["summary"]
        )

    # --------------------------------------------------------
    # Finished
    # --------------------------------------------------------

    section("Completed")

    print("Base seed:", base_seed)
    print("Replicates:", replicate_count)
    print("Maximum turns:", max_turns)
    print("Output directory:", Path(
        CONFIG["output_dir"]
    ).resolve())


if __name__ == "__main__":
    main()
