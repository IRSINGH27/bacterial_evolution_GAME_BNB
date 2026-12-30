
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

    # -----------------------------
    # SAVE / LOAD STATE
    # -----------------------------

    def get_save_state(self):
        return {
            "random_state": self.random.getstate(),
        }

    @staticmethod
    def _state_to_tuple(value):

        if isinstance(value, list):
            return tuple(
                Dice._state_to_tuple(item)
                for item in value
            )

        return value

    def load_save_state(self, state):

        if not isinstance(state, dict):
            raise ValueError("Invalid dice save state.")

        random_state = state.get("random_state")

        if not isinstance(random_state, (list, tuple)):
            raise ValueError("Invalid dice random state.")

        restored_state = self._state_to_tuple(random_state)

        test_random = random.Random()
        test_random.setstate(restored_state)

        self.random.setstate(restored_state)
