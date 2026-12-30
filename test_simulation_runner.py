
from config.game_config import create_game_config
from simulation.simulation_runner import SimulationRunner


def test_simulation_runner():

    config = create_game_config(
        player_count=2
    )

    config["game"]["max_turns"] = 100

    runner = SimulationRunner(
        game_config=config,
        games_per_batch=10,
        bot_strategies=["random", "survival"],
        seed=42,
    )

    results = runner.run()

    print("\n========== BATCH RESULTS ==========")

    print("Games:", results["games_per_batch"])
    print("Seeds:", results["game_seeds"])

    print("\n========== GAME SUMMARY ==========")

    for key, value in results["game_summary"].items():
        print(f"{key}: {value}")

    print("\n========== AGGREGATE METRICS ==========")

    for key, value in results["aggregate"].items():
        print(f"{key}: {value}")

    print("\n========== STRATEGY METRICS ==========")

    for strategy, metrics in results["by_strategy"].items():

        print(f"\n{strategy.upper()}")

        for key, value in metrics.items():
            print(f"{key}: {value}")

    assert results["games_per_batch"] == 10
    assert len(results["game_results"]) == 10

    assert results["aggregate"]["total_bacteria"] == 20

    assert 0 <= results["aggregate"]["survival_rate"] <= 1

    assert (
        results["aggregate"]["total_successful_moves"]
        <= results["aggregate"]["total_movement_attempts"]
    )

    assert set(results["by_strategy"]) == {
        "random",
        "survival",
    }

    print("\nSimulation runner test passed.")


if __name__ == "__main__":
    test_simulation_runner()
