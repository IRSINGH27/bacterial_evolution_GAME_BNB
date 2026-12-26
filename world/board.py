from dataclasses import dataclass
from typing import Dict, Iterator, Tuple
from world.tile import Tile, GridCoordinate

@dataclass
class Board:
    tiles: Dict[GridCoordinate, Tile]

    def __len__(self) -> int:
        return len(self.tiles)

    def get_tile(self, coordinate: GridCoordinate):
        return self.tiles.get(coordinate)

    def __iter__(self) -> Iterator[Tile]:
        return iter(self.tiles.values())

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
