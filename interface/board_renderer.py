
from typing import Dict, Tuple

from world.board import Board
from organisms.bacterium import Bacterium


class BoardRenderer:

    TILE_WIDTH = 5
    TILE_HEIGHT = 3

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

        # Determine coordinate bounds
        coordinates = list(board.tiles.keys())

        min_x = min(x for x, y in coordinates)
        max_x = max(x for x, y in coordinates)
        min_y = min(y for x, y in coordinates)
        max_y = max(y for x, y in coordinates)

        # Convert grid coordinates into display coordinates.
        # Diagonal directions receive their own visual spacing.
        positions = {}

        for x, y in coordinates:
            display_x = (x - min_x) * 6 + (y - min_y) * 3
            display_y = (y - min_y) * 3

            positions[(x, y)] = (display_x, display_y)

        # Determine canvas size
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

            environment_name = tile.environment.name
            symbol = self.environment_symbols.get(
                environment_name, "?"
            )

            is_player = (
                bacterium is not None
                and bacterium.location == coordinate
            )

            if is_player:
                symbol = "@"

            # Octagonal-style tile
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

        # Print board
        print("\n--- BOARD ---\n")

        for row in canvas:
            print("".join(row).rstrip())

        print("\nLegend:")
        print("@ = Your bacterium")
        print("D = Deep Sea")
        print("O = Open Ocean")
        print("I = Island")
