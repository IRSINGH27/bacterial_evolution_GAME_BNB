
from Engine.SimulationEngine.SimulationRunner import SimulationRunner


runner = SimulationRunner(
    tile_count=60,
    initial_energy=100.0,
    max_turns=20
)

results = runner.run_paired_environment_experiment(
    seed=12345
)

for environment, result in results["environments"].items():

    print("\n", "=" * 50)
    print(environment)

    print("Population:")
    print(result["metrics"]["population"])

    print("Evolution:")
    print(result["metrics"]["evolution"])

    print("Phenotype:")
    print(result["metrics"]["phenotype"])
