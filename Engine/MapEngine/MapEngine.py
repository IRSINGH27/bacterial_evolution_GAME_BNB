
from typing import Optional

from .Board import Board
from .MapGenerator import MapGenerator


class MapEngine:

    def __init__(
        self,
        seed: Optional[int] = None,
        config_path=None
    ):

        self.seed = seed

        if config_path is None:
            self.generator = MapGenerator(seed=seed)
        else:
            self.generator = MapGenerator(
                seed=seed,
                config_path=config_path
            )

        self.board: Optional[Board] = None

    # --------------------------------------------------
    # MAP GENERATION
    # --------------------------------------------------

    def generate_map(self, tile_count: int) -> Board:

        self.board = self.generator.generate(tile_count)

        return self.board

    # --------------------------------------------------
    # BOARD ACCESS
    # --------------------------------------------------

    def get_board(self) -> Optional[Board]:

        return self.board

    def get_tile(self, coordinate):

        if self.board is None:
            raise RuntimeError(
                "Map has not been generated yet."
            )

        return self.board.get_tile(coordinate)

    def get_tiles(self):

        if self.board is None:
            raise RuntimeError(
                "Map has not been generated yet."
            )

        return iter(self.board)

    def get_tile_count(self) -> int:

        if self.board is None:
            return 0

        return len(self.board)

    # --------------------------------------------------
    # MAP INFORMATION
    # --------------------------------------------------

    def is_connected(self) -> bool:

        if self.board is None:
            raise RuntimeError(
                "Map has not been generated yet."
            )

        return self.board.is_connected()

    def get_map_state(self) -> dict:

        if self.board is None:
            raise RuntimeError(
                "Map has not been generated yet."
            )

        return {
            "seed": self.generator.seed,
            "board": self.board.get_state()
        }
