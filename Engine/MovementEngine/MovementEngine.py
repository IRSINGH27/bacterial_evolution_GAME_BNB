
import json
import math
import random

from dataclasses import dataclass, field
from pathlib import Path


PACKAGE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = PACKAGE_DIR / "config" / "movement.json"


# ============================================================
# REPORT
# ============================================================

@dataclass
class MovementReport:

    organism_id: str

    starting_position: tuple | None
    final_position: tuple | None

    path: list = field(default_factory=list)

    motile: bool = False
    shape_similarity: float = 0.0

    extra_step_probability: float = 0.0
    extra_step_attempted: bool = False
    extra_step_successful: bool = False

    steps_taken: int = 0
    reason: str = ""

    def get_state(self) -> dict:

        return {
            "organism_id": self.organism_id,
            "starting_position": self.starting_position,
            "final_position": self.final_position,
            "path": self.path.copy(),
            "motile": self.motile,
            "shape_similarity": self.shape_similarity,
            "extra_step_probability": self.extra_step_probability,
            "extra_step_attempted": self.extra_step_attempted,
            "extra_step_successful": self.extra_step_successful,
            "steps_taken": self.steps_taken,
            "reason": self.reason
        }


# ============================================================
# MOVEMENT ENGINE
# ============================================================

class MovementEngine:

    def __init__(
        self,
        population_engine,
        board,
        config_path=None,
        seed=None
    ):

        self.population_engine = population_engine
        self.board = board

        self.random = random.Random(seed)

        self.config_path = (
            Path(config_path)
            if config_path is not None
            else CONFIG_PATH
        )

        self.config = self._load_config()

        self.movement_history = []

        self.statistics = {
            "total_movement_attempts": 0,
            "organisms_moved": 0,
            "total_steps": 0,
            "extra_step_attempts": 0,
            "extra_steps_successful": 0,
            "stationary_organisms": 0,
            "human_selected_moves": 0,
            "random_selected_moves": 0
        }

    # --------------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------------

    def _load_config(self):

        if not self.config_path.exists():

            raise FileNotFoundError(
                f"Movement config not found: {self.config_path}"
            )

        with self.config_path.open("r", encoding="utf-8") as file:

            config = json.load(file)

        if "movement" not in config:

            raise ValueError(
                "Movement configuration must contain 'movement'."
            )

        movement_config = config["movement"]

        if movement_config.get("shape_advantage_model") != (
            "normalized_poisson"
        ):

            raise ValueError(
                "Unsupported shape advantage probability model."
            )

        lambda_scale = float(
            movement_config.get("lambda_scale", 1.0)
        )

        if lambda_scale <= 0:

            raise ValueError(
                "lambda_scale must be greater than zero."
            )

        if movement_config.get("max_extra_steps", 1) != 1:

            raise ValueError(
                "This version supports exactly one extra step."
            )

        return config

    # --------------------------------------------------------
    # TRAIT EXTRACTION
    # --------------------------------------------------------

    @staticmethod
    def _get_trait_similarity(organism, category, trait_name):

        similarities = []

        for trait in organism.traits:

            if not isinstance(trait, dict):
                continue

            if trait.get("present", True) is False:
                continue

            if trait.get("category") != category:
                continue

            if trait.get("trait") != trait_name:
                continue

            similarity = float(
                trait.get("similarity", 0.0)
            )

            if not 0.0 <= similarity <= 1.0:

                raise ValueError(
                    f"Invalid similarity for {trait_name}: "
                    f"{similarity}"
                )

            similarities.append(similarity)

        return max(similarities, default=0.0)

    def is_motile(self, organism):

        motile_similarity = self._get_trait_similarity(
            organism,
            "movement",
            "motile"
        )

        non_motile_similarity = self._get_trait_similarity(
            organism,
            "movement",
            "non_motile"
        )

        return motile_similarity > non_motile_similarity

    def get_shape_similarity(self, organism):

        return self._get_trait_similarity(
            organism,
            "shape",
            "advantage"
        )

    # --------------------------------------------------------
    # SHAPE ADVANTAGE PROBABILITY
    # --------------------------------------------------------

    def calculate_extra_step_probability(self, similarity):

        similarity = float(similarity)

        if not 0.0 <= similarity <= 1.0:

            raise ValueError(
                "Shape similarity must be between 0 and 1."
            )

        if similarity == 0.0:
            return 0.0

        if similarity == 1.0:
            return 1.0

        lambda_scale = float(
            self.config["movement"]["lambda_scale"]
        )

        lam = lambda_scale * similarity

        numerator = 1.0 - math.exp(-lam)

        denominator = (
            1.0 - math.exp(-lambda_scale)
        )

        probability = numerator / denominator

        return min(1.0, max(0.0, probability))

    # --------------------------------------------------------
    # VALID MOVEMENT DESTINATIONS
    # --------------------------------------------------------

    def get_valid_neighbours(self, position):

        tile = self.board.get_tile(position)

        if tile is None:
            return []

        valid_neighbours = []

        for coordinate in tile.neighbours.values():

            if self.board.get_tile(coordinate) is not None:

                valid_neighbours.append(coordinate)

        return valid_neighbours

    # --------------------------------------------------------
    # SINGLE MOVEMENT STEP
    # --------------------------------------------------------

    def _take_step(self, organism_id, destination=None):

        current_position = (
            self.population_engine.get_position(organism_id)
        )

        if current_position is None:
            return False

        neighbours = self.get_valid_neighbours(
            current_position
        )

        if not neighbours:
            return False

        if destination is None:

            destination = self.random.choice(neighbours)

        elif destination not in neighbours:

            raise ValueError(
                f"Invalid movement destination: {destination}. "
                f"Valid destinations: {neighbours}"
            )

        self.population_engine.move_organism(
            organism_id,
            destination
        )

        return True

    # --------------------------------------------------------
    # AVAILABLE DESTINATIONS
    # --------------------------------------------------------

    def get_available_destinations(self, organism):

        if not organism.alive:
            return []

        if not self.is_motile(organism):
            return []

        position = self.population_engine.get_position(
            organism.organism_id
        )

        if position is None:
            return []

        return self.get_valid_neighbours(position)

    # --------------------------------------------------------
    # MOVE ORGANISM
    # --------------------------------------------------------

    def move_organism(self, organism, destination=None):

        self.statistics["total_movement_attempts"] += 1

        organism_id = organism.organism_id

        starting_position = (
            self.population_engine.get_position(organism_id)
        )

        report = MovementReport(
            organism_id=organism_id,
            starting_position=starting_position,
            final_position=starting_position
        )

        if not organism.alive:

            report.reason = "organism_dead"
            self._record_report(report)

            return report

        if starting_position is None:

            report.reason = "no_position"
            self._record_report(report)

            return report

        # ----------------------------------------------------
        # Check motility
        # ----------------------------------------------------

        if not self.is_motile(organism):

            if destination is not None:

                raise ValueError(
                    "A non-motile organism cannot move."
                )

            report.reason = "non_motile"

            self.statistics["stationary_organisms"] += 1

            self._record_report(report)

            return report

        report.motile = True

        report.shape_similarity = (
            self.get_shape_similarity(organism)
        )

        report.extra_step_probability = (
            self.calculate_extra_step_probability(
                report.shape_similarity
            )
        )

        # ----------------------------------------------------
        # First step
        # ----------------------------------------------------

        if destination is not None:

            valid_neighbours = self.get_valid_neighbours(
                starting_position
            )

            if destination not in valid_neighbours:

                raise ValueError(
                    f"Invalid destination {destination}. "
                    f"Choose one of: {valid_neighbours}"
                )

            self.statistics["human_selected_moves"] += 1

        else:

            self.statistics["random_selected_moves"] += 1

        first_step_successful = self._take_step(
            organism_id,
            destination=destination
        )

        if not first_step_successful:

            report.reason = "no_valid_neighbours"

            self.statistics["stationary_organisms"] += 1

            self._record_report(report)

            return report

        report.steps_taken += 1

        first_position = (
            self.population_engine.get_position(organism_id)
        )

        report.path.append(first_position)

        # ----------------------------------------------------
        # Additional automatic step
        # ----------------------------------------------------

        if report.extra_step_probability > 0:

            report.extra_step_attempted = True

            self.statistics["extra_step_attempts"] += 1

            random_value = self.random.random()

            if random_value < report.extra_step_probability:

                second_step_successful = self._take_step(
                    organism_id
                )

                if second_step_successful:

                    report.extra_step_successful = True

                    report.steps_taken += 1

                    self.statistics[
                        "extra_steps_successful"
                    ] += 1

                    second_position = (
                        self.population_engine.get_position(
                            organism_id
                        )
                    )

                    report.path.append(second_position)

        # ----------------------------------------------------
        # Finalize
        # ----------------------------------------------------

        report.final_position = (
            self.population_engine.get_position(organism_id)
        )

        report.reason = "movement_completed"

        self.statistics["organisms_moved"] += 1

        self.statistics["total_steps"] += report.steps_taken

        self._record_report(report)

        return report

    # --------------------------------------------------------
    # MOVE POPULATION
    # --------------------------------------------------------

    def move_population(self, organisms=None):

        if organisms is None:

            organisms = self.population_engine.get_living_organisms()

        organisms = list(organisms)

        reports = []

        for organism in organisms:

            if organism.alive:

                report = self.move_organism(organism)

                reports.append(report)

        return reports

    # --------------------------------------------------------
    # HISTORY
    # --------------------------------------------------------

    def _record_report(self, report):

        self.movement_history.append(
            report.get_state()
        )

    def get_history(self):

        return [
            event.copy()
            for event in self.movement_history
        ]

    # --------------------------------------------------------
    # STATISTICS
    # --------------------------------------------------------

    def get_statistics(self):

        return {
            **self.statistics,
            "movement_events": len(self.movement_history)
        }

    def reset_statistics(self):

        for key in self.statistics:

            self.statistics[key] = 0

        self.movement_history.clear()
