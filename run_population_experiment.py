from Engine.SimulationEngine.PopulationExperiment import PopulationExperiment


if __name__ == "__main__":
    experiment = PopulationExperiment()

    result = experiment.run(
        initial_population=5,
        replicates=3,
        environment="deep_sea",
        max_turns=50,
        base_seed=12345,
        experiment_name="deep_sea_population_screening"
    )

    print("\n========== POPULATION EXPERIMENT COMPLETE ==========")
    print("Output:", result["output_path"])
    print("Replicates:", result["summary"]["replicate_count"])
    print("Extinct replicates:", result["summary"]["extinction_replicates"])
    print("\nPopulation summary:")
    for key, value in result["summary"]["metrics"].items():
        print(f"{key}: {value}")
