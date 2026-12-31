
import random


class CooperationHandler:
    """Handles player decisions and presentation of cooperation events."""

    def __init__(self, config, seed=None):

        self.config = config
        self.random = random.Random(seed)

        self.cooperation_probability = float(
            config["cooperation_probability"]
        )

    # --------------------------------------------------
    # PLAYER DECISIONS
    # --------------------------------------------------

    def choose_decision(self, player):

        player_type = getattr(
            player.controller,
            "player_type",
            "bot",
        )

        if player_type == "human":
            return self._ask_human(player)

        return self._choose_bot_decision()

    @staticmethod
    def _ask_human(player):

        print(
            f"\n========== {player.name}: COOPERATION =========="
        )

        while True:

            print("1. Cooperate")
            print("2. Defect")

            choice = input(
                "Choose your decision: "
            ).strip()

            if choice == "1":
                return "COOPERATE"

            if choice == "2":
                return "DEFECT"

            print("Enter 1 or 2.")

    def _choose_bot_decision(self):

        if (
            self.random.random()
            < self.cooperation_probability
        ):
            return "COOPERATE"

        return "DEFECT"

    # --------------------------------------------------
    # EVENT DISPLAY
    # --------------------------------------------------

    @staticmethod
    def display_event(event, players):

        player_names = {
            player.bacterium.bacterium_id: player.name
            for player in players
        }

        name_a = player_names.get(
            event.bacterium_a_id,
            event.bacterium_a_id,
        )

        name_b = player_names.get(
            event.bacterium_b_id,
            event.bacterium_b_id,
        )

        print("\n========== COOPERATION EVENT ==========")

        print(f"{name_a}: {event.decision_a}")
        print(f"{name_b}: {event.decision_b}")

        print(f"Outcome: {event.outcome}")

        print(
            f"{name_a}: "
            f"{event.atp_before_a:.2f} -> "
            f"{event.atp_after_a:.2f} ATP "
            f"(change: {event.payoff_a:+.2f})"
        )

        print(
            f"{name_b}: "
            f"{event.atp_before_b:.2f} -> "
            f"{event.atp_after_b:.2f} ATP "
            f"(change: {event.payoff_b:+.2f})"
        )

        if event.atp_after_a == 0:
            print(f"{name_a} was eliminated.")

        if event.atp_after_b == 0:
            print(f"{name_b} was eliminated.")

    # --------------------------------------------------
    # HISTORY RECORDING
    # --------------------------------------------------

    @staticmethod
    def record_event(history, event, players):

        player_lookup = {
            player.bacterium.bacterium_id: player
            for player in players
        }

        participants = [
            (
                event.bacterium_a_id,
                event.decision_a,
                event.atp_before_a,
                event.atp_after_a,
                event.contribution_a,
                event.benefit_a,
                event.payoff_a,
            ),
            (
                event.bacterium_b_id,
                event.decision_b,
                event.atp_before_b,
                event.atp_after_b,
                event.contribution_b,
                event.benefit_b,
                event.payoff_b,
            ),
        ]

        for (
            bacterium_id,
            decision,
            atp_before,
            atp_after,
            contribution,
            benefit,
            payoff,
        ) in participants:

            player = player_lookup.get(bacterium_id)

            if player is None:
                continue

            history.record(
                turn=event.turn,
                player_id=player.player_id,
                bacterium_id=bacterium_id,
                event_type="cooperation",
                data={
                    "partner_bacterium_id": (
                        event.bacterium_b_id
                        if bacterium_id == event.bacterium_a_id
                        else event.bacterium_a_id
                    ),
                    "decision": decision,
                    "outcome": event.outcome,
                    "atp_before": atp_before,
                    "atp_after": atp_after,
                    "contribution": contribution,
                    "benefit_received": benefit,
                    "atp_change": payoff,
                },
            )

    # --------------------------------------------------
    # COMPLETE COOPERATION PHASE
    # --------------------------------------------------

    def run(
        self,
        cooperation_engine,
        players,
        board,
        turn,
        history,
    ):

        events = cooperation_engine.run(
            players=players,
            board=board,
            turn=turn,
            decision_provider=self.choose_decision,
        )

        for event in events:

            self.display_event(
                event,
                players,
            )

            self.record_event(
                history,
                event,
                players,
            )

        return events
