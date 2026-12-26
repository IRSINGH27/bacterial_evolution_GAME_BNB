
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable

from organisms.traits import MovementStrategy
from organisms.bacterium import Bacterium
from world.board import Board
from utils.dice import Dice, DIRECTIONS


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


class MovementEngine:

    def __init__(
        self,
        seed: Optional[int] = None,
        flagella_costs: Optional[Dict[int, int]] = None,
        mutation_engine=None
    ):
        self.dice = Dice(seed)
        self.mutation_engine = mutation_engine

        self.flagella_costs = (
            flagella_costs
            if flagella_costs is not None
            else {1: 0, 2: 0, 3: 0}
        )

        if set(self.flagella_costs) != {1, 2, 3}:
            raise ValueError(
                "Costs must be supplied for options 1, 2 and 3."
            )

        if any(cost < 0 for cost in self.flagella_costs.values()):
            raise ValueError("ATP costs cannot be negative.")

    def move(
        self,
        bacterium: Bacterium,
        board: Board,
        flagella_option: Optional[int] = None,
        move_choice: Optional[bool] = None,
        direction_choice: Optional[str] = None,
        direction_provider: Optional[Callable[[], str]] = None
    ) -> MovementEvent:

        start = bacterium.location

        event = MovementEvent(
            bacterium_id=bacterium.bacterium_id,
            start=start,
            end=start,
            strategy=bacterium.traits.movement_strategy.name,
            action=""
        )

        if not bacterium.alive:
            event.action = "DEAD"
            event.details.append("Dead bacteria cannot move.")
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
                direction_provider
            )

        elif strategy == MovementStrategy.NON_MOTILE:
            self._move_non_motile(
                bacterium, board, event
            )

        elif strategy == MovementStrategy.SHAPE_ADVANTAGE:
            self._move_shape_advantage(
                bacterium, board, event
            )

        event.end = bacterium.location
        return event

    def _charge_flagella(self, bacterium, option, event):

        cost = self.flagella_costs[option]

        if cost == 0:
            return True

        actual_change = bacterium.adjust_atp(-cost)
        event.atp_spent = abs(actual_change)

        event.details.append(
            f"Flagella ATP cost: {event.atp_spent}"
        )

        if not bacterium.alive:
            event.action = "ATP_DEPLETED"
            event.details.append(
                "Bacterium died while paying movement cost."
            )
            return False

        return True

    def _move_flagella(
        self,
        bacterium,
        board,
        event,
        option,
        move_choice,
        direction_choice,
        direction_provider
    ):

        if option not in (1, 2, 3):
            raise ValueError(
                "Flagella requires option 1, 2 or 3."
            )

        if not self._charge_flagella(
            bacterium, option, event
        ):
            return

        event.action = f"FLAGELLA_OPTION_{option}"

        # OPTION 1: Human chooses move/pass and direction.
        if option == 1:

            if move_choice is None:
                raise ValueError(
                    "Option 1 requires move_choice."
                )

            if not move_choice:
                event.details.append("Player chose PASS.")
                return

            direction = self._get_direction(
                direction_choice,
                direction_provider
            )

        # OPTION 2: Binary die, then human chooses direction.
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

        # OPTION 3: Both decisions are random.
        else:

            result = self.dice.roll_binary()
            event.details.append(
                f"Binary die: {result}"
            )

            if result == "PASS":
                return

            direction = self.dice.roll_direction()

        self._attempt_step(
            bacterium, board, direction, event
        )

    def _move_non_motile(
        self, bacterium, board, event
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
            bacterium, board, direction, event
        )

    def _move_shape_advantage(
        self, bacterium, board, event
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
                bacterium, board, direction, event
            )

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


    def _attempt_step(self, bacterium, board, direction, event):

        current_tile = board.tiles.get(bacterium.location)

        if current_tile is None:
            raise ValueError(
                f"Bacterium is not on the board: {bacterium.location}"
            )

        destination = current_tile.neighbours.get(direction)

        event.details.append(f"Direction: {direction}")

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

        event.details.append(
            f"Moved from {previous} to {destination}."
        )

        if previous_environment != new_environment:

            event.environment_changed = True
            event.entered_environment = new_environment.name

            event.environment_transitions.append(
                (previous_environment.name, new_environment.name)
            )

            event.details.append(
                f"ENVIRONMENT CHANGE: "
                f"{previous_environment.name} -> {new_environment.name}"
            )

            # Trigger mutation immediately on entering the new environment.
            if self.mutation_engine is not None:

                mutation_event = self.mutation_engine.mutate(bacterium)

                event.mutation_results.append(mutation_event)

                event.details.append("MUTATION:")
                event.details.extend(mutation_event.details)