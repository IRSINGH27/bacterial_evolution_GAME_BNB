from Engine.Interface.startup_menu import StartupMenu
from Engine.GameEngine.GameSetup import GameSetup
from Engine.GameEngine.GameController import GameController


def main():

    startup_menu = StartupMenu()

    while True:

        try:
            action, selection = startup_menu.display()

            if action == "exit":
                print("\nExiting Bacterial Evolution.")
                break

            elif action == "new":
                print("\nInitializing new game...")

                setup = GameSetup()
                session = setup.create_game(
                    player_configs=selection
                )

                session.display_overview()
                input("\nPress Enter to begin...")

            elif action == "load":
                print("\nLoading saved games is not connected yet.")
                input("\nPress Enter to return to the menu.")
                continue

            else:
                continue

            controller = GameController(
                game_session=session,
                animation_delay=0.01,
                pause_delay=0.5,
                animations=True
            )

            controller.run()

        except KeyboardInterrupt:
            print("\n\nReturning to startup menu.")

        except Exception as error:
            print("\nGAME ERROR")
            print("=" * 50)
            print(f"{type(error).__name__}: {error}")
            input("\nPress Enter to return to the menu.")


if __name__ == "__main__":
    main()