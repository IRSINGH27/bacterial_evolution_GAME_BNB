from dataclasses import dataclass


@dataclass
class SimulationMetrics:
    """Collect performance, survival and evolutionary metrics."""

    bacterium_id: str
    initial_atp: float

    turns_survived: int = 0

    atp_gained: float = 0.0
    atp_consumed: float = 0.0

    movement_attempts: int = 0
    successful_moves: int = 0

    environment_transitions: int = 0

    mutations: int = 0
    mutation_categories_selected: int = 0
    actual_trait_changes: int = 0

    final_atp: float = 0.0
    final_alive: bool = True
    death_reason: str = None
    final_location: tuple = None

    def record_turn(self):
        self.turns_survived += 1

    def record_atp_change(self, actual_change):

        if actual_change > 0:
            self.atp_gained += actual_change

        elif actual_change < 0:
            self.atp_consumed += abs(actual_change)

    def record_movement(self, movement_event):

        self.movement_attempts += 1

        if movement_event.moved:
            self.successful_moves += 1

        self.atp_consumed += movement_event.atp_spent

        self.environment_transitions += len(
            movement_event.environment_transitions
        )

        for mutation_event in movement_event.mutation_results:

            self.record_mutation(mutation_event)

    def record_mutation(self, mutation_event=None):
        """
        Record one mutation event.

        If an event is supplied, also record how many
        categories were selected and how many traits
        actually changed.
        """

        self.mutations += 1

        if mutation_event is None:
            return

        self.mutation_categories_selected += len(
            getattr(
                mutation_event,
                "affected_categories",
                [],
            )
        )

        self.actual_trait_changes += len(
            getattr(
                mutation_event,
                "changed_categories",
                [],
            )
        )

    def update_final_state(self, bacterium):

        self.final_atp = bacterium.atp
        self.final_alive = bacterium.alive
        self.death_reason = bacterium.death_reason
        self.final_location = bacterium.location

    def to_dict(self):

        return {
            "bacterium_id": self.bacterium_id,
            "initial_atp": self.initial_atp,
            "final_atp": self.final_atp,
            "turns_survived": self.turns_survived,

            "atp_gained": self.atp_gained,
            "atp_consumed": self.atp_consumed,

            "movement_attempts": self.movement_attempts,
            "successful_moves": self.successful_moves,

            "environment_transitions": self.environment_transitions,

            "mutations": self.mutations,
            "mutation_categories_selected": (
                self.mutation_categories_selected
            ),
            "actual_trait_changes": self.actual_trait_changes,

            "final_alive": self.final_alive,
            "death_reason": self.death_reason,
            "final_location": self.final_location,
        }