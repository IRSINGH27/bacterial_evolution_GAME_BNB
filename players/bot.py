
from players.bot_strategies import (
    RandomStrategy,
    SurvivalStrategy,
    ExplorerStrategy,
    AdaptiveStrategy,
)


BOT_STRATEGIES = {
    "random": RandomStrategy,
    "survival": SurvivalStrategy,
    "explorer": ExplorerStrategy,
    "adaptive": AdaptiveStrategy,
}


class BotPlayer:

    def __init__(
        self,
        player_id="P1",
        name="Bot",
        strategy="random",
        seed=None,
        fitness_table=None,
    ):

        strategy = strategy.lower()

        if strategy not in BOT_STRATEGIES:
            raise ValueError(
                f"Unknown bot strategy: {strategy}"
            )

        self.player_id = player_id
        self.name = name
        self.player_type = "bot"
        self.strategy_name = strategy

        # Preserve the seed for saving and restoration.
        self.seed = seed

        self.strategy = BOT_STRATEGIES[strategy](
            seed=seed,
            fitness_table=fitness_table,
        )

    # --------------------------------------------------
    # PLAYER INFORMATION
    # --------------------------------------------------

    def display_identity(self):

        print(f"\nPlayer: {self.name}")
        print(f"Player ID: {self.player_id}")
        print(f"Player type: {self.player_type}")
        print(f"Bot strategy: {self.strategy_name}")

    # --------------------------------------------------
    # MOVEMENT SELECTION
    # --------------------------------------------------

    def choose_movement(self, bacterium, board):

        return self.strategy.choose_movement(
            bacterium,
            board
        )
