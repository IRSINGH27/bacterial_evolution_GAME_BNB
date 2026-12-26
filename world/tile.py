
from dataclasses import dataclass, field
from typing import Dict, Tuple

from world.environment import Environment

GridCoordinate = Tuple[int, int]


@dataclass
class Tile:
    coordinate: GridCoordinate
    environment: Environment
    neighbours: Dict[str, GridCoordinate] = field(default_factory=dict)

    @property
    def x(self) -> int:
        return self.coordinate[0]

    @property
    def y(self) -> int:
        return self.coordinate[1]

    def add_neighbour(
        self,
        direction: str,
        coordinate: GridCoordinate
    ) -> None:
        self.neighbours[direction] = coordinate
