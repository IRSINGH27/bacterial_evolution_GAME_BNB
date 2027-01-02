from dataclasses import dataclass, field
from typing import Dict, Tuple
from Engine.EnvironmentEngine.Environment import Environment

GridCoordinate = Tuple[int, int]


@dataclass
class Tile:

    coordinate: GridCoordinate
    environment: Environment

    neighbours: Dict[str, GridCoordinate] = field(
        default_factory=dict
    )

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

        if direction in self.neighbours:
            raise ValueError(
                f"Neighbour already exists in direction: {direction}"
            )

        self.neighbours[direction] = coordinate

    def get_neighbour(
        self,
        direction: str
    ) -> GridCoordinate | None:

        return self.neighbours.get(direction)

    def get_state(self) -> dict:

        return {
            "coordinate": self.coordinate,
            "environment": self.environment.key,
            "neighbours": self.neighbours.copy()
        }