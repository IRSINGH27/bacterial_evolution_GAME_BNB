
from game.game_turn import PlayerTurnProcessor
from game.game_display import GameDisplay
from game.turn_manager import TurnManager
from game.game_serialization import create_save_data
from interface.game_menu import GameMenu


class GameRunner:

    def __init__(self, session):

        self.session = session

        self.turn_processor = PlayerTurnProcessor(
            board=session.board,
            environmental_engine=session.environmental_engine,
            necrosis_engine=session.necrosis_engine,
            history=session.history,
        )

        self.turn_manager = TurnManager(
            players=session.players,
            board=session.board,
            cooperation_engine=session.cooperation_engine,
            cooperation_handler=session.cooperation_handler,
            history=session.history,
            necrosis_engine=session.necrosis_engine,
            renderer=session.renderer,
        )

        self.display = GameDisplay()
        self.menu = GameMenu()

    # --------------------------------------------------
    # GAME STATE
    # --------------------------------------------------

    def living_players(self):

        return [
            player
            for player in self.session.players
            if player.alive
        ]

    def game_is_over(self):

        return (
            len(self.living_players()) <= 1
            or self.session.round_number
            > self.session.game_config["game"]["max_turns"]
        )

    # --------------------------------------------------
    # SAVE GAME
    # --------------------------------------------------

    def save_game(self, save_name):

        save_data = create_save_data(
            game_config=self.session.game_config,
            round_number=self.session.round_number,
            current_player_index=self.session.current_player_index,
            board=self.session.board,
            players=self.session.players,
            history=self.session.history,
        )

        self.menu.save_manager.save_game(
            save_name,
            save_data,
        )

    # --------------------------------------------------
    # PLAYER TURN
    # --------------------------------------------------

    def process_current_player(self):

        player = self.session.players[
            self.session.current_player_index
        ]

        if player.alive:

            self.turn_processor.process_turn(
                player,
                self.session.round_number,
            )

        self.display.render_board(
            self.session.renderer,
            self.session.board,
            self.session.players,
        )

        self.display.display_all_players(
            self.session.players,
        )

    # --------------------------------------------------
    # ADVANCE GAME
    # --------------------------------------------------

    def advance_turn(self):

        (
            self.session.round_number,
            self.session.current_player_index,
        ) = self.turn_manager.advance_after_player(
            self.session.round_number,
            self.session.current_player_index,
        )

    # --------------------------------------------------
    # GAME LOOP
    # --------------------------------------------------

    def run(self):

        print("\n========== GAME STARTED ==========")

        while not self.game_is_over():

            self.process_current_player()

            self.advance_turn()

            if self.game_is_over():
                break

            action, save_name = self.menu.display()

            if action == "save_exit":

                self.save_game(save_name)

                print("\nExiting game.")

                return

        self.display.display_game_summary(
            self.session.players,
            self.session.round_number - 1,
        )
