
from dataclasses import dataclass, field


@dataclass
class SimulationMetrics:
    """Collect performance and survival metrics for one bacterium."""

    bacterium_id: str
    initial_atp: float

    turns_survived: int = 0

    atp_gained: float = 0.0
    atp_consumed: float = 0.0

    movement_attempts: int = 0
    successful_moves: int = 0

    environment_transitions: int = 0
    mutations: int = 0

    final_atp: float = 0.0
    final_alive: bool = True
    death_reason: str = None
    final_location: tuple = None

    def record_turn(self):
        """Record one completed turn for this bacterium."""

        self.turns_survived += 1

    def record_atp_change(self, actual_change):
        """Record an ATP gain or loss from an external game event."""

        if actual_change > 0:
            self.atp_gained += actual_change

        elif actual_change < 0:
            self.atp_consumed += abs(actual_change)

    def record_movement(self, movement_event):
        """Record movement information from MovementEvent."""

        self.movement_attempts += 1

        if movement_event.moved:
            self.successful_moves += 1

        self.atp_consumed += movement_event.atp_spent

        self.environment_transitions += len(
            movement_event.environment_transitions
        )

        self.mutations += len(
            movement_event.mutation_results
        )

    def record_mutation(self):
        """Record a mutation occurring outside a movement event."""

        self.mutations += 1

    def update_final_state(self, bacterium):
        """Capture the bacterium's final state."""

        self.final_atp = bacterium.atp
        self.final_alive = bacterium.alive
        self.death_reason = bacterium.death_reason
        self.final_location = bacterium.location

    def to_dict(self):
        """Return metrics in a serializable dictionary."""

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
            "final_alive": self.final_alive,
            "death_reason": self.death_reason,
            "final_location": self.final_location,
        }
