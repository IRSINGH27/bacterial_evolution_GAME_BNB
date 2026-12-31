
from dataclasses import dataclass
from itertools import combinations
import random


@dataclass
class CooperationEvent:
    turn: int
    bacterium_a_id: str
    bacterium_b_id: str
    location_a: tuple
    location_b: tuple
    decision_a: str
    decision_b: str
    atp_before_a: float
    atp_before_b: float
    contribution_a: float
    contribution_b: float
    benefit_a: float
    benefit_b: float
    payoff_a: float
    payoff_b: float
    atp_after_a: float
    atp_after_b: float
    outcome: str


class CooperationEngine:
    """
    Two-player donation game.

    A cooperator contributes a fraction of its ATP.
    The contribution is paid as a cost and multiplied
    by the benefit-cost ratio for the partner.

    Payoff matrix for equal contribution amounts:

        C,C: (b-c, b-c)
        C,D: (-c, b)
        D,C: (b, -c)
        D,D: (0, 0)

    Decisions can be supplied by an external callback.
    Without a callback, decisions are random.
    """

    COOPERATE = "COOPERATE"
    DEFECT = "DEFECT"

    def __init__(
        self,
        config,
        seed=None,
        necrosis_engine=None,
    ):

        if not isinstance(config, dict):
            raise ValueError(
                "Cooperation configuration must be a dictionary."
            )

        self.config = config.copy()

        self.enabled = config["enabled"]

        self.interaction_probability = float(
            config["interaction_probability"]
        )

        self.cooperation_probability = float(
            config["cooperation_probability"]
        )

        self.max_contribution_fraction = float(
            config["max_contribution_fraction"]
        )

        self.benefit_cost_ratio = float(
            config["benefit_cost_ratio"]
        )

        self.max_interactions_per_bacterium = (
            config["max_interactions_per_bacterium_per_round"]
        )

        self.random = random.Random(seed)

        self.necrosis_engine = necrosis_engine

        self._validate_config()

    # --------------------------------------------------
    # VALIDATION
    # --------------------------------------------------

    def _validate_config(self):

        if not isinstance(self.enabled, bool):
            raise ValueError(
                "Cooperation enabled must be a boolean."
            )

        if not 0 <= self.interaction_probability <= 1:
            raise ValueError(
                "Interaction probability must be between 0 and 1."
            )

        if not 0 <= self.cooperation_probability <= 1:
            raise ValueError(
                "Cooperation probability must be between 0 and 1."
            )

        if not 0 < self.max_contribution_fraction <= 0.5:
            raise ValueError(
                "Maximum contribution fraction must be "
                "greater than 0 and at most 0.5."
            )

        if self.benefit_cost_ratio <= 1:
            raise ValueError(
                "Benefit-cost ratio must be greater than 1 "
                "for a Prisoner's Dilemma donation game."
            )

        if (
            not isinstance(
                self.max_interactions_per_bacterium,
                int,
            )
            or isinstance(
                self.max_interactions_per_bacterium,
                bool,
            )
            or self.max_interactions_per_bacterium < 1
        ):
            raise ValueError(
                "Maximum interactions per bacterium must "
                "be a positive integer."
            )

    # --------------------------------------------------
    # DECISIONS
    # --------------------------------------------------

    def _choose_decision(
        self,
        player,
        decision_provider=None,
    ):

        if decision_provider is not None:

            decision = decision_provider(player)

            if not isinstance(decision, str):
                raise ValueError(
                    "Cooperation decision must be a string."
                )

            decision = decision.strip().upper()

            if decision not in (
                self.COOPERATE,
                self.DEFECT,
            ):
                raise ValueError(
                    f"Invalid cooperation decision: {decision}"
                )

            return decision

        if self.random.random() < self.cooperation_probability:
            return self.COOPERATE

        return self.DEFECT

    # --------------------------------------------------
    # PROXIMITY
    # --------------------------------------------------

    @staticmethod
    def _are_neighbours(
        bacterium_a,
        bacterium_b,
        board,
    ):

        location_a = bacterium_a.location
        location_b = bacterium_b.location

        if location_a == location_b:
            return True

        tile_a = board.get_tile(location_a)

        if tile_a is None:
            return False

        return location_b in tile_a.neighbours.values()

    # --------------------------------------------------
    # PAYOFF CALCULATION
    # --------------------------------------------------

    def _calculate_payoffs(
        self,
        decision_a,
        decision_b,
        atp_a,
        atp_b,
    ):

        contribution_a = 0.0
        contribution_b = 0.0

        if decision_a == self.COOPERATE:

            contribution_a = (
                atp_a * self.max_contribution_fraction
            )

        if decision_b == self.COOPERATE:

            contribution_b = (
                atp_b * self.max_contribution_fraction
            )

        benefit_a = (
            contribution_b * self.benefit_cost_ratio
        )

        benefit_b = (
            contribution_a * self.benefit_cost_ratio
        )

        payoff_a = benefit_a - contribution_a
        payoff_b = benefit_b - contribution_b

        return {
            "contribution_a": contribution_a,
            "contribution_b": contribution_b,
            "benefit_a": benefit_a,
            "benefit_b": benefit_b,
            "payoff_a": payoff_a,
            "payoff_b": payoff_b,
        }

    # --------------------------------------------------
    # INTERACTION
    # --------------------------------------------------

    def _interact(
        self,
        player_a,
        player_b,
        turn,
        decision_provider=None,
    ):

        bacterium_a = player_a.bacterium
        bacterium_b = player_b.bacterium

        atp_before_a = bacterium_a.atp
        atp_before_b = bacterium_b.atp

        decision_a = self._choose_decision(
            player_a,
            decision_provider,
        )

        decision_b = self._choose_decision(
            player_b,
            decision_provider,
        )

        payoff = self._calculate_payoffs(
            decision_a,
            decision_b,
            atp_before_a,
            atp_before_b,
        )

        # Calculate both payoffs before applying either.

        bacterium_a.adjust_atp(
            payoff["payoff_a"]
        )

        bacterium_b.adjust_atp(
            payoff["payoff_b"]
        )

        # Apply necrosis after both ATP changes.

        if self.necrosis_engine is not None:

            self.necrosis_engine.evaluate(
                bacterium_a
            )

            self.necrosis_engine.evaluate(
                bacterium_b
            )

        if (
            decision_a == self.COOPERATE
            and decision_b == self.COOPERATE
        ):

            outcome = "MUTUAL_COOPERATION"

        elif (
            decision_a == self.DEFECT
            and decision_b == self.DEFECT
        ):

            outcome = "MUTUAL_DEFECTION"

        else:

            outcome = "UNILATERAL_COOPERATION"

        return CooperationEvent(
            turn=turn,

            bacterium_a_id=bacterium_a.bacterium_id,
            bacterium_b_id=bacterium_b.bacterium_id,

            location_a=tuple(bacterium_a.location),
            location_b=tuple(bacterium_b.location),

            decision_a=decision_a,
            decision_b=decision_b,

            atp_before_a=atp_before_a,
            atp_before_b=atp_before_b,

            contribution_a=payoff["contribution_a"],
            contribution_b=payoff["contribution_b"],

            benefit_a=payoff["benefit_a"],
            benefit_b=payoff["benefit_b"],

            payoff_a=payoff["payoff_a"],
            payoff_b=payoff["payoff_b"],

            # These reflect actual ATP after necrosis checks.
            atp_after_a=bacterium_a.atp,
            atp_after_b=bacterium_b.atp,

            outcome=outcome,
        )

    # --------------------------------------------------
    # RUN COOPERATION PHASE
    # --------------------------------------------------

    def run(
        self,
        players,
        board,
        turn,
        decision_provider=None,
    ):

        if not self.enabled:
            return []

        living_players = [
            player
            for player in players
            if player.alive
        ]

        candidate_pairs = []

        for player_a, player_b in combinations(
            living_players,
            2,
        ):

            if self._are_neighbours(
                player_a.bacterium,
                player_b.bacterium,
                board,
            ):

                candidate_pairs.append(
                    (player_a, player_b)
                )

        self.random.shuffle(candidate_pairs)

        interaction_counts = {
            player.player_id: 0
            for player in living_players
        }

        events = []

        for player_a, player_b in candidate_pairs:

            if not player_a.alive or not player_b.alive:
                continue

            if (
                interaction_counts[player_a.player_id]
                >= self.max_interactions_per_bacterium
            ):
                continue

            if (
                interaction_counts[player_b.player_id]
                >= self.max_interactions_per_bacterium
            ):
                continue

            if (
                self.random.random()
                >= self.interaction_probability
            ):
                continue

            event = self._interact(
                player_a=player_a,
                player_b=player_b,
                turn=turn,
                decision_provider=decision_provider,
            )

            events.append(event)

            interaction_counts[player_a.player_id] += 1
            interaction_counts[player_b.player_id] += 1

        return events
