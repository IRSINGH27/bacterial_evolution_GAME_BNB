
class GameDisplay:

    # --------------------------------------------------
    # TRAITS
    # --------------------------------------------------

    @staticmethod
    def display_traits(bacterium):

        traits = bacterium.traits
        nutrition = traits.nutritional_strategy

        print("\nBacterium Traits:")
        print(f"  Energy source: {nutrition.energy_source.value}")
        print(f"  Carbon source: {nutrition.carbon_source.value}")
        print(f"  Electron donor: {nutrition.electron_donor.value}")
        print(f"  Respiration: {traits.respiration_strategy.value}")
        print(f"  Movement: {traits.movement_strategy.value}")

    # --------------------------------------------------
    # LINEAGE
    # --------------------------------------------------

    @staticmethod
    def display_lineage(lineage):

        print("\nLineage Information:")
        print(f"  Lineage: {lineage.name}")
        print(f"  Lineage ID: {lineage.lineage_id}")
        print(
            "  Recorded mutation events: "
            f"{lineage.total_mutation_events}"
        )

    # --------------------------------------------------
    # BOARD
    # --------------------------------------------------

    @staticmethod
    def render_board(renderer, board, players):

        if renderer is None:
            return

        bacteria = [
            player.bacterium
            for player in players
        ]

        renderer.render(board, bacteria)

    # --------------------------------------------------
    # PLAYER INFORMATION
    # --------------------------------------------------

    @classmethod
    def display_player(cls, player):

        bacterium = player.bacterium

        print(f"\n{'=' * 45}")
        print(f"Player: {player.name}")
        print(f"Player ID: {player.player_id}")
        print(f"Status: {'Alive' if player.alive else 'Dead'}")
        print(f"ATP: {bacterium.atp:.2f}")
        print(f"Generation: {bacterium.generation}")
        print(f"Location: {bacterium.location}")

        cls.display_traits(bacterium)
        cls.display_lineage(player.lineage)

    # --------------------------------------------------
    # ALL PLAYERS
    # --------------------------------------------------

    @classmethod
    def display_all_players(cls, players):

        print("\n========== PLAYER STATUS ==========")

        for player in players:
            cls.display_player(player)

        print("=" * 45)

    # --------------------------------------------------
    # GAME SUMMARY
    # --------------------------------------------------

    @staticmethod
    def display_game_summary(players, round_number):

        living = [
            player for player in players
            if player.alive
        ]

        dead = [
            player for player in players
            if not player.alive
        ]

        print("\n========== GAME SUMMARY ==========")
        print(f"Rounds completed: {round_number}")
        print(f"Total players: {len(players)}")
        print(f"Surviving players: {len(living)}")
        print(f"Eliminated players: {len(dead)}")

        if len(living) == 1:
            print(f"\nWinner: {living[0].name}")

        elif len(living) == 0:
            print("\nNo surviving players.")

        else:
            print("\nSurviving players:")

            for player in living:
                print(
                    f"  {player.name} - "
                    f"ATP: {player.bacterium.atp:.2f}"
                )

        print("=" * 36)
