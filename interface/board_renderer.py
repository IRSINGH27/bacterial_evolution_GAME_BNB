
import time

from world.board import Board
from organisms.bacterium import Bacterium


class BoardRenderer:

    TILE_WIDTH = 7
    TILE_HEIGHT = 3

    ROW_DELAY = 0.06
    MAP_START_DELAY = 0.5
    MAP_END_DELAY = 0.8

    ENVIRONMENT_SYMBOLS = {
        "DEEP_SEA": "D",
        "OPEN_OCEAN": "O",
        "SHALLOW_OCEAN": "S",
        "ISLAND": "I",
    }

    PLAYER_SYMBOLS = ["@", "$", "*", "?"]

    PLAYER_COLORS = [
        "\033[91m",  # Red
        "\033[94m",  # Blue
        "\033[92m",  # Green
        "\033[93m",  # Yellow
    ]

    MULTIPLE_OCCUPANCY_SYMBOL = "+"

    RESET = "\033[0m"

    def __init__(self):
        self.environment_symbols = self.ENVIRONMENT_SYMBOLS

    # --------------------------------------------------
    # NORMALIZE BACTERIA INPUT
    # --------------------------------------------------

    @staticmethod
    def _normalize_bacteria(bacteria):

        if bacteria is None:
            return []

        if isinstance(bacteria, Bacterium):
            return [bacteria]

        bacteria = list(bacteria)

        if not all(
            isinstance(item, Bacterium)
            for item in bacteria
        ):
            raise TypeError(
                "BoardRenderer expects Bacterium objects."
            )

        return bacteria

    # --------------------------------------------------
    # RENDER BOARD
    # --------------------------------------------------

    def render(self, board: Board, bacteria=None):

        if not board.tiles:
            print("The board is empty.")
            return

        bacteria = self._normalize_bacteria(bacteria)

        if len(bacteria) > 4:
            raise ValueError(
                "BoardRenderer supports a maximum of 4 players."
            )

        # ----------------------------------------------
        # IDENTIFY OCCUPIED TILES
        # ----------------------------------------------

        occupants = {}

        for index, bacterium in enumerate(bacteria):

            if not bacterium.alive:
                continue

            if bacterium.location not in board.tiles:
                raise ValueError(
                    f"Bacterium {bacterium.bacterium_id} "
                    f"has invalid location: {bacterium.location}"
                )

            occupants.setdefault(
                bacterium.location, []
            ).append(index)

        coordinates = list(board.tiles.keys())

        min_x = min(x for x, y in coordinates)
        max_x = max(x for x, y in coordinates)

        min_y = min(y for x, y in coordinates)
        max_y = max(y for x, y in coordinates)

        # ----------------------------------------------
        # CALCULATE DISPLAY POSITIONS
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

        canvas_width = max(
            px for px, py in positions.values()
        ) + self.TILE_WIDTH + 2

        canvas_height = max(
            py for px, py in positions.values()
        ) + self.TILE_HEIGHT + 1

        canvas = [
            [" " for _ in range(canvas_width)]
            for _ in range(canvas_height)
        ]

        # ----------------------------------------------
        # DRAW TILES
        # ----------------------------------------------

        for coordinate, tile in board.tiles.items():

            px, py = positions[coordinate]

            symbol = self.environment_symbols.get(
                tile.environment.name,
                "?",
            )

            tile_occupants = occupants.get(
                coordinate,
                [],
            )

            if len(tile_occupants) == 1:

                player_index = tile_occupants[0]

                symbol = self.PLAYER_SYMBOLS[
                    player_index
                ]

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

        # ----------------------------------------------
        # APPLY COLOURS ONLY TO PLAYER POSITIONS
        # ----------------------------------------------

        coloured_positions = {}

        for coordinate, tile_occupants in occupants.items():

            if len(tile_occupants) != 1:
                continue

            player_index = tile_occupants[0]

            px, py = positions[coordinate]

            centre_position = (
                px + 3,
                py + 1,
            )

            coloured_positions[centre_position] = (
                self.PLAYER_COLORS[player_index],
                self.PLAYER_SYMBOLS[player_index],
            )

        coloured_canvas = []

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

            coloured_canvas.append(
                "".join(coloured_row).rstrip()
            )

        # ----------------------------------------------
        # PROGRESSIVE MAP DISPLAY
        # ----------------------------------------------

        print("\n--- BOARD ---\n")

        time.sleep(self.MAP_START_DELAY)

        for row in coloured_canvas:

            print(row, flush=True)

            time.sleep(self.ROW_DELAY)

        time.sleep(self.MAP_END_DELAY)

        # ----------------------------------------------
        # LEGEND
        # ----------------------------------------------

        print("\nLegend:")

        for index, bacterium in enumerate(bacteria):

            symbol = self.PLAYER_SYMBOLS[index]
            colour = self.PLAYER_COLORS[index]

            status = (
                ""
                if bacterium.alive
                else " (Dead)"
            )

            print(
                f"{colour}{symbol}{self.RESET} = "
                f"{bacterium.name}{status}"
            )

        print(
            f"{self.MULTIPLE_OCCUPANCY_SYMBOL} = "
            "Multiple bacteria on the same tile"
        )

        print("D = Deep Sea")
        print("O = Open Ocean")
        print("S = Shallow Ocean")
        print("I = Island")

        time.sleep(0.5)
