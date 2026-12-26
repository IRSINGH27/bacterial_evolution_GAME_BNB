
from world.board import Board


class BoardRenderer:
    """Render the eight-direction irregular board."""

    def render(self, board: Board, bacterium=None) -> None:
        if not board.tiles:
            print("(empty board)")
            return

        rows = {}

        for (x, y), tile in board.tiles.items():
            display_col = 2 * x + y
            rows.setdefault(y, []).append((display_col, tile))

        print("\nGENERATED WORLD MAP")
        print("X = Bacterium | D = Deep Sea | O = Open Ocean | I = Island\n")

        min_col = min(
            col for entries in rows.values() for col, _ in entries
        )
        max_col = max(
            col for entries in rows.values() for col, _ in entries
        )

        min_row = min(rows)
        max_row = max(rows)

        for row in range(min_row, max_row + 1):
            cells = {col: tile for col, tile in rows.get(row, [])}
            line = []

            for col in range(min_col, max_col + 1):
                if col in cells:
                    tile = cells[col]

                    if (
                        bacterium is not None
                        and tile.coordinate == bacterium.location
                    ):
                        symbol = "X"
                    else:
                        symbol = tile.environment.symbol

                    line.append(f"[{symbol}]")
                else:
                    line.append("   ")

            print(" ".join(line))

        print(f"\nTiles: {len(board.tiles)}")
        print(
            f"Connected: {'yes' if board.is_connected() else 'NO'}"
        )

        if bacterium is not None:
            print(f"\nBacterium position: {bacterium.location}")
            current_tile = board.tiles[bacterium.location]

            print("Available directions:")
            for direction, coordinate in current_tile.neighbours.items():
                print(f"  {direction}: {coordinate}")

        print("\nCoordinates and neighbours:")

        for coordinate, tile in sorted(board.tiles.items()):
            neighbours = ", ".join(
                f"{direction}:{coord}"
                for direction, coord in tile.neighbours.items()
            )

            print(
                f"  {coordinate} "
                f"{tile.environment.display_name:<12} -> {neighbours}"
            )
