
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable

from organisms.traits import MovementStrategy
from organisms.bacterium import Bacterium
from world.board import Board
from utils.dice import Dice, DIRECTIONS

from mechanics.necrosis import NecrosisEngine


@dataclass
class MovementEvent:
    bacterium_id: str
    start: tuple
    end: tuple
    strategy: str
    action: str
    direction: Optional[str] = None
    moved: bool = False
    atp_spent: int = 0
    environment_changed: bool = False
    entered_environment: Optional[str] = None
    details: List[str] = field(default_factory=list)
    environment_transitions: List[tuple] = field(default_factory=list)
    mutation_results: List[object] = field(default_factory=list)
    movement_steps: List[dict] = field(default_factory=list)


class MovementEngine:

    def __init__(
        self,
        seed: Optional[int] = None,
        flagella_costs: Optional[Dict[int, int]] = None,
        mutation_engine=None,
        necrosis_engine=None,
    ):

        self.dice = Dice(seed)
        self.mutation_engine = mutation_engine

        self.necrosis_engine = (
            necrosis_engine
            if necrosis_engine is not None
            else NecrosisEngine()
        )

        self.flagella_costs = (
            flagella_costs.copy()
            if flagella_costs is not None
            else {1: 2, 2: 1, 3: 0}
        )

        if set(self.flagella_costs) != {1, 2, 3}:
            raise ValueError(
                "Costs must be supplied for options 1, 2 and 3."
            )

        if any(
            not isinstance(cost, int)
            or isinstance(cost, bool)
            or cost < 0
            for cost in self.flagella_costs.values()
        ):
            raise ValueError(
                "ATP costs must be non-negative integers."
            )

    # -----------------------------
    # SAVE / LOAD STATE
    # -----------------------------

    def get_save_state(self):

        return {
            "dice": self.dice.get_save_state(),
            "flagella_costs": self.flagella_costs.copy(),
        }

    def load_save_state(self, state):

        if not isinstance(state, dict):
            raise ValueError(
                "Invalid movement engine save state."
            )

        flagella_costs = state.get("flagella_costs")

        if not isinstance(flagella_costs, dict):
            raise ValueError(
                "Invalid flagella costs in save file."
            )

        try:
            flagella_costs = {
                int(option): cost
                for option, cost in flagella_costs.items()
            }

        except (ValueError, TypeError):
            raise ValueError(
                "Invalid flagella cost options."
            )

        if set(flagella_costs) != {1, 2, 3}:
            raise ValueError(
                "Invalid saved flagella costs."
            )

        if any(
            not isinstance(cost, int)
            or isinstance(cost, bool)
            or cost < 0
            for cost in flagella_costs.values()
        ):
            raise ValueError(
                "Invalid saved ATP costs."
            )

        if "dice" not in state:
            raise ValueError(
                "Dice state is missing from save file."
            )

        self.dice.load_save_state(state["dice"])
        self.flagella_costs = flagella_costs

    # -----------------------------
    # SURVIVAL CHECK
    # -----------------------------

    def _evaluate_survival(self, bacterium, event):

        if self.necrosis_engine.evaluate(bacterium):
            return True

        if bacterium.death_reason == NecrosisEngine.ATP_DEPLETED:
            event.action = "ATP_DEPLETED"

        elif bacterium.death_reason == NecrosisEngine.ATP_OVERLOAD:
            event.action = "ATP_OVERLOAD"

        else:
            event.action = "DEAD"

        event.details.append(
            f"Bacterium died: {bacterium.death_reason}"
        )

        return False

    # -----------------------------
    # MAIN MOVEMENT INTERFACE
    # -----------------------------

    def move(
        self,
        bacterium: Bacterium,
        board: Board,
        flagella_option: Optional[int] = None,
        move_choice: Optional[bool] = None,
        direction_choice: Optional[str] = None,
        direction_provider: Optional[Callable[[], str]] = None,
        turn: Optional[int] = None
    ) -> MovementEvent:

        start = bacterium.location

        event = MovementEvent(
            bacterium_id=bacterium.bacterium_id,
            start=start,
            end=start,
            strategy=bacterium.traits.movement_strategy.name,
            action=""
        )

        if not self._evaluate_survival(bacterium, event):
            event.end = bacterium.location
            return event

        strategy = bacterium.traits.movement_strategy

        if strategy == MovementStrategy.FLAGELLA:

            self._move_flagella(
                bacterium,
                board,
                event,
                flagella_option,
                move_choice,
                direction_choice,
                direction_provider,
                turn
            )

        elif strategy == MovementStrategy.NON_MOTILE:

            self._move_non_motile(
                bacterium,
                board,
                event,
                turn
            )

        elif strategy == MovementStrategy.SHAPE_ADVANTAGE:

            self._move_shape_advantage(
                bacterium,
                board,
                event,
                turn
            )

        event.end = bacterium.location

        return event

    # -----------------------------
    # FLAGELLA ATP COST
    # -----------------------------

    def _charge_flagella(self, bacterium, option, event):

        cost = self.flagella_costs[option]

        if cost == 0:
            return True

        actual_change = bacterium.adjust_atp(-cost)

        event.atp_spent = abs(actual_change)

        event.details.append(
            f"Flagella ATP cost: {event.atp_spent}"
        )

        if not self._evaluate_survival(bacterium, event):

            event.details.append(
                "Movement prevented because the bacterium "
                "died while paying the movement cost."
            )

            return False

        return True

    # -----------------------------
    # FLAGELLA MOVEMENT
    # -----------------------------

    def _move_flagella(
        self,
        bacterium,
        board,
        event,
        option,
        move_choice,
        direction_choice,
        direction_provider,
        turn
    ):

        if option not in (1, 2, 3):
            raise ValueError(
                "Flagella requires option 1, 2 or 3."
            )

        if not self._charge_flagella(
            bacterium,
            option,
            event
        ):
            return

        event.action = f"FLAGELLA_OPTION_{option}"

        if option == 1:

            if move_choice is None:
                raise ValueError(
                    "Option 1 requires move_choice."
                )

            if not move_choice:

                event.details.append(
                    "Player chose PASS."
                )

                return

            direction = self._get_direction(
                direction_choice,
                direction_provider
            )

        elif option == 2:

            result = self.dice.roll_binary()

            event.details.append(
                f"Binary die: {result}"
            )

            if result == "PASS":
                return

            direction = self._get_direction(
                direction_choice,
                direction_provider
            )

        else:

            result = self.dice.roll_binary()

            event.details.append(
                f"Binary die: {result}"
            )

            if result == "PASS":
                return

            direction = self.dice.roll_direction()

        self._attempt_step(
            bacterium,
            board,
            direction,
            event,
            turn
        )

    # -----------------------------
    # NON-MOTILE MOVEMENT
    # -----------------------------

    def _move_non_motile(
        self,
        bacterium,
        board,
        event,
        turn
    ):

        event.action = "NON_MOTILE"

        result = self.dice.roll_binary()

        event.details.append(
            f"Binary die: {result}"
        )

        if result == "PASS":
            return

        direction = self.dice.roll_direction()

        self._attempt_step(
            bacterium,
            board,
            direction,
            event,
            turn
        )

    # -----------------------------
    # SHAPE ADVANTAGE MOVEMENT
    # -----------------------------

    def _move_shape_advantage(
        self,
        bacterium,
        board,
        event,
        turn
    ):

        event.action = "SHAPE_ADVANTAGE"

        for step in range(1, 3):

            if not bacterium.alive:
                break

            direction = self.dice.roll_direction()

            event.details.append(
                f"Step {step}: direction {direction}"
            )

            self._attempt_step(
                bacterium,
                board,
                direction,
                event,
                turn
            )

    # -----------------------------
    # DIRECTION SELECTION
    # -----------------------------

    @staticmethod
    def _get_direction(
        direction_choice,
        direction_provider
    ):

        if direction_provider is not None:
            direction = direction_provider()

        else:
            direction = direction_choice

        if direction not in DIRECTIONS:
            raise ValueError(
                "Invalid direction. Choose: "
                + ", ".join(DIRECTIONS)
            )

        return direction

    # -----------------------------
    # MOVEMENT STEP
    # -----------------------------

    def _attempt_step(
        self,
        bacterium,
        board,
        direction,
        event,
        turn
    ):

        current_tile = board.tiles.get(
            bacterium.location
        )

        if current_tile is None:
            raise ValueError(
                f"Bacterium is not on the board: "
                f"{bacterium.location}"
            )

        destination = current_tile.neighbours.get(
            direction
        )

        event.details.append(
            f"Direction: {direction}"
        )

        if destination is None:

            event.details.append(
                "No tile in that direction. Movement blocked."
            )

            return

        previous = bacterium.location
        previous_environment = current_tile.environment

        destination_tile = board.tiles[destination]
        new_environment = destination_tile.environment

        bacterium.move_to(destination)

        event.moved = True

        event.movement_steps.append({
            "from": list(previous),
            "to": list(destination),
            "direction": direction,
            "from_environment": previous_environment.name,
            "to_environment": new_environment.name,
        })

        event.details.append(
            f"Moved from {previous} to {destination}."
        )

        if previous_environment != new_environment:

            event.environment_changed = True
            event.entered_environment = new_environment.name

            event.environment_transitions.append(
                (
                    previous_environment.name,
                    new_environment.name
                )
            )

            event.details.append(
                f"ENVIRONMENT CHANGE: "
                f"{previous_environment.name} -> "
                f"{new_environment.name}"
            )

            if self.mutation_engine is not None:

                mutation_event = self.mutation_engine.mutate(
                    bacterium,
                    turn=turn
                )

                event.mutation_results.append(
                    mutation_event
                )

                event.details.append("MUTATION:")

                event.details.extend(
                    mutation_event.details
                )
