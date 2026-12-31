
import time
from utils.save_manager import SaveManager


class GameMapReplay:

    TILE_WIDTH = 7
    TILE_HEIGHT = 3

    ENVIRONMENT_SYMBOLS = {
        "DEEP_SEA": "D",
        "OPEN_OCEAN": "O",
        "SHALLOW_OCEAN": "S",
        "ISLAND": "I",
    }

    PLAYER_SYMBOLS = ["@", "$", "*", "&"]

    PLAYER_COLORS = [
        "\033[91m",
        "\033[94m",
        "\033[92m",
        "\033[93m",
    ]

    MULTIPLE_OCCUPANCY_SYMBOL = "+"
    RESET = "\033[0m"

    def __init__(self):

        self.save_manager = SaveManager()

        self.metadata = None
        self.game_data = None

        self.board = {}
        self.players = []
        self.events = []

        self.positions = {}
        self.player_indices = {}

        self.delay = 0.5

    # --------------------------------------------------
    # SAVE SELECTION
    # --------------------------------------------------

    def select_save(self):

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
    # LOAD SAVE
    # --------------------------------------------------

    def load_save(self, slot_name):

        save_data = self.save_manager.load_game(slot_name)

        self.metadata = save_data["metadata"]
        self.game_data = save_data["game_data"]

        self.board = {
            tuple(tile["coordinate"]): tile
            for tile in self.game_data.get("board", [])
        }

        self.players = self.game_data.get("players", [])

        history = self.game_data.get("history", {})

        self.events = sorted(
            history.get("events", []),
            key=lambda event: event["event_id"],
        )

        if not self.board:
            raise ValueError("Saved board is empty.")

        if len(self.players) > 4:
            raise ValueError(
                "Map replay supports a maximum of four players."
            )

        self.player_indices = {
            player["bacterium"]["bacterium_id"]: index
            for index, player in enumerate(self.players)
        }

        self.initialize_positions()

        print(f"\nLoaded save: {slot_name}")

    # --------------------------------------------------
    # INITIAL POSITIONS
    # --------------------------------------------------

    def initialize_positions(self):

        self.positions = {}

        # The first movement event records the starting
        # position of each bacterium.

        for event in self.events:

            if event.get("event_type") != "movement":
                continue

            bacterium_id = event.get("bacterium_id")

            if bacterium_id in self.positions:
                continue

            start = event.get("data", {}).get("start")

            if start is not None:
                self.positions[bacterium_id] = tuple(start)

    # --------------------------------------------------
    # DISPLAY HELPERS
    # --------------------------------------------------

    @staticmethod
    def format_coordinate(coordinate):

        if coordinate is None:
            return "Unknown"

        return f"({coordinate[0]}, {coordinate[1]})"

    def get_player_name(self, bacterium_id):

        for player in self.players:

            bacterium = player.get("bacterium", {})

            if bacterium.get("bacterium_id") == bacterium_id:
                return player.get("name", bacterium_id)

        return bacterium_id

    def get_environment(self, coordinate):

        if coordinate is None:
            return "Unknown"

        tile = self.board.get(tuple(coordinate))

        if tile is None:
            return "Unknown"

        return tile.get("environment", "Unknown")

    # --------------------------------------------------
    # RENDER MAP
    # --------------------------------------------------

    def render_map(self, title=None):

        if not self.board:
            print("The board is empty.")
            return

        occupants = {}

        for bacterium_id, coordinate in self.positions.items():

            if coordinate not in self.board:
                continue

            occupants.setdefault(coordinate, []).append(
                bacterium_id
            )

        coordinates = list(self.board.keys())

        min_x = min(x for x, y in coordinates)
        max_x = max(x for x, y in coordinates)

        min_y = min(y for x, y in coordinates)
        max_y = max(y for x, y in coordinates)

        # ----------------------------------------------
        # DISPLAY POSITIONS
        # ----------------------------------------------

        positions = {}

        for x, y in coordinates:

            display_x = (
                (x - min_x) * 6
                + (y - min_y) * 3
            )

            display_y = (y - min_y) * 3

            positions[(x, y)] = (
                display_x,
                display_y,
            )

        canvas_width = (
            max(px for px, py in positions.values())
            + self.TILE_WIDTH + 2
        )

        canvas_height = (
            max(py for px, py in positions.values())
            + self.TILE_HEIGHT + 1
        )

        canvas = [
            [" " for _ in range(canvas_width)]
            for _ in range(canvas_height)
        ]

        coloured_positions = {}

        # ----------------------------------------------
        # DRAW TILES
        # ----------------------------------------------

        for coordinate, tile in self.board.items():

            px, py = positions[coordinate]

            environment = tile.get("environment", "")

            symbol = self.ENVIRONMENT_SYMBOLS.get(
                environment,
                "?",
            )

            tile_occupants = occupants.get(coordinate, [])

            colour = None

            if len(tile_occupants) == 1:

                bacterium_id = tile_occupants[0]

                player_index = self.player_indices.get(
                    bacterium_id
                )

                if player_index is not None:

                    symbol = self.PLAYER_SYMBOLS[player_index]
                    colour = self.PLAYER_COLORS[player_index]

            elif len(tile_occupants) > 1:

                symbol = self.MULTIPLE_OCCUPANCY_SYMBOL

            tile_art = [
                " /---\\ ",
                "|  {}  |".format(symbol),
                " \\---/ ",
            ]

            for row_index, line in enumerate(tile_art):

                for col_index, character in enumerate(line):

                    draw_x = px + col_index
                    draw_y = py + row_index

                    if (
                        0 <= draw_y < canvas_height
                        and 0 <= draw_x < canvas_width
                    ):

                        canvas[draw_y][draw_x] = character

            if colour is not None:

                coloured_positions[(px + 3, py + 1)] = (
                    colour,
                    symbol,
                )

        # ----------------------------------------------
        # APPLY PLAYER COLOURS
        # ----------------------------------------------

        output = []

        for y, row in enumerate(canvas):

            coloured_row = []

            for x, character in enumerate(row):

                position = (x, y)

                if position in coloured_positions:

                    colour, symbol = coloured_positions[position]

                    coloured_row.append(
                        colour + symbol + self.RESET
                    )

                else:

                    coloured_row.append(character)

            output.append("".join(coloured_row).rstrip())

        # ----------------------------------------------
        # DISPLAY
        # ----------------------------------------------

        print("\n" + "=" * 65)

        if title:
            print(title)

        print("=" * 65)

        for row in output:
            print(row)

        self.show_legend()

    # --------------------------------------------------
    # LEGEND
    # --------------------------------------------------

    def show_legend(self):

        print("\n========== MAP LEGEND ==========")

        print("\nPlayer symbols:")

        for index, player in enumerate(self.players):

            bacterium = player.get("bacterium", {})

            symbol = self.PLAYER_SYMBOLS[index]
            colour = self.PLAYER_COLORS[index]

            bacterium_id = bacterium.get(
                "bacterium_id",
                "Unknown",
            )

            print(
                f"{colour}{symbol}{self.RESET} = "
                f"{player.get('name', 'Unknown')} "
                f"({bacterium_id})"
            )

        print(f"{self.MULTIPLE_OCCUPANCY_SYMBOL} = Multiple bacteria")

        print("\nEnvironment symbols:")

        print("D = Deep Sea")
        print("O = Open Ocean")
        print("S = Shallow Ocean")
        print("I = Island")

        # ----------------------------------------------
        # PLAYER LOCATIONS
        # ----------------------------------------------

        print("\n========== PLAYER LOCATIONS ==========")

        for index, player in enumerate(self.players):

            bacterium = player.get("bacterium", {})

            bacterium_id = bacterium.get(
                "bacterium_id",
                "Unknown",
            )

            symbol = self.PLAYER_SYMBOLS[index]
            colour = self.PLAYER_COLORS[index]

            coordinate = self.positions.get(bacterium_id)

            if coordinate is None:

                print(
                    f"{colour}{symbol}{self.RESET} "
                    f"{player.get('name', 'Unknown')}: "
                    "Starting position unavailable"
                )

                continue

            environment = self.get_environment(coordinate)

            print(
                f"{colour}{symbol}{self.RESET} "
                f"{player.get('name', 'Unknown')} "
                f"({bacterium_id}) | "
                f"Location: {self.format_coordinate(coordinate)} "
                f"| Environment: {environment}"
            )

        print("=" * 65)

    # --------------------------------------------------
    # APPLY MOVEMENT STEP
    # --------------------------------------------------

    def apply_movement_step(self, bacterium_id, step):

        destination = step.get("to")

        if destination is None:
            return False

        destination = tuple(destination)

        if destination not in self.board:

            print(
                f"\nWarning: recorded destination "
                f"{destination} is not on the saved board."
            )

            return False

        self.positions[bacterium_id] = destination

        return True

    # --------------------------------------------------
    # REPLAY MOVEMENT EVENT
    # --------------------------------------------------

    def replay_movement_event(self, event):

        data = event.get("data", {})

        bacterium_id = event.get("bacterium_id")
        player_name = self.get_player_name(bacterium_id)

        print("\n")
        print("-" * 65)

        print(
            f"Turn {event.get('turn')} | "
            f"{player_name} | {bacterium_id}"
        )

        print(f"Action: {data.get('action')}")
        print(f"Strategy: {data.get('strategy')}")

        steps = data.get("movement_steps", [])

        if not steps:

            print(
                f"No successful movement. "
                f"Position: {self.format_coordinate(self.positions.get(bacterium_id))}"
            )

            for detail in data.get("details", []):
                print(f"  - {detail}")

            return

        for index, step in enumerate(steps, start=1):

            start = step.get("from")
            end = step.get("to")

            print(f"\nMovement step {index}/{len(steps)}")

            print(
                f"{self.format_coordinate(start)} "
                f"--{step.get('direction')}--> "
                f"{self.format_coordinate(end)}"
            )

            print(
                f"Environment: "
                f"{step.get('from_environment')} "
                f"-> {step.get('to_environment')}"
            )

            if not self.apply_movement_step(
                bacterium_id,
                step,
            ):
                continue

            self.render_map(
                title=(
                    f"TURN {event.get('turn')} - "
                    f"{player_name} MOVEMENT"
                )
            )

            time.sleep(self.delay)

    # --------------------------------------------------
    # SELECT TURN
    # --------------------------------------------------

    def select_turn(self):

        turns = sorted(
            set(
                event["turn"]
                for event in self.events
                if event.get("event_type") == "movement"
            )
        )

        if not turns:
            print("\nNo movement events recorded.")
            return None

        print("\nAvailable turns:")
        print(", ".join(str(turn) for turn in turns))

        print("\n0. Replay all turns")
        print("-1. Back")

        while True:

            selection = input("\nSelect turn: ").strip()

            try:

                turn = int(selection)

                if turn == -1:
                    return None

                if turn == 0:
                    return 0

                if turn not in turns:
                    raise ValueError

                return turn

            except ValueError:
                print("Invalid turn selection.")

    # --------------------------------------------------
    # REPLAY
    # --------------------------------------------------

    def replay(self, selected_turn):

        all_movement_events = [
            event for event in self.events
            if event.get("event_type") == "movement"
        ]

        if not all_movement_events:
            print("\nNo movement events recorded.")
            return

        # Reset to initial positions.

        self.initialize_positions()

        if selected_turn == 0:

            movement_events = all_movement_events

        else:

            # Reconstruct positions by applying all earlier
            # movement events without displaying them.

            for event in all_movement_events:

                if event.get("turn", 0) >= selected_turn:
                    break

                bacterium_id = event.get("bacterium_id")

                for step in event.get("data", {}).get(
                    "movement_steps", []
                ):

                    self.apply_movement_step(
                        bacterium_id,
                        step,
                    )

            movement_events = [
                event for event in all_movement_events
                if event.get("turn") == selected_turn
            ]

        if not movement_events:
            print("\nNo movement events to replay.")
            return

        print("\nStarting map replay.")

        self.render_map(
            title=(
                "INITIAL POSITIONS"
                if selected_turn == 0
                else f"POSITIONS BEFORE TURN {selected_turn}"
            )
        )

        time.sleep(self.delay)

        for event in movement_events:

            self.replay_movement_event(event)

            print("\nPress Enter to continue, or type q to stop.")

            choice = input("> ").strip().lower()

            if choice == "q":
                break

        print("\n========== REPLAY FINISHED ==========")

        self.render_map(title="CURRENT REPLAY POSITIONS")

    # --------------------------------------------------
    # SETTINGS
    # --------------------------------------------------

    def select_speed(self):

        print("\n========== REPLAY SPEED ==========")
        print("1. Fast")
        print("2. Normal")
        print("3. Slow")

        choice = input("\nSelect speed: ").strip()

        speeds = {
            "1": 0.15,
            "2": 0.5,
            "3": 1.0,
        }

        self.delay = speeds.get(choice, 0.5)

        print(f"\nDelay set to {self.delay} seconds.")

    # --------------------------------------------------
    # MAIN MENU
    # --------------------------------------------------

    def display_menu(self):

        while True:

            print("\n========== MAP REPLAY ==========")
            print("1. Show initial map")
            print("2. Replay all turns")
            print("3. Replay selected turn")
            print("4. Replay speed")
            print("0. Exit")

            choice = input("\nSelect option: ").strip()

            if choice == "1":

                self.initialize_positions()

                self.render_map(
                    title="INITIAL POSITIONS"
                )

            elif choice == "2":

                self.replay(0)

            elif choice == "3":

                turn = self.select_turn()

                if turn is not None:
                    self.replay(turn)

            elif choice == "4":

                self.select_speed()

            elif choice == "0":

                return

            else:

                print("\nInvalid selection.")

    # --------------------------------------------------
    # RUN
    # --------------------------------------------------

    def run(self):

        print(
            "\n========== BACTERIAL EVOLUTION MAP REPLAY =========="
        )

        slot_name = self.select_save()

        if slot_name is None:
            return

        try:

            self.load_save(slot_name)

        except (ValueError, FileNotFoundError, OSError) as error:

            print(f"\nCould not load save: {error}")
            return

        self.display_menu()


if __name__ == "__main__":

    replay = GameMapReplay()
    replay.run()
