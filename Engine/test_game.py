
# ============================================================
# BACTERIAL EVOLUTION GAME - VISUAL TEST
# ============================================================

from GameEngine.GameSetup import GameSetup
from GameEngine.GameController import GameController


# ============================================================
# CONFIGURATION
# ============================================================

GAME_CONFIG = {
    "tile_count": 30,
    "initial_energy": 100.0,
    "seed": 42,
    "max_turns": 20
}

PLAYERS = [
    {
        "name": "Player 1",
        "controller": "human"
    },
    {
        "name": "Bot 1",
        "controller": "bot"
    }
]

DISPLAY_CONFIG = {
    "animation_delay": 0.015,
    "pause_delay": 0.6,
    "animations": True
}


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 65)
    print("             BACTERIAL EVOLUTION GAME")
    print("=" * 65)

    print("\nInitializing biological engines...")

    # --------------------------------------------------------
    # Create game
    # --------------------------------------------------------

    setup = GameSetup(
        tile_count=GAME_CONFIG["tile_count"],
        initial_energy=GAME_CONFIG["initial_energy"],
        seed=GAME_CONFIG["seed"]
    )

    game = setup.create_game(PLAYERS)

    print("Game initialized.")

    print(f"Map tiles: {GAME_CONFIG['tile_count']}")
    print(f"Players: {len(PLAYERS)}")
    print(f"Seed: {GAME_CONFIG['seed']}")

    # --------------------------------------------------------
    # Create controller
    # --------------------------------------------------------

    controller = GameController(
        game_session=game,
        animation_delay=DISPLAY_CONFIG["animation_delay"],
        pause_delay=DISPLAY_CONFIG["pause_delay"],
        animations=DISPLAY_CONFIG["animations"]
    )

    # --------------------------------------------------------
    # Start game
    # --------------------------------------------------------

    try:

        controller.run(
            max_turns=GAME_CONFIG["max_turns"]
        )

    except KeyboardInterrupt:

        print("\nGame interrupted by user.")

    finally:

        print("\n" + "=" * 65)
        print("              TEST SESSION FINISHED")
        print("=" * 65)

        print("\nGame statistics:")

        print(
            game.population_engine.get_statistics()
        )

        print("\nLineage statistics:")

        print(
            game.lineage_engine.get_statistics()
        )

        print("\nMovement statistics:")

        print(
            game.movement_engine.get_statistics()
        )

        print("\nController history:")

        print(
            f"Turns recorded: {len(controller.turn_history)}"
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
