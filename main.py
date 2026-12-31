
from interface.startup_menu import StartupMenu
from game.game_setup import GameSetup
from game.game_runner import GameRunner
from config.game_config import create_game_config


def main():

    startup_menu = StartupMenu()

    while True:

        action, selection = startup_menu.display()

        if action == "exit":
            print("\nExiting Bacterial Evolution.")
            break
        if action == "new":

            game_config = create_game_config(player_count=selection)
            session = GameSetup.create_new_game(game_config)

        elif action == "load":

            save_data = startup_menu.save_manager.load_game(
                selection
            )

            session = GameSetup.load_game(
                save_data["game_data"]
            )

        else:
            continue

        runner = GameRunner(session)
        runner.run()


if __name__ == "__main__":
    main()
