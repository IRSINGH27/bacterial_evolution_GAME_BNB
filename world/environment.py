from enum import Enum

class Environment(Enum):
    DEEP_SEA = ("deep_sea", "D", "Deep Sea")
    OPEN_OCEAN = ("open_ocean", "O", "Open Ocean")
    ISLAND = ("island", "I", "Island")

    def __init__(self, key: str, symbol: str, display_name: str):
        self.key = key
        self.symbol = symbol
        self.display_name = display_name

    @classmethod
    def from_key(cls, key: str):
        for environment in cls:
            if environment.key == key:
                return environment
        raise ValueError(f"Unknown environment: {key}")
