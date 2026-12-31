
from game.history_recorder import record_death_if_needed


class TurnManager:
    """Coordinates player turns and end-of-round cooperation."""

    def __init__(
        self,
        players,
        board,
        cooperation_engine,
        cooperation_handler,
        history,
        necrosis_engine,
        renderer=None,
    ):

        self.players = players
        self.board = board

        self.cooperation_engine = cooperation_engine
        self.cooperation_handler = cooperation_handler

        self.history = history
        self.necrosis_engine = necrosis_engine
        self.renderer = renderer

    # --------------------------------------------------
    # TURN ADVANCEMENT
    # --------------------------------------------------

    @staticmethod
    def advance_turn(
        round_number,
        current_player_index,
        player_count,
    ):

        current_player_index += 1

        if current_player_index >= player_count:
            current_player_index = 0
            round_number += 1

        return round_number, current_player_index

    # --------------------------------------------------
    # COOPERATION PHASE
    # --------------------------------------------------

    def run_cooperation_phase(self, completed_round):

        living_players = [
            player
            for player in self.players
            if player.alive
        ]

        if not self.cooperation_engine.enabled:
            return []

        if len(living_players) < 2:
            return []

        print(
            f"\n========== ROUND {completed_round}: "
            "COOPERATION PHASE =========="
        )

        events = self.cooperation_handler.run(
            cooperation_engine=self.cooperation_engine,
            players=self.players,
            board=self.board,
            turn=completed_round,
            history=self.history,
        )

        # Record deaths resulting from cooperation.

        for player in self.players:

            if not player.alive:

                record_death_if_needed(
                    history=self.history,
                    player=player,
                    turn=completed_round,
                )

        if events:

            print(
                f"\nCooperation interactions: {len(events)}"
            )

        else:

            print(
                "No cooperation interactions occurred."
            )

        if self.renderer is not None:

            self.renderer.render(
                self.board,
                [
                    player.bacterium
                    for player in self.players
                ],
            )

        return events

    # --------------------------------------------------
    # COMPLETE PLAYER TURN AND ADVANCE
    # --------------------------------------------------

    def advance_after_player(
        self,
        round_number,
        current_player_index,
    ):

        completed_round = round_number

        next_round, next_player_index = self.advance_turn(
            round_number=round_number,
            current_player_index=current_player_index,
            player_count=len(self.players),
        )

        # A round is complete when advancement returns
        # the player index to zero.

        if next_round > completed_round:

            self.run_cooperation_phase(
                completed_round=completed_round,
            )

        return next_round, next_player_index
