
from organisms.traits import MovementStrategy


class HumanPlayer:

    def __init__(
        self,
        player_id="P1",
        name="Player 1",
    ):

        self.player_id = player_id
        self.name = name
        self.player_type = "human"

    # --------------------------------------------------
    # PLAYER INFORMATION
    # --------------------------------------------------

    def display_identity(self):

        print(f"\nPlayer: {self.name}")
        print(f"Player ID: {self.player_id}")
        print(f"Player type: {self.player_type}")

    # --------------------------------------------------
    # MOVEMENT SELECTION
    # --------------------------------------------------

    def choose_movement(self, bacterium, board):

        strategy = bacterium.traits.movement_strategy

        if strategy != MovementStrategy.FLAGELLA:
            return {}

        current_tile = board.tiles[bacterium.location]
        available = list(current_tile.neighbours.keys())

        print(f"\n========== {self.name}: FLAGELLA MOVEMENT ==========")
        print("1. Choose move/pass and direction")
        print("2. Roll move/pass, choose direction")
        print("3. Roll move/pass and direction")

        if not available:

            print("No neighbouring tiles. You cannot move.")

            return {
                "flagella_option": 1,
                "move_choice": False
            }

        while True:

            try:

                option = int(
                    input("Choose movement option (1-3): ")
                )

                if option in (1, 2, 3):
                    break

            except ValueError:
                pass

            print("Enter 1, 2 or 3.")

        choices = {
            "flagella_option": option
        }

        if option == 1:

            choices["move_choice"] = self._choose_move_pass()

            if choices["move_choice"]:

                choices["direction_choice"] = self._choose_direction(
                    available
                )

        elif option == 2:

            # Direction is requested only if the binary die says MOVE.

            choices["direction_provider"] = (
                lambda: self._choose_direction(
                    list(board.tiles[bacterium.location].neighbours.keys())
                )
            )

        return choices

    # --------------------------------------------------
    # MOVE OR PASS
    # --------------------------------------------------

    @staticmethod
    def _choose_move_pass():

        while True:

            choice = input("Move or pass? (m/p): ").strip().lower()

            if choice in ("m", "move"):
                return True

            if choice in ("p", "pass"):
                return False

            print("Enter m or p.")

    # --------------------------------------------------
    # DIRECTION SELECTION
    # --------------------------------------------------

    @staticmethod
    def _choose_direction(available):

        if not available:
            raise ValueError(
                "No available neighbouring tiles."
            )

        print("\nAvailable directions:")
        print(", ".join(available))

        while True:

            direction = input(
                "Choose direction: "
            ).strip().upper()

            if direction in available:
                return direction

            print(
                "That direction is blocked. Choose from: "
                + ", ".join(available)
            )
