
import random
from typing import Optional

DIRECTIONS = {
    "N": (0, -1),
    "NE": (1, -1),
    "E": (1, 0),
    "SE": (1, 1),
    "S": (0, 1),
    "SW": (-1, 1),
    "W": (-1, 0),
    "NW": (-1, -1),
}


class Dice:
    def __init__(self, seed: Optional[int] = None):
        self.random = random.Random(seed)

    def roll_binary(self) -> str:
        """Roll an equally likely MOVE/PASS die."""
        return self.random.choice(["MOVE", "PASS"])

    def roll_direction(self) -> str:
        """Roll one of eight equally likely compass directions."""
        return self.random.choice(list(DIRECTIONS))

