
import json
import random

from pathlib import Path
from collections import deque
from typing import Optional

from Engine.EnvironmentEngine.Environment import Environment
from .Board import Board
from .Tile import Tile


# --------------------------------------------------
# DIRECTIONS
# --------------------------------------------------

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


# --------------------------------------------------
# CONFIGURATION PATH
# --------------------------------------------------

CONFIG_PATH = (
    Path(__file__).resolve().parent
    / "config"
    / "map_generation.json"
)


# --------------------------------------------------
# MAP GENERATOR
# --------------------------------------------------

class MapGenerator:

    def __init__(
        self,
        seed: Optional[int] = None,
        config_path=CONFIG_PATH
    ):

        # Generate a seed automatically if one is not supplied.
        if seed is None:
            seed = random.SystemRandom().randint(
                0, 2**32 - 1
            )

        if (
            not isinstance(seed, int)
            or isinstance(seed, bool)
            or not 0 <= seed <= 2**32 - 1
        ):
            raise ValueError(
                "seed must be an integer between 0 and 2**32 - 1"
            )

        self.seed = seed
        self.random = random.Random(seed)

        self.config = self._load_config(config_path)

        self.landmass_count = self.config["landmass_count"]
        self.island_probability = self.config["island_probability"]
        self.landmass_size = self.config["landmass_size"]
        self.coastal_shelf_width = self.config["coastal_shelf_width"]
        self.deep_ocean_probability = self.config["deep_ocean_probability"]
        self.geographical_roughness = self.config["geographical_roughness"]

        self._validate_config()

        self.environments = self._load_environments()

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    @staticmethod
    def _load_config(config_path):

        config_path = Path(config_path)

        if not config_path.exists():
            raise FileNotFoundError(
                f"Map configuration not found: {config_path}"
            )

        with open(config_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError(
                "Map configuration must be a JSON object"
            )

        if "map_generation" not in data:
            raise ValueError(
                "Missing map_generation configuration section"
            )

        config = data["map_generation"]

        if not isinstance(config, dict):
            raise ValueError(
                "map_generation must be a JSON object"
            )

        return config

    def _validate_config(self):

        required = {
            "landmass_count",
            "island_probability",
            "landmass_size",
            "coastal_shelf_width",
            "deep_ocean_probability",
            "geographical_roughness"
        }

        missing = required - set(self.config)

        if missing:
            raise ValueError(
                f"Missing map generation parameters: {missing}"
            )

        if (
            not isinstance(self.landmass_count, int)
            or isinstance(self.landmass_count, bool)
            or self.landmass_count < 1
        ):
            raise ValueError(
                "landmass_count must be a positive integer"
            )

        if (
            not isinstance(self.coastal_shelf_width, int)
            or isinstance(self.coastal_shelf_width, bool)
            or self.coastal_shelf_width < 0
        ):
            raise ValueError(
                "coastal_shelf_width must be a non-negative integer"
            )

        for name, value in (
            ("island_probability", self.island_probability),
            ("landmass_size", self.landmass_size),
            ("deep_ocean_probability", self.deep_ocean_probability),
            ("geographical_roughness", self.geographical_roughness)
        ):

            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not 0 <= value <= 1
            ):
                raise ValueError(
                    f"{name} must be between 0 and 1"
                )

        if self.landmass_size == 0:
            raise ValueError(
                "landmass_size must be greater than 0"
            )

    # --------------------------------------------------
    # ENVIRONMENT LOADING
    # --------------------------------------------------

    @staticmethod
    def _load_environments():

        required = {
            "deep_sea",
            "open_ocean",
            "shallow_ocean",
            "island"
        }

        environments = {}

        for environment in Environment:

            data = environment.value
            key = data.key.lower()

            if key in environments:
                raise ValueError(
                    f"Duplicate environment key: {key}"
                )

            environments[key] = environment

        missing = required - set(environments)

        if missing:
            raise ValueError(
                f"Missing environments in environments.json: {missing}"
            )

        return environments

    # --------------------------------------------------
    # COORDINATE GENERATION
    # --------------------------------------------------

    def _generate_coordinates(self, tile_count):

        coordinates = [(0, 0)]
        occupied = {(0, 0)}

        directions = list(DIRECTIONS.values())

        while len(coordinates) < tile_count:

            base = self.random.choice(coordinates)

            dx, dy = self.random.choice(directions)

            candidate = (
                base[0] + dx,
                base[1] + dy
            )

            if candidate not in occupied:

                occupied.add(candidate)
                coordinates.append(candidate)

        return coordinates

    # --------------------------------------------------
    # NEIGHBOUR GRAPH
    # --------------------------------------------------

    @staticmethod
    def _build_neighbours(coordinates):

        coordinate_set = set(coordinates)
        neighbours = {}

        for coordinate in coordinates:

            adjacent = []

            for dx, dy in DIRECTIONS.values():

                candidate = (
                    coordinate[0] + dx,
                    coordinate[1] + dy
                )

                if candidate in coordinate_set:
                    adjacent.append(candidate)

            neighbours[coordinate] = adjacent

        return neighbours

    # --------------------------------------------------
    # REGION GROWTH
    # --------------------------------------------------

    def _grow_region(
        self,
        seed,
        target_size,
        neighbours,
        occupied,
        allowed=None
    ):

        if allowed is None:
            allowed = set(neighbours)

        if seed not in allowed or seed in occupied:
            return set()

        region = {seed}
        occupied.add(seed)

        frontier = {
            neighbour
            for neighbour in neighbours[seed]
            if neighbour in allowed and neighbour not in occupied
        }

        while len(region) < target_size and frontier:

            candidates = sorted(frontier)
            scores = []

            for candidate in candidates:

                adjacent_region = sum(
                    neighbour in region
                    for neighbour in neighbours[candidate]
                )

                smoothness = (
                    adjacent_region
                    * (1 - self.geographical_roughness)
                )

                randomness = self.random.random() * (
                    1 + self.geographical_roughness * 4
                )

                scores.append(
                    max(0.01, smoothness + randomness)
                )

            selected = self.random.choices(
                candidates,
                weights=scores,
                k=1
            )[0]

            region.add(selected)
            occupied.add(selected)
            frontier.discard(selected)

            for neighbour in neighbours[selected]:

                if (
                    neighbour in allowed
                    and neighbour not in occupied
                ):
                    frontier.add(neighbour)

        return region

    # --------------------------------------------------
    # LANDMASS GENERATION
    # --------------------------------------------------

    def _generate_landmasses(self, coordinates, neighbours):

        land_count = max(
            1,
            min(
                len(coordinates),
                round(len(coordinates) * self.landmass_size)
            )
        )

        patch_count = min(
            self.landmass_count,
            land_count
        )

        # Optionally generate one additional island.
        if (
            patch_count < land_count
            and self.random.random() < self.island_probability
        ):
            patch_count += 1

        # Allocate land tiles among landmass patches.
        remaining = land_count
        patch_sizes = []

        for index in range(patch_count):

            patches_left = patch_count - index

            if patches_left == 1:
                size = remaining

            else:
                maximum = remaining - (patches_left - 1)

                size = self.random.randint(
                    1,
                    maximum
                )

            patch_sizes.append(size)
            remaining -= size

        available = set(coordinates)
        land = set()

        for target_size in patch_sizes:

            if not available:
                break

            seed = self.random.choice(sorted(available))

            patch = self._grow_region(
                seed,
                target_size,
                neighbours,
                land,
                allowed=set(coordinates)
            )

            land.update(patch)
            available.difference_update(patch)

        return land

    # --------------------------------------------------
    # DISTANCE FROM LAND
    # --------------------------------------------------

    @staticmethod
    def _distance_from_land(land, neighbours):

        distances = {}
        queue = deque()

        for coordinate in sorted(land):

            distances[coordinate] = 0
            queue.append(coordinate)

        while queue:

            current = queue.popleft()

            for neighbour in neighbours[current]:

                if neighbour not in distances:

                    distances[neighbour] = (
                        distances[current] + 1
                    )

                    queue.append(neighbour)

        return distances

    # --------------------------------------------------
    # OCEAN GENERATION
    # --------------------------------------------------

    def _generate_ocean_environments(
        self,
        coordinates,
        neighbours,
        land
    ):

        distances = self._distance_from_land(
            land,
            neighbours
        )

        environments = {}
        offshore = []

        # Identify coastal and offshore tiles.
        for coordinate in coordinates:

            if coordinate in land:

                environments[coordinate] = "island"

            elif distances[coordinate] <= self.coastal_shelf_width:

                environments[coordinate] = "shallow_ocean"

            else:

                offshore.append(coordinate)

        # Determine the number of deep-sea tiles.
        deep_count = round(
            len(offshore) * self.deep_ocean_probability
        )

        deep_count = min(
            deep_count,
            len(offshore)
        )

        if deep_count > 0:

            offshore_set = set(offshore)
            deep_tiles = set()

            patch_count = min(
                max(1, round(deep_count / 6)),
                deep_count
            )

            remaining = deep_count

            for index in range(patch_count):

                patches_left = patch_count - index

                if patches_left == 1:
                    target_size = remaining

                else:
                    maximum = remaining - (patches_left - 1)

                    target_size = self.random.randint(
                        1,
                        maximum
                    )

                available = offshore_set - deep_tiles

                if not available:
                    break

                seed = self.random.choice(sorted(available))

                patch = self._grow_region(
                    seed,
                    target_size,
                    neighbours,
                    deep_tiles,
                    allowed=offshore_set
                )

                deep_tiles.update(patch)
                remaining -= len(patch)

            for coordinate in deep_tiles:
                environments[coordinate] = "deep_sea"

        # Remaining offshore tiles become open ocean.
        for coordinate in offshore:

            if coordinate not in environments:
                environments[coordinate] = "open_ocean"

        return environments

    # --------------------------------------------------
    # GENERATE BOARD
    # --------------------------------------------------

    def generate(self, tile_count: int) -> Board:

        if (
            not isinstance(tile_count, int)
            or isinstance(tile_count, bool)
            or tile_count < 1
        ):
            raise ValueError(
                "tile_count must be a positive integer"
            )

        # 1. Generate connected coordinates.
        coordinates = self._generate_coordinates(
            tile_count
        )

        # 2. Build eight-directional adjacency.
        neighbours = self._build_neighbours(
            coordinates
        )

        # 3. Generate geographical landmasses.
        land = self._generate_landmasses(
            coordinates,
            neighbours
        )

        # 4. Assign ocean environments.
        environment_map = self._generate_ocean_environments(
            coordinates,
            neighbours,
            land
        )

        # 5. Create tiles.
        tiles = {}

        for coordinate in coordinates:

            environment_key = environment_map[coordinate]

            environment = self.environments[environment_key]

            tiles[coordinate] = Tile(
                coordinate,
                environment
            )

        # 6. Connect all eight directions.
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

        # 7. Construct and validate board.
        board = Board(tiles)

        assert board.is_connected(), (
            "Map generator produced a disconnected board"
        )

        return board
