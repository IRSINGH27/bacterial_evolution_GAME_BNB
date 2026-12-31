
from game.history_recorder import (
    record_death_if_needed,
    record_environmental_event,
    record_movement_events,
)


class PlayerTurnProcessor:

    def __init__(
        self,
        board,
        environmental_engine,
        necrosis_engine,
        history=None,
        display=True,
    ):

        self.board = board
        self.environmental_engine = environmental_engine
        self.necrosis_engine = necrosis_engine
        self.history = history
        self.display = display

    # --------------------------------------------------
    # ENVIRONMENTAL EFFECTS
    # --------------------------------------------------

    def process_environment(self, player, round_number):

        bacterium = player.bacterium

        if not player.alive:
            return None

        tile = self.board.get_tile(
            bacterium.location
        )

        if tile is None:
            return None

        environment = tile.environment
        atp_before = bacterium.atp

        event = self.environmental_engine.evaluate(
            bacterium,
            environment,
        )

        atp_after = bacterium.atp

        if event is None:
            return None

        if self.history is not None:

            record_environmental_event(
                self.history,
                player,
                round_number,
                event,
                atp_before,
                atp_after,
                environment,
            )

        if self.display:
            self.display_environment(
                event,
                environment,
                atp_before,
                atp_after,
            )

        self.check_death(
            player,
            round_number,
        )

        return {
            "event": event,
            "environment": environment,
            "atp_before": atp_before,
            "atp_after": atp_after,
            "atp_change": atp_after - atp_before,
            "trait_fitness": getattr(
                event,
                "trait_fitness",
                {},
            ),
        }

    # --------------------------------------------------
    # MOVEMENT
    # --------------------------------------------------

    def process_movement(self, player, round_number):

        if not player.alive:
            return None

        bacterium = player.bacterium

        choices = player.controller.choose_movement(
            bacterium,
            self.board,
        )

        if choices is None:
            return None

        if not isinstance(choices, dict):
            raise TypeError(
                "choose_movement() must return a dictionary."
            )

        atp_before = bacterium.atp

        event = player.movement_engine.move(
            bacterium,
            self.board,
            turn=round_number,
            **choices,
        )

        if event is None:
            return None

        atp_after = bacterium.atp

        if hasattr(event, "mutation_results"):

            for mutation in event.mutation_results:
                player.lineage.record_mutation(mutation)

        if self.history is not None:

            record_movement_events(
                self.history,
                player,
                round_number,
                event,
                atp_before,
                atp_after,
            )

        if self.display:
            self.display_movement(
                event,
                atp_before,
                atp_after,
            )

        self.check_death(
            player,
            round_number,
        )

        return {
            "event": event,
            "atp_before": atp_before,
            "atp_after": atp_after,
            "atp_change": atp_after - atp_before,
            "atp_spent": getattr(
                event,
                "atp_spent",
                0.0,
            ),
            "moved": getattr(
                event,
                "moved",
                False,
            ),
            "environment_transitions": getattr(
                event,
                "environment_transitions",
                [],
            ),
            "mutation_results": getattr(
                event,
                "mutation_results",
                [],
            ),
        }

    # --------------------------------------------------
    # NECROSIS
    # --------------------------------------------------

    def check_death(self, player, round_number):

        if not player.alive:
            return False

        self.necrosis_engine.evaluate(
            player.bacterium
        )

        if self.history is not None:

            record_death_if_needed(
                self.history,
                player,
                round_number,
            )

        if self.display and not player.alive:

            print(
                f"\n{player.name}'s bacterium has died."
            )

        return player.alive

    # --------------------------------------------------
    # ENVIRONMENT DISPLAY
    # --------------------------------------------------

    @staticmethod
    def display_environment(
        event,
        environment,
        atp_before,
        atp_after,
    ):

        print("\nEnvironmental effects:")
        print(f"  Environment: {environment.name}")
        print(
            f"  ATP: {atp_before:.2f} -> {atp_after:.2f}"
        )
        print(
            f"  ATP change: {atp_after - atp_before:+.2f}"
        )

        if hasattr(event, "trait_fitness"):

            print("  Trait fitness:")

            for trait, fitness in event.trait_fitness.items():
                print(f"    {trait}: {fitness:.3f}")

        if hasattr(event, "total_fitness"):
            print(
                f"  Total fitness: {event.total_fitness:.3f}"
            )

        if hasattr(event, "multiplier"):
            print(
                f"  Fitness multiplier: {event.multiplier:.3f}"
            )

        if hasattr(event, "atp_adjustment"):
            print(
                f"  ATP adjustment: {event.atp_adjustment:+.2f}"
            )

    # --------------------------------------------------
    # MOVEMENT DISPLAY
    # --------------------------------------------------

    @staticmethod
    def display_movement(
        event,
        atp_before,
        atp_after,
    ):

        print("\nMovement:")
        print(f"  Action: {event.action}")

        if hasattr(event, "strategy"):
            print(f"  Strategy: {event.strategy}")

        if hasattr(event, "start"):
            print(f"  Start: {event.start}")

        if hasattr(event, "end"):
            print(f"  End: {event.end}")

        if hasattr(event, "moved"):
            print(f"  Moved: {event.moved}")

        if hasattr(event, "direction"):
            print(f"  Direction: {event.direction}")

        if hasattr(event, "movement_steps"):
            print(
                f"  Movement steps: {event.movement_steps}"
            )

        if hasattr(event, "atp_spent"):
            print(
                f"  ATP spent: {event.atp_spent:.2f}"
            )

        print(
            f"  ATP: {atp_before:.2f} -> {atp_after:.2f}"
        )

        if hasattr(event, "details") and event.details:
            print(f"  Details: {event.details}")

    # --------------------------------------------------
    # COMPLETE PLAYER TURN
    # --------------------------------------------------

    def process_turn(self, player, round_number):

        result = {
            "environment": None,
            "movement": None,
            "alive": player.alive,
        }

        if not player.alive:
            return result

        if self.display:

            print(
                f"\n{'=' * 55}\n"
                f"Round {round_number} - {player.name}\n"
                f"{'=' * 55}"
            )

        result["environment"] = self.process_environment(
            player,
            round_number,
        )

        if not player.alive:

            result["alive"] = False
            return result

        result["movement"] = self.process_movement(
            player,
            round_number,
        )

        result["alive"] = player.alive

        return result
