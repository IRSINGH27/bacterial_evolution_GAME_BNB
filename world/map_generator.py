
import random
from typing import Dict, Optional

from world.board import Board
from world.environment import Environment
from world.tile import Tile, GridCoordinate

# Eight compass directions.
DIRECTIONS = {
    "N":  (0, -1),
    "NE": (1, -1),
    "E":  (1, 0),
    "SE": (1, 1),
    "S":  (0, 1),
    "SW": (-1, 1),
    "W":  (-1, 0),
    "NW": (-1, -1),
}


class MapGenerator:
    def __init__(self, seed: Optional[int] = None):
        self.random = random.Random(seed)

    def generate(
        self,
        tile_count: int,
        environment_weights: Optional[Dict[str, float]] = None
    ) -> Board:

        if tile_count < 1:
            raise ValueError("tile_count must be at least 1")

        weights = environment_weights or {
            "deep_sea": 1,
            "open_ocean": 1,
            "island": 1
        }

        if (
            any(weight < 0 for weight in weights.values())
            or sum(weights.values()) <= 0
        ):
            raise ValueError(
                "Environment weights must be non-negative "
                "and sum to > 0"
            )

        environments = [
            Environment.from_key(key) for key in weights
        ]
        weight_values = list(weights.values())

        # Generate a random connected map.
        coordinates = [(0, 0)]
        occupied = {(0, 0)}

        while len(coordinates) < tile_count:
            base = self.random.choice(coordinates)
            dx, dy = self.random.choice(list(DIRECTIONS.values()))

            candidate = (
                base[0] + dx,
                base[1] + dy
            )

            if candidate not in occupied:
                occupied.add(candidate)
                coordinates.append(candidate)

        # Assign environments.
        tiles = {}

        for coordinate in coordinates:
            environment = self.random.choices(
                environments,
                weights=weight_values,
                k=1
            )[0]

            tiles[coordinate] = Tile(
                coordinate,
                environment
            )

        # Connect all eight directions.
        for coordinate, tile in tiles.items():
            for direction, (dx, dy) in DIRECTIONS.items():

                neighbour = (
                    coordinate[0] + dx,
                    coordinate[1] + dy
                )

                if neighbour in tiles:
                    tile.add_neighbour(
                        direction,
                        neighbour
                    )

        board = Board(tiles)

        assert board.is_connected(), (
            "Map generator produced a disconnected board"
        )

        return board
