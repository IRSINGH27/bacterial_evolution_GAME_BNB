
from config.game_config import create_game_config
from simulation.simulation_game import SimulationGame


def test_basic_simulation():

    config = create_game_config(
        player_count=2
    )

    config["game"]["max_turns"] = 100

    game = SimulationGame(
        game_config=config,
        bot_strategies=["random", "survival"],
        seed=42,
    )

    results = game.run()

    print("\n========== SIMULATION RESULTS ==========")

    print("Seed:", results["seed"])
    print("Rounds:", results["rounds_completed"])
    print("Winner:", results["winner"])
    print("Survivors:", results["survivors"])

    for player_id, player in results["players"].items():

        print(f"\n{player_id}: {player['strategy']}")

        for key, value in player["metrics"].items():
            print(f"{key}: {value}")

    assert results["seed"] == 42
    assert len(results["players"]) == 2
    assert results["survivor_count"] <= 2

    for player in results["players"].values():

        metrics = player["metrics"]

        assert metrics["initial_atp"] == config["game"]["starting_atp"]
        assert metrics["atp_gained"] >= 0
        assert metrics["atp_consumed"] >= 0
        assert metrics["movement_attempts"] >= 0
        assert metrics["successful_moves"] <= metrics["movement_attempts"]

    print("\nBasic simulation test passed.")


if __name__ == "__main__":
    test_basic_simulation()
