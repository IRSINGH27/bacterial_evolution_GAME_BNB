
from utils.save_manager import SaveManager


class StartupMenu:

    def __init__(self):
        self.save_manager = SaveManager()

    # --------------------------------------------------
    # SELECT PLAYER COUNT
    # --------------------------------------------------

    def select_player_count(self):

        while True:

            print("\n========== PLAYER SELECTION ==========")
            print("1. 2 Players")
            print("2. 3 Players")
            print("3. 4 Players")
            print("0. Back")

            choice = input("\nSelect number of players: ").strip()

            player_options = {
                "1": 2,
                "2": 3,
                "3": 4,
            }

            if choice == "0":
                return None

            if choice in player_options:

                player_count = player_options[choice]

                print(f"\nSelected players: {player_count}")

                return player_count

            print("\nInvalid selection. Choose 1, 2, 3 or 0.")

    # --------------------------------------------------
    # SELECT SAVE GAME
    # --------------------------------------------------

    def select_save_game(self):

        saves = self.save_manager.list_saves()

        if not saves:
            print("\nNo saved games found.")
            return None

        while True:

            print("\n========== SAVED GAMES ==========")

            for index, save in enumerate(saves, start=1):
                print(
                    f"{index}. {save['slot_name']} "
                    f"| Saved: {save['saved_at']}"
                )

            print("0. Back")

            selection = input("\nSelect a save: ").strip()

            if selection == "0":
                return None

            try:

                index = int(selection) - 1

                if index < 0 or index >= len(saves):
                    raise ValueError

                return saves[index]["slot_name"]

            except ValueError:
                print("\nInvalid selection.")

    # --------------------------------------------------
    # STARTUP MENU
    # --------------------------------------------------

    def display(self):

        while True:

            print("\n========== BACTERIAL EVOLUTION ==========")
            print("1. New Game")
            print("2. Load Game")
            print("3. Exit")

            choice = input("\nSelect an option: ").strip()

            # ------------------------------------------
            # NEW GAME
            # ------------------------------------------

            if choice == "1":

                player_count = self.select_player_count()

                if player_count is None:
                    continue

                return "new", player_count

            # ------------------------------------------
            # LOAD GAME
            # ------------------------------------------

            elif choice == "2":

                save_slot = self.select_save_game()

                if save_slot is None:
                    continue

                return "load", save_slot

            # ------------------------------------------
            # EXIT
            # ------------------------------------------

            elif choice == "3":

                return "exit", None

            else:

                print("\nInvalid option. Choose 1, 2 or 3.")
