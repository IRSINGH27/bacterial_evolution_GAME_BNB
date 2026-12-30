
import random

from organisms.traits import MovementStrategy
from organisms.environmental_fitness import get_bacterium_fitness
from config.settings import ATP_FITNESS_MULTIPLIER


class BaseStrategy:

    def __init__(
        self,
        seed=None,
        fitness_table=None,
    ):

        self.rng = random.Random(seed)
        self.atp_multiplier = ATP_FITNESS_MULTIPLIER
        self.fitness_table = fitness_table

    def evaluate_environment(self, bacterium, environment):

        fitness = get_bacterium_fitness(
            environment,
            bacterium,
            fitness_table=self.fitness_table,
        )

        total_fitness = sum(fitness.values())

        return total_fitness * self.atp_multiplier

    def choose_direction(self, bacterium, board):

        tile = board.tiles[bacterium.location]
        available = list(tile.neighbours.keys())

        if not available:
            return None

        return self.rng.choice(available)

    def choose_movement(self, bacterium, board):

        if bacterium.traits.movement_strategy != MovementStrategy.FLAGELLA:
            return {}

        return self.decide_flagella(bacterium, board)

    def decide_flagella(self, bacterium, board):
        raise NotImplementedError


# --------------------------------------------------
# RANDOM STRATEGY
# --------------------------------------------------

class RandomStrategy(BaseStrategy):

    def decide_flagella(self, bacterium, board):

        tile = board.tiles[bacterium.location]
        available = list(tile.neighbours.keys())

        if not available:
            return {
                "flagella_option": 1,
                "move_choice": False
            }

        option = self.rng.choice([1, 2, 3])

        if option == 1:

            move = self.rng.choice([True, False])

            choices = {
                "flagella_option": 1,
                "move_choice": move
            }

            if move:
                choices["direction_choice"] = self.rng.choice(available)

            return choices

        if option == 2:

            return {
                "flagella_option": 2,
                "direction_provider": lambda: self.choose_direction(
                    bacterium,
                    board
                )
            }

        return {
            "flagella_option": 3
        }


# --------------------------------------------------
# SURVIVAL STRATEGY
# --------------------------------------------------

class SurvivalStrategy(BaseStrategy):

    def decide_flagella(self, bacterium, board):

        tile = board.tiles[bacterium.location]
        available = list(tile.neighbours.keys())

        if not available:
            return {
                "flagella_option": 1,
                "move_choice": False
            }

        current_atp = bacterium.atp

        best_direction = None
        best_gain = float("-inf")

        for direction, coordinate in tile.neighbours.items():

            destination = board.tiles[coordinate]

            gain = self.evaluate_environment(
                bacterium,
                destination.environment
            )

            if gain > best_gain:
                best_gain = gain
                best_direction = direction

        if current_atp <= 10:

            return {
                "flagella_option": 3
            }

        if best_gain > 0:

            return {
                "flagella_option": 2,
                "direction_provider": lambda: best_direction
            }

        return {
            "flagella_option": 1,
            "move_choice": False
        }


# --------------------------------------------------
# EXPLORER STRATEGY
# --------------------------------------------------

class ExplorerStrategy(BaseStrategy):

    def __init__(
        self,
        seed=None,
        fitness_table=None,
    ):

        super().__init__(
            seed=seed,
            fitness_table=fitness_table,
        )

        self.visited = set()

    def decide_flagella(self, bacterium, board):

        tile = board.tiles[bacterium.location]

        available = list(tile.neighbours.keys())

        if not available:
            return {
                "flagella_option": 1,
                "move_choice": False
            }

        candidates = []

        for direction, coordinate in tile.neighbours.items():

            destination = board.tiles[coordinate]

            unexplored = coordinate not in self.visited

            environmental_gain = self.evaluate_environment(
                bacterium,
                destination.environment
            )

            score = environmental_gain

            if unexplored:
                score += 5

            candidates.append(
                (score, direction, coordinate)
            )

        candidates.sort(
            key=lambda item: item[0],
            reverse=True
        )

        best_score, best_direction, destination = candidates[0]

        self.visited.add(bacterium.location)
        self.visited.add(destination)

        return {
            "flagella_option": 2,
            "direction_provider": lambda: best_direction
        }


# --------------------------------------------------
# ADAPTIVE STRATEGY
# --------------------------------------------------

class AdaptiveStrategy(BaseStrategy):

    def decide_flagella(self, bacterium, board):

        tile = board.tiles[bacterium.location]

        available = list(tile.neighbours.keys())

        if not available:
            return {
                "flagella_option": 1,
                "move_choice": False
            }

        current_atp = bacterium.atp

        best_direction = None
        best_score = float("-inf")

        for direction, coordinate in tile.neighbours.items():

            destination = board.tiles[coordinate]

            expected_gain = self.evaluate_environment(
                bacterium,
                destination.environment
            )

            score = expected_gain - 1

            if score > best_score:
                best_score = score
                best_direction = direction

        if current_atp <= 2:

            return {
                "flagella_option": 3
            }

        if best_score > 0:

            return {
                "flagella_option": 2,
                "direction_provider": lambda: best_direction
            }

        return {
            "flagella_option": 3
        }
