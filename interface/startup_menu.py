
from utils.save_manager import SaveManager


class StartupMenu:

    MIN_PLAYERS = 2
    MAX_PLAYERS = 4

    def __init__(self):

        self.save_manager = SaveManager()

    # ========================================================
    # INPUT HELPERS
    # ========================================================

    @staticmethod
    def get_choice(prompt, valid_choices):

        while True:

            choice = input(prompt).strip()

            if choice in valid_choices:
                return choice

            print("Invalid selection.")

    # ========================================================
    # PLAYER COUNT
    # ========================================================

    def select_player_count(self):

        while True:

            print("\n========== PLAYER COUNT ==========")

            for count in range(
                self.MIN_PLAYERS,
                self.MAX_PLAYERS + 1
            ):

                print(f"{count - 1}. {count} Players")

            print("0. Back")

            choice = self.get_choice(
                "\nSelect player count: ",
                {"0", "1", "2", "3"}
            )

            if choice == "0":
                return None

            return int(choice) + 1

    # ========================================================
    # PLAYER NAME
    # ========================================================

    def select_player_name(self, player_number):

        while True:

            name = input(
                f"\nPlayer {player_number} name: "
            ).strip()

            if not name:
                print("Name cannot be empty.")
                continue

            if len(name) > 25:
                print("Name cannot exceed 25 characters.")
                continue

            return name

    # ========================================================
    # PLAYER CONTROLLER
    # ========================================================

    def select_controller(self, player_number):

        while True:

            print(
                f"\n========== PLAYER {player_number} CONTROL =========="
            )

            print("1. Human")
            print("2. Bot")

            choice = self.get_choice(
                "Select controller: ",
                {"1", "2"}
            )

            if choice == "1":
                return "human"

            return "bot"

    # ========================================================
    # PLAYER CONFIGURATION
    # ========================================================

    def configure_players(self, player_count):

        player_configs = []

        print("\n========== PLAYER SETUP ==========")

        for index in range(player_count):

            player_number = index + 1

            print(
                f"\n---------- PLAYER {player_number} ----------"
            )

            name = self.select_player_name(player_number)

            controller = self.select_controller(
                player_number
            )

            player_configs.append({
                "name": name,
                "controller": controller
            })

        return player_configs

    # ========================================================
    # CONFIRM PLAYER CONFIGURATION
    # ========================================================

    def confirm_players(self, player_configs):

        while True:

            print("\n========== GAME CONFIGURATION ==========")

            for index, player in enumerate(
                player_configs,
                start=1
            ):

                print(
                    f"{index}. {player['name']} "
                    f"| {player['controller'].upper()}"
                )

            print("\n1. Start Game")
            print("2. Configure Players Again")
            print("0. Back")

            choice = self.get_choice(
                "\nSelect option: ",
                {"0", "1", "2"}
            )

            if choice == "1":
                return player_configs

            elif choice == "2":
                return None

            else:
                return "BACK"

    # ========================================================
    # NEW GAME
    # ========================================================

    def new_game(self):

        while True:

            player_count = self.select_player_count()

            if player_count is None:
                return None

            player_configs = self.configure_players(
                player_count
            )

            result = self.confirm_players(
                player_configs
            )

            if result == "BACK":
                return None

            if result is not None:
                return result

    # ========================================================
    # LOAD GAME
    # ========================================================

    def select_save_game(self):

        saves = self.save_manager.list_saves()

        if not saves:

            print("\nNo saved games found.")
            input("\nPress Enter to continue.")

            return None

        while True:

            print("\n========== SAVED GAMES ==========")

            for index, save in enumerate(
                saves,
                start=1
            ):

                print(
                    f"{index}. {save['slot_name']} "
                    f"| Saved: {save['saved_at']}"
                )

            print("0. Back")

            choice = input(
                "\nSelect a save: "
            ).strip()

            if choice == "0":
                return None

            try:

                index = int(choice) - 1

                if not 0 <= index < len(saves):
                    raise ValueError

                return saves[index]["slot_name"]

            except ValueError:

                print("Invalid selection.")

    # ========================================================
    # MAIN MENU
    # ========================================================

    def display(self):

        while True:

            print("\n")
            print("=" * 45)
            print("          BACTERIAL EVOLUTION")
            print("=" * 45)

            print("\n1. New Game")
            print("2. Load Game")
            print("3. Exit")

            choice = self.get_choice(
                "\nSelect an option: ",
                {"1", "2", "3"}
            )

            if choice == "1":

                player_configs = self.new_game()

                if player_configs is not None:
                    return "new", player_configs

            elif choice == "2":

                save_slot = self.select_save_game()

                if save_slot is not None:
                    return "load", save_slot

            elif choice == "3":

                return "exit", None
