
from dataclasses import dataclass, field


@dataclass
class SimulationMetrics:
    """Collect cumulative, per-turn and evolutionary statistics."""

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

    cooperation_interactions: int = 0
    cooperation_decisions: int = 0
    defection_decisions: int = 0
    cooperation_atp_balance: float = 0.0

    # Evolutionary phenotype tracking
    initial_traits: dict = None
    final_traits: dict = None

    nutritional_strategy_changes: int = 0
    phenotype_changes: int = 0

    trait_transition_counts: dict = field(default_factory=dict)
    nutritional_strategy_transitions: dict = field(default_factory=dict)
    phenotype_transitions: dict = field(default_factory=dict)

    final_atp: float = 0.0
    final_alive: bool = True
    death_reason: str = None
    final_location: tuple = None

    # Per-turn history
    history: list = field(default_factory=list)

    # --------------------------------------------------
    # PHENOTYPE REPRESENTATION
    # --------------------------------------------------

    @staticmethod
    def get_phenotype(bacterium):
        """Convert a bacterium's TraitSet into serializable values."""

        traits = bacterium.traits
        nutritional = traits.nutritional_strategy

        energy = nutritional.energy_source.value
        carbon = nutritional.carbon_source.value
        donor = nutritional.electron_donor.value
        respiration = traits.respiration_strategy.value
        movement = traits.movement_strategy.value

        nutritional_strategy = (
            f"{energy}+{carbon}+{donor}"
        )

        complete_phenotype = (
            f"{nutritional_strategy}+{respiration}+{movement}"
        )

        return {
            "energy_source": energy,
            "carbon_source": carbon,
            "electron_donor": donor,
            "respiration_strategy": respiration,
            "movement_strategy": movement,
            "nutritional_strategy": nutritional_strategy,
            "nutritional_strategy_short": nutritional.short_name,
            "complete_phenotype": complete_phenotype,
        }

    # --------------------------------------------------
    # INITIAL STATE
    # --------------------------------------------------

    def record_initial_state(self, bacterium):
        """Capture the original phenotype before evolution begins."""

        phenotype = self.get_phenotype(bacterium)

        self.initial_traits = phenotype.copy()
        self.final_traits = phenotype.copy()

    # --------------------------------------------------
    # ATP
    # --------------------------------------------------

    def record_turn(self):
        self.turns_survived += 1

    def record_atp_change(self, actual_change):

        if actual_change > 0:
            self.atp_gained += actual_change

        elif actual_change < 0:
            self.atp_consumed += abs(actual_change)

    # --------------------------------------------------
    # MOVEMENT
    # --------------------------------------------------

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

    # --------------------------------------------------
    # MUTATION
    # --------------------------------------------------

    def record_mutation(self, mutation_event=None):

        self.mutations += 1

        if mutation_event is None:
            return

        self.mutation_categories_selected += len(
            getattr(mutation_event, "affected_categories", [])
        )

        self.actual_trait_changes += len(
            getattr(mutation_event, "changed_categories", [])
        )

    # --------------------------------------------------
    # TRANSITION COUNTER
    # --------------------------------------------------

    @staticmethod
    def _record_transition(counter, old_value, new_value):

        if old_value == new_value:
            return

        transition = f"{old_value} -> {new_value}"

        counter[transition] = (
            counter.get(transition, 0) + 1
        )

    # --------------------------------------------------
    # TRAIT TRANSITIONS
    # --------------------------------------------------

    def _compare_phenotypes(self, previous, current):
        """Compare consecutive snapshots without double-counting."""

        if previous is None:
            return []

        changed_categories = []

        trait_categories = (
            "energy_source",
            "carbon_source",
            "electron_donor",
            "respiration_strategy",
            "movement_strategy",
        )

        for category in trait_categories:

            old_value = previous[category]
            new_value = current[category]

            if old_value == new_value:
                continue

            changed_categories.append(category)

            self.trait_transition_counts[category] = (
                self.trait_transition_counts.get(category, 0) + 1
            )

        # Count the complete nutritional strategy transition once,
        # regardless of how many nutritional categories changed.

        old_nutritional = previous["nutritional_strategy"]
        new_nutritional = current["nutritional_strategy"]

        if old_nutritional != new_nutritional:

            self.nutritional_strategy_changes += 1

            self._record_transition(
                self.nutritional_strategy_transitions,
                old_nutritional,
                new_nutritional,
            )

        # Count the complete phenotype transition once.

        old_phenotype = previous["complete_phenotype"]
        new_phenotype = current["complete_phenotype"]

        if old_phenotype != new_phenotype:

            self.phenotype_changes += 1

            self._record_transition(
                self.phenotype_transitions,
                old_phenotype,
                new_phenotype,
            )

        return changed_categories

    # --------------------------------------------------
    # COOPERATION
    # --------------------------------------------------

    def record_cooperation(self, event):

        if self.bacterium_id == event.bacterium_a_id:

            decision = event.decision_a
            payoff = event.payoff_a
            partner_id = event.bacterium_b_id

        elif self.bacterium_id == event.bacterium_b_id:

            decision = event.decision_b
            payoff = event.payoff_b
            partner_id = event.bacterium_a_id

        else:
            raise ValueError(
                "Cooperation event does not involve this bacterium."
            )

        self.cooperation_interactions += 1

        if decision == "COOPERATE":
            self.cooperation_decisions += 1

        elif decision == "DEFECT":
            self.defection_decisions += 1

        self.record_atp_change(payoff)
        self.cooperation_atp_balance += payoff

        # Update the existing observation for this turn.

        for observation in reversed(self.history):

            if observation["turn"] == event.turn:

                observation["cooperation_interactions"] = (
                    observation.get("cooperation_interactions", 0) + 1
                )

                observation["cooperation_events"].append({
                    "partner_id": partner_id,
                    "decision": decision,
                    "payoff": payoff,
                    "outcome": event.outcome,
                })

                observation["cooperation_atp_change"] = (
                    observation.get("cooperation_atp_change", 0.0)
                    + payoff
                )

                observation["atp_end"] += payoff

                observation["atp_change"] = (
                    observation["atp_end"] - observation["atp_start"]
                )

                break

    # --------------------------------------------------
    # TURN OBSERVATION
    # --------------------------------------------------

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
            str(key.value if hasattr(key, "value") else key): float(value)
            for key, value in fitness.items()
        }

        current_phenotype = self.get_phenotype(bacterium)

        previous_phenotype = (
            self.history[-1]["phenotype"]
            if self.history
            else self.initial_traits
        )

        changed_categories = self._compare_phenotypes(
            previous_phenotype,
            current_phenotype,
        )

        self.final_traits = current_phenotype.copy()

        self.history.append({
            "turn": turn,
            "bacterium_id": self.bacterium_id,

            "atp_start": atp_start,
            "atp_end": bacterium.atp,

            "environment": environment,
            "environmental_fitness": fitness,

            "environmental_atp_change": environmental_atp_change,
            "movement_atp_cost": movement_atp_cost,

            "cooperation_interactions": 0,
            "cooperation_atp_change": 0.0,
            "cooperation_events": [],

            "atp_change": bacterium.atp - atp_start,

            "moved": moved,
            "environment_transitions": environment_transitions,

            "mutations": mutation_count,
            "actual_trait_changes": actual_trait_changes,

            "phenotype": current_phenotype,
            "trait_changes_this_turn": changed_categories,

            "alive": bacterium.alive,
            "death_reason": bacterium.death_reason,
            "location": bacterium.location,
        })

    # --------------------------------------------------
    # FINAL STATE
    # --------------------------------------------------

    def update_final_state(self, bacterium):

        self.final_atp = bacterium.atp
        self.final_alive = bacterium.alive
        self.death_reason = bacterium.death_reason
        self.final_location = bacterium.location

        self.final_traits = self.get_phenotype(bacterium)

        if self.history:

            self.history[-1]["alive"] = bacterium.alive
            self.history[-1]["death_reason"] = bacterium.death_reason
            self.history[-1]["location"] = bacterium.location

    # --------------------------------------------------
    # SERIALIZATION
    # --------------------------------------------------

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
            "mutation_categories_selected": self.mutation_categories_selected,
            "actual_trait_changes": self.actual_trait_changes,

            "cooperation_interactions": self.cooperation_interactions,
            "cooperation_decisions": self.cooperation_decisions,
            "defection_decisions": self.defection_decisions,
            "cooperation_atp_balance": self.cooperation_atp_balance,

            "initial_traits": self.initial_traits,
            "final_traits": self.final_traits,

            "nutritional_strategy_changes": self.nutritional_strategy_changes,
            "phenotype_changes": self.phenotype_changes,

            "trait_transition_counts": self.trait_transition_counts,
            "nutritional_strategy_transitions": (
                self.nutritional_strategy_transitions
            ),
            "phenotype_transitions": self.phenotype_transitions,

            "final_alive": self.final_alive,
            "death_reason": self.death_reason,
            "final_location": self.final_location,

            "history": self.history,
        }
