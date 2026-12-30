
from utils.save_manager import SaveManager


class GameMenu:

    def __init__(self):
        self.save_manager = SaveManager()

    # --------------------------------------------------
    # DISPLAY GAME MENU
    # --------------------------------------------------

    def display(self):

        print("\n========== GAME MENU ==========")
        print("1. Continue")
        print("2. Save & Exit")

        while True:

            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                return "continue", None

            elif choice == "2":

                save_name = input(
                    "\nEnter a name for this save: "
                ).strip()

                if not save_name:
                    print("Save name cannot be empty.")
                    continue

                try:

                    save_name = self.save_manager._validate_slot_name(
                        save_name
                    )

                    return "save_exit", save_name

                except ValueError as error:
                    print(error)

            else:
                print("Invalid option. Choose 1 or 2.")
