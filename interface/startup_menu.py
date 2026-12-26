
from utils.save_manager import SaveManager


class StartupMenu:

    def __init__(self):
        self.save_manager = SaveManager()

    def display(self):

        while True:

            print("\n========== BACTERIAL EVOLUTION ==========")
            print("1. New Game")
            print("2. Load Game")
            print("3. Exit")

            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                return "new", None

            elif choice == "2":

                saves = self.save_manager.list_saves()

                if not saves:
                    print("\nNo saved games found.")
                    continue

                print("\n========== SAVED GAMES ==========")

                for index, save in enumerate(saves, start=1):
                    print(
                        f"{index}. {save['slot_name']} "
                        f"| Saved: {save['saved_at']}"
                    )

                print("0. Back")

                selection = input("\nSelect a save: ").strip()

                if selection == "0":
                    continue

                try:
                    index = int(selection) - 1

                    if index < 0 or index >= len(saves):
                        raise ValueError

                    return "load", saves[index]["slot_name"]

                except ValueError:
                    print("\nInvalid selection.")

            elif choice == "3":
                return "exit", None

            else:
                print("\nInvalid option. Choose 1, 2 or 3.")
