
import json
from collections import defaultdict
from utils.save_manager import SaveManager


class GameReplay:

    def __init__(self):
        self.save_manager = SaveManager()
        self.save_data = None
        self.metadata = None
        self.game_data = None
        self.events = []
        self.board = {}
        self.players = []

    # --------------------------------------------------
    # SAVE SELECTION
    # --------------------------------------------------

    def select_save(self):

        saves = self.save_manager.list_saves()

        if not saves:
            print("\nNo saved games found.")
            return None

        while True:

            print("\n========== SAVED GAMES ==========")

            for index, save in enumerate(saves, start=1):
                print(
                    f"{index}. {save['slot_name']} "
                    f"| Saved: {save['saved_at']} "
                    f"| Players: {save['player_count']}"
                )

            print("0. Back")

            selection = input("\nSelect a save to replay: ").strip()

            if selection == "0":
                return None

            try:
                index = int(selection) - 1

                if index < 0 or index >= len(saves):
                    raise ValueError

                return saves[index]["slot_name"]

            except ValueError:
                print("\nInvalid selection.")

    # --------------------------------------------------
    # LOAD SAVE
    # --------------------------------------------------

    def load_save(self, slot_name):

        self.save_data = self.save_manager.load_game(slot_name)

        self.metadata = self.save_data["metadata"]
        self.game_data = self.save_data["game_data"]

        history = self.game_data.get("history", {})
        self.events = history.get("events", [])

        self.board = {
            tuple(tile["coordinate"]): tile
            for tile in self.game_data.get("board", [])
        }

        self.players = self.game_data.get("players", [])

        self.events.sort(key=lambda event: event["event_id"])

        print(f"\nLoaded replay: {slot_name}")

    # --------------------------------------------------
    # GENERAL HELPERS
    # --------------------------------------------------

    @staticmethod
    def print_separator():
        print("-" * 65)

    @staticmethod
    def format_coordinate(coordinate):
        if coordinate is None:
            return "Unknown"

        return f"({coordinate[0]}, {coordinate[1]})"

    def get_player_name(self, player_id):

        for player in self.players:
            if player.get("player_id") == player_id:
                return player.get("name", player_id)

        return player_id or "Unknown"

    def get_environment(self, coordinate):

        tile = self.board.get(tuple(coordinate))

        if tile is None:
            return "Unknown"

        return tile.get("environment", "Unknown")

    # --------------------------------------------------
    # GAME SUMMARY
    # --------------------------------------------------

    def show_summary(self):

        config = self.game_data.get("game_config", {})
        game_config = config.get("game", {})

        print("\n========== GAME SUMMARY ==========")

        print(f"Save slot: {self.metadata.get('slot_name')}")
        print(f"Saved at: {self.metadata.get('saved_at')}")
        print(f"Schema version: {self.game_data.get('schema_version')}")
        print(f"Mode: {config.get('mode', 'Unknown')}")
        print(f"Players: {game_config.get('player_count', len(self.players))}")
        print(f"Map size: {game_config.get('map_size', 'Unknown')}")
        print(f"Seed: {game_config.get('seed', 'Unknown')}")
        print(f"Current round: {self.game_data.get('round', 'Unknown')}")
        print(f"Recorded events: {len(self.events)}")

        self.print_separator()

        print("\n========== FINAL PLAYER STATES ==========")

        for player in self.players:

            bacterium = player.get("bacterium", {})
            controller = player.get("controller", {})

            print(f"\n{player.get('name', 'Unknown')} "
                  f"({player.get('player_id', 'Unknown')})")

            print(f"  Bacterium: {bacterium.get('name', 'Unknown')}")
            print(f"  ID: {bacterium.get('bacterium_id', 'Unknown')}")
            print(f"  ATP: {bacterium.get('atp', 'Unknown')}")
            print(f"  Location: {self.format_coordinate(bacterium.get('location'))}")
            print(f"  Alive: {bacterium.get('alive', 'Unknown')}")
            print(f"  Generation: {bacterium.get('generation', 'Unknown')}")
            print(f"  Controller: {controller.get('player_type', 'Unknown')}")

            traits = bacterium.get("traits", {})

            print("  Traits:")

            for category, trait in traits.items():
                print(f"    {category}: {trait}")

    # --------------------------------------------------
    # EVENT STATISTICS
    # --------------------------------------------------

    def show_event_statistics(self):

        print("\n========== EVENT STATISTICS ==========")

        counts = defaultdict(int)

        for event in self.events:
            counts[event.get("event_type", "unknown")] += 1

        if not counts:
            print("No historical events recorded.")
            return

        for event_type, count in sorted(counts.items()):
            print(f"{event_type}: {count}")

    # --------------------------------------------------
    # CHRONOLOGICAL EVENT REPLAY
    # --------------------------------------------------

    def show_event(self, event):

        event_type = event.get("event_type")
        data = event.get("data", {})

        event_id = event.get("event_id")
        turn = event.get("turn")
        player_id = event.get("player_id")
        bacterium_id = event.get("bacterium_id")

        player_name = self.get_player_name(player_id)

        print(
            f"\nEvent #{event_id} | Turn {turn} | "
            f"{player_name} | {bacterium_id}"
        )

        if event_type == "atp_change":

            cause = data.get("cause", "Unknown")

            print(f"  ATP change: {cause}")
            print(f"  Before: {data.get('before')}")
            print(f"  Change: {data.get('change')}")
            print(f"  After: {data.get('after')}")

            if cause == "environment":

                print(f"  Environment: {data.get('environment')}")

                fitness = data.get("fitness", {})

                for category, value in fitness.items():
                    print(f"    {category}: {value}")

                print(f"  Total fitness: {data.get('total_fitness')}")
                print(f"  Multiplier: {data.get('multiplier')}")

            elif cause == "movement":

                print(
                    f"  Movement ATP spent: "
                    f"{data.get('movement_atp_spent')}"
                )

        elif event_type == "movement":

            start = data.get("start")
            end = data.get("end")

            print(f"  Strategy: {data.get('strategy')}")
            print(f"  Action: {data.get('action')}")
            print(f"  Start: {self.format_coordinate(start)}")
            print(f"  End: {self.format_coordinate(end)}")
            print(f"  Moved: {data.get('moved')}")

            steps = data.get("movement_steps", [])

            if steps:

                print("  Movement path:")

                for step in steps:

                    start = step.get("from")
                    end = step.get("to")

                    print(
                        f"    {self.format_coordinate(start)} "
                        f"--{step.get('direction')}--> "
                        f"{self.format_coordinate(end)}"
                    )

                    print(
                        f"      {step.get('from_environment')} "
                        f"-> {step.get('to_environment')}"
                    )

            else:
                print("  No successful movement steps.")

            for detail in data.get("details", []):
                print(f"  - {detail}")

        elif event_type == "environment_transition":

            print(f"  From: {data.get('from')}")
            print(f"  To: {data.get('to')}")
            print(
                f"  Location: "
                f"{self.format_coordinate(data.get('from_location'))} "
                f"-> "
                f"{self.format_coordinate(data.get('to_location'))}"
            )
            print(f"  Direction: {data.get('direction')}")

        elif event_type == "mutation":

            print(f"  Magnitude: {data.get('magnitude')}")
            print(f"  Affected categories: {data.get('affected_categories')}")
            print(f"  Actually changed: {data.get('changed_categories')}")
            print(f"  Actual trait changes: {data.get('actual_trait_changes')}")

            print("  Old traits:")

            for category, trait in data.get("old_traits", {}).items():
                print(f"    {category}: {trait}")

            print("  New traits:")

            for category, trait in data.get("new_traits", {}).items():
                print(f"    {category}: {trait}")

            for detail in data.get("details", []):
                print(f"  - {detail}")

        else:

            print(f"  Data: {json.dumps(data, indent=4)}")

    def replay_events(self):

        if not self.events:
            print("\nNo historical events available in this save.")
            return

        print("\n========== CHRONOLOGICAL REPLAY ==========")

        for event in self.events:
            self.show_event(event)

            self.print_separator()

            input("Press Enter for next event (or type q to stop): ") 

            # The prompt is intentionally handled before advancing.
            # The current event has already been displayed.

    # --------------------------------------------------
    # TURN-BY-TURN REPLAY
    # --------------------------------------------------

    def replay_by_turn(self):

        if not self.events:
            print("\nNo historical events available.")
            return

        turns = sorted(set(event["turn"] for event in self.events))

        print("\nAvailable turns:", ", ".join(map(str, turns)))

        selection = input("\nEnter turn number or 0 for all: ").strip()

        if selection == "0":

            selected_events = self.events

        else:

            try:
                selected_turn = int(selection)

            except ValueError:
                print("\nInvalid turn.")
                return

            selected_events = [
                event for event in self.events
                if event["turn"] == selected_turn
            ]

        if not selected_events:
            print("\nNo events found for that turn.")
            return

        print("\n========== TURN REPLAY ==========")

        for event in selected_events:
            self.show_event(event)
            self.print_separator()

    # --------------------------------------------------
    # ATP ANALYSIS
    # --------------------------------------------------

    def show_atp_analysis(self):

        print("\n========== ATP ANALYSIS ==========")

        totals = defaultdict(float)
        causes = defaultdict(lambda: defaultdict(float))

        for event in self.events:

            if event.get("event_type") != "atp_change":
                continue

            data = event.get("data", {})

            change = data.get("change", 0)
            cause = data.get("cause", "unknown")
            player_id = event.get("player_id", "Unknown")

            try:
                change = float(change)
            except (TypeError, ValueError):
                continue

            totals[player_id] += change
            causes[player_id][cause] += change

        if not totals:
            print("No ATP change events recorded.")
            return

        for player_id, total in sorted(totals.items()):

            print(f"\n{self.get_player_name(player_id)} ({player_id})")
            print(f"  Net recorded ATP change: {total:+.2f}")

            for cause, value in causes[player_id].items():
                print(f"  {cause}: {value:+.2f}")

    # --------------------------------------------------
    # MOVEMENT ANALYSIS
    # --------------------------------------------------

    def show_movement_analysis(self):

        print("\n========== MOVEMENT ANALYSIS ==========")

        movement_events = [
            event for event in self.events
            if event.get("event_type") == "movement"
        ]

        if not movement_events:
            print("No movement events recorded.")
            return

        for event in movement_events:

            data = event.get("data", {})

            print(
                f"\nTurn {event.get('turn')} | "
                f"{event.get('player_id')} | "
                f"{event.get('bacterium_id')}"
            )

            print(f"  Action: {data.get('action')}")
            print(f"  Moved: {data.get('moved')}")

            steps = data.get("movement_steps", [])

            for step in steps:

                print(
                    f"  {self.format_coordinate(step.get('from'))} "
                    f"--{step.get('direction')}--> "
                    f"{self.format_coordinate(step.get('to'))}"
                )

    # --------------------------------------------------
    # MUTATION ANALYSIS
    # --------------------------------------------------

    def show_mutation_analysis(self):

        print("\n========== MUTATION ANALYSIS ==========")

        mutations = [
            event for event in self.events
            if event.get("event_type") == "mutation"
        ]

        if not mutations:
            print("No mutation events recorded.")
            return

        for event in mutations:

            data = event.get("data", {})

            print(
                f"\nTurn {event.get('turn')} | "
                f"{event.get('player_id')} | "
                f"{event.get('bacterium_id')}"
            )

            print(f"  Magnitude: {data.get('magnitude')}")
            print(f"  Affected: {data.get('affected_categories')}")
            print(f"  Changed: {data.get('changed_categories')}")
            print(f"  Actual changes: {data.get('actual_trait_changes')}")

            for detail in data.get("details", []):
                print(f"  - {detail}")

    # --------------------------------------------------
    # REPLAY MENU
    # --------------------------------------------------

    def display_menu(self):

        while True:

            print("\n========== GAME REPLAY ==========")
            print("1. Game summary")
            print("2. Event statistics")
            print("3. Chronological replay")
            print("4. Replay by turn")
            print("5. ATP analysis")
            print("6. Movement analysis")
            print("7. Mutation analysis")
            print("0. Back")

            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                self.show_summary()

            elif choice == "2":
                self.show_event_statistics()

            elif choice == "3":
                self.replay_events()

            elif choice == "4":
                self.replay_by_turn()

            elif choice == "5":
                self.show_atp_analysis()

            elif choice == "6":
                self.show_movement_analysis()

            elif choice == "7":
                self.show_mutation_analysis()

            elif choice == "0":
                return

            else:
                print("\nInvalid selection.")

    # --------------------------------------------------
    # RUN
    # --------------------------------------------------

    def run(self):

        print("\n========== BACTERIAL EVOLUTION REPLAY ==========")

        slot_name = self.select_save()

        if slot_name is None:
            return

        try:
            self.load_save(slot_name)

        except (ValueError, FileNotFoundError, OSError) as error:
            print(f"\nCould not load save: {error}")
            return

        self.display_menu()


if __name__ == "__main__":

    replay = GameReplay()
    replay.run()
