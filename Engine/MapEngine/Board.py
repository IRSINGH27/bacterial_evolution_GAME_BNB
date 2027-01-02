from dataclasses import dataclass
from typing import Dict, Iterator

from .Tile import Tile, GridCoordinate


@dataclass
class Board:

    tiles: Dict[GridCoordinate, Tile]

    def __len__(self) -> int:
        return len(self.tiles)

    def __iter__(self) -> Iterator[Tile]:
        return iter(self.tiles.values())

    def get_tile(
        self,
        coordinate: GridCoordinate
    ) -> Tile | None:

        return self.tiles.get(coordinate)

    def is_connected(self) -> bool:

        if not self.tiles:
            return True

        start = next(iter(self.tiles))

        visited = {start}
        stack = [start]

        while stack:

            current = stack.pop()

            for neighbour in self.tiles[current].neighbours.values():

                if neighbour in self.tiles and neighbour not in visited:

                    visited.add(neighbour)
                    stack.append(neighbour)

        return len(visited) == len(self.tiles)

    def get_state(self) -> dict:

        return {
            "tile_count": len(self.tiles),
            "tiles": {
                f"{x},{y}": tile.get_state()
                for (x, y), tile in self.tiles.items()
            }
        }