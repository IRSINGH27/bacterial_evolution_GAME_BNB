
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
        "ISLAND": "I",
    }

    def __init__(self):
        self.environment_symbols = self.ENVIRONMENT_SYMBOLS

    def render(self, board: Board, bacterium: Bacterium = None):

        if not board.tiles:
            print("The board is empty.")
            return

        coordinates = list(board.tiles.keys())

        min_x = min(x for x, y in coordinates)
        max_x = max(x for x, y in coordinates)
        min_y = min(y for x, y in coordinates)
        max_y = max(y for x, y in coordinates)

        # Scatter tiles using their existing grid coordinates
        positions = {}

        for x, y in coordinates:
            display_x = (x - min_x) * 6 + (y - min_y) * 3
            display_y = (y - min_y) * 3

            positions[(x, y)] = (display_x, display_y)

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

        # Draw tiles
        for coordinate, tile in board.tiles.items():

            px, py = positions[coordinate]

            symbol = self.environment_symbols.get(
                tile.environment.name, "?"
            )

            is_player = (
                bacterium is not None
                and bacterium.location == coordinate
            )

            if is_player:
                symbol = "@"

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

        # Progressive map display
        print("\n--- BOARD ---\n")
        time.sleep(self.MAP_START_DELAY)

        for row in canvas:
            print("".join(row).rstrip(), flush=True)
            time.sleep(self.ROW_DELAY)

        time.sleep(self.MAP_END_DELAY)

        print("\nLegend:")
        print("@ = Your bacterium")
        print("D = Deep Sea")
        print("O = Open Ocean")
        print("I = Island")

        time.sleep(0.5)
