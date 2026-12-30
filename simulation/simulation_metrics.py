
from dataclasses import dataclass, field


@dataclass
class SimulationMetrics:
    """Collect cumulative and per-turn bacterial statistics."""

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

    # Per-turn history
    history: list = field(default_factory=list)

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

    def record_observation(
        self,
        turn,
        atp_start,
        environment,
        environmental_fitness=None,
        environmental_atp_change=0.0,
        movement_atp_cost=0.0,
        moved=False,
        environment_transitions=0,
        mutation_count=0,
        actual_trait_changes=0,
        bacterium=None,
    ):
        """Record one bacterium's state and events during a turn."""

        if bacterium is None:
            raise ValueError(
                "A bacterium is required for turn observations."
            )

        if hasattr(environment, "value"):
            environment = environment.value

        fitness = environmental_fitness or {}

        fitness = {
            str(
                key.value if hasattr(key, "value") else key
            ): float(value)
            for key, value in fitness.items()
        }

        self.history.append({
            "turn": turn,
            "bacterium_id": self.bacterium_id,

            "atp_start": atp_start,
            "atp_end": bacterium.atp,

            "environment": environment,
            "environmental_fitness": fitness,

            "environmental_atp_change": environmental_atp_change,
            "movement_atp_cost": movement_atp_cost,

            "atp_change": bacterium.atp - atp_start,

            "moved": moved,
            "environment_transitions": environment_transitions,

            "mutations": mutation_count,
            "actual_trait_changes": actual_trait_changes,

            "alive": bacterium.alive,
            "death_reason": bacterium.death_reason,
            "location": bacterium.location,
        })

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

            "history": self.history,
        }
