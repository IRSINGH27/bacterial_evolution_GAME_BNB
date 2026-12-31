
import json
from collections import defaultdict

from utils.save_manager import SaveManager


class LineageVisualizer:

    def __init__(self):
        self.save_manager = SaveManager()
        self.save_data = None
        self.game_data = None
        self.players = []
        self.organisms = {}
        self.children = defaultdict(list)
        self.mutations = defaultdict(list)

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

            selection = input("\nSelect a save: ").strip()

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
        self.game_data = self.save_data["game_data"]
        self.players = self.game_data.get("players", [])

        self.organisms = {}
        self.children = defaultdict(list)
        self.mutations = defaultdict(list)

        for player in self.players:

            bacterium = player.get("bacterium", {})
            lineage = player.get("lineage", {})

            bacterium_id = bacterium.get("bacterium_id")

            if not bacterium_id:
                continue

            self.organisms[bacterium_id] = {
                "bacterium_id": bacterium_id,
                "name": bacterium.get("name", bacterium_id),
                "parent_id": bacterium.get("parent_id"),
                "generation": bacterium.get("generation", 0),
                "created_turn": bacterium.get("created_turn", 0),
                "alive": bacterium.get("alive", True),
                "traits": bacterium.get("traits", {}),
                "lineage": lineage.get("name", "Unknown"),
            }

            for mutation in lineage.get("mutation_history", []):

                self.mutations[bacterium_id].append(mutation)

        # Build parent-child relationships.

        for bacterium_id, organism in self.organisms.items():

            parent_id = organism["parent_id"]

            if parent_id:
                self.children[parent_id].append(bacterium_id)

        # Load mutation events from game history.
        # Avoid duplicates already stored in lineage history.

        history = self.game_data.get("history", {})

        for event in history.get("events", []):

            if event.get("event_type") != "mutation":
                continue

            bacterium_id = event.get("bacterium_id")

            if bacterium_id not in self.organisms:
                continue

            data = event.get("data", {})

            already_recorded = any(
                mutation.get("turn") == event.get("turn")
                and mutation.get("old_traits") == data.get("old_traits")
                and mutation.get("new_traits") == data.get("new_traits")
                for mutation in self.mutations[bacterium_id]
            )

            if not already_recorded:

                self.mutations[bacterium_id].append({
                    "turn": event.get("turn"),
                    "magnitude": data.get("magnitude"),
                    "affected_categories": data.get(
                        "affected_categories", []
                    ),
                    "changed_categories": data.get(
                        "changed_categories", []
                    ),
                    "details": data.get("details", []),
                    "old_traits": data.get("old_traits", {}),
                    "new_traits": data.get("new_traits", {}),
                })

        # Sort children by generation and ID.

        for parent_id in self.children:

            self.children[parent_id].sort(
                key=lambda child_id: (
                    self.organisms[child_id]["generation"],
                    child_id
                )
            )

        # Sort mutation events chronologically.

        for bacterium_id in self.mutations:

            self.mutations[bacterium_id].sort(
                key=lambda mutation: mutation.get("turn", 0)
            )

        print(f"\nLoaded lineage data: {slot_name}")

    # --------------------------------------------------
    # MUTATION SUMMARY
    # --------------------------------------------------

    def get_mutation_summary(self, bacterium_id):

        mutations = self.mutations.get(bacterium_id, [])

        if not mutations:
            return []

        summaries = []

        for mutation in mutations:

            changed = mutation.get("changed_categories", [])
            affected = mutation.get("affected_categories", [])

            old_traits = mutation.get("old_traits", {})
            new_traits = mutation.get("new_traits", {})

            turn = mutation.get("turn", "?")

            if changed:
                marker = "[+]"
                categories = changed
            else:
                marker = "[~]"
                categories = affected

            if not categories:

                summaries.append(
                    f"{marker} Turn {turn}: "
                    "No trait change recorded"
                )

                continue

            for category in categories:

                old_value = old_traits.get(category, "Unknown")
                new_value = new_traits.get(category, "Unknown")

                summaries.append(
                    f"{marker} Turn {turn}: {category}: "
                    f"{old_value} -> {new_value}"
                )

        return summaries

    # --------------------------------------------------
    # TREE HELPERS
    # --------------------------------------------------

    def get_roots(self):

        roots = []

        for bacterium_id, organism in self.organisms.items():

            parent_id = organism["parent_id"]

            if not parent_id or parent_id not in self.organisms:
                roots.append(bacterium_id)

        return sorted(
            roots,
            key=lambda bacterium_id: (
                self.organisms[bacterium_id]["generation"],
                bacterium_id
            )
        )

    def print_organism(self, bacterium_id, prefix="", is_last=True):

        organism = self.organisms.get(bacterium_id)

        if organism is None:
            return

        connector = "└── " if is_last else "├── "

        status = "Alive" if organism["alive"] else "Dead"

        print(
            f"{prefix}{connector}"
            f"{organism['bacterium_id']} "
            f"(Generation {organism['generation']}, "
            f"Turn {organism['created_turn']}) "
            f"[{status}]"
        )

        mutation_prefix = prefix + (
            "    " if is_last else "│   "
        )

        # Display every recorded mutation.

        for summary in self.get_mutation_summary(bacterium_id):

            print(f"{mutation_prefix}  └─ {summary}")

        # Recursively display offspring.

        children = self.children.get(bacterium_id, [])

        for index, child_id in enumerate(children):

            self.print_organism(
                child_id,
                mutation_prefix,
                index == len(children) - 1
            )

    # --------------------------------------------------
    # LINEAGE TREE
    # --------------------------------------------------

    def show_lineage_tree(self):

        print("\n========== EVOLUTIONARY LINEAGE TREE ==========")

        if not self.organisms:
            print("No bacterium records found.")
            return

        roots = self.get_roots()

        if not roots:
            print("No identifiable lineage roots found.")
            return

        for root_id in roots:

            organism = self.organisms[root_id]

            if organism["parent_id"]:

                print(
                    f"\n[ANCESTOR NOT IN SAVE] "
                    f"{organism['parent_id']}"
                )

            print(
                f"\nFounder / Earliest known ancestor: "
                f"{root_id}"
            )

            print(
                f"Generation: {organism['generation']} "
                f"| Lineage: {organism['lineage']}"
            )

            self.print_organism(root_id)

        self.print_separator()

        print(
            f"Organisms represented: {len(self.organisms)}"
        )

        actual_mutations = sum(
            1
            for mutations in self.mutations.values()
            for mutation in mutations
            if mutation.get("changed_categories")
        )

        neutral_mutations = sum(
            1
            for mutations in self.mutations.values()
            for mutation in mutations
            if not mutation.get("changed_categories")
        )

        print(f"Actual mutation events: {actual_mutations}")
        print(f"Neutral mutation events: {neutral_mutations}")

    # --------------------------------------------------
    # ORGANISM DETAILS
    # --------------------------------------------------

    def show_organism_details(self):

        if not self.organisms:
            print("\nNo organisms available.")
            return

        while True:

            print("\n========== ORGANISM DETAILS ==========")

            organism_ids = sorted(self.organisms)

            for index, organism_id in enumerate(
                organism_ids, start=1
            ):
                print(f"{index}. {organism_id}")

            print("0. Back")

            selection = input("\nSelect organism: ").strip()

            if selection == "0":
                return

            try:
                organism_id = organism_ids[int(selection) - 1]

            except (ValueError, IndexError):
                print("\nInvalid selection.")
                continue

            organism = self.organisms[organism_id]

            print(f"\nOrganism: {organism_id}")
            print(f"Name: {organism['name']}")
            print(f"Parent: {organism['parent_id']}")
            print(f"Generation: {organism['generation']}")
            print(f"Created turn: {organism['created_turn']}")
            print(f"Alive: {organism['alive']}")
            print(f"Lineage: {organism['lineage']}")

            print("\nTraits:")

            for category, trait in organism["traits"].items():
                print(f"  {category}: {trait}")

            print("\nMutation history:")

            summaries = self.get_mutation_summary(organism_id)

            if not summaries:
                print("  No mutations recorded.")

            else:

                for summary in summaries:
                    print(f"  {summary}")

    # --------------------------------------------------
    # STATISTICS
    # --------------------------------------------------

    def show_statistics(self):

        print("\n========== LINEAGE STATISTICS ==========")

        generations = defaultdict(int)

        actual_mutations = 0
        neutral_mutations = 0

        for organism in self.organisms.values():
            generations[organism["generation"]] += 1

        for mutations in self.mutations.values():

            for mutation in mutations:

                if mutation.get("changed_categories"):
                    actual_mutations += 1
                else:
                    neutral_mutations += 1

        print(f"Organisms represented: {len(self.organisms)}")

        print("\nOrganisms per generation:")

        for generation, count in sorted(generations.items()):
            print(f"  Generation {generation}: {count}")

        print(f"\nActual mutation events: {actual_mutations}")
        print(f"Neutral mutation events: {neutral_mutations}")

        print(
            "\nThese statistics describe records available "
            "in the selected save."
        )

    # --------------------------------------------------
    # HELPERS
    # --------------------------------------------------

    @staticmethod
    def print_separator():
        print("-" * 65)

    # --------------------------------------------------
    # MENU
    # --------------------------------------------------

    def display_menu(self):

        while True:

            print("\n========== LINEAGE VISUALIZER ==========")
            print("1. Show evolutionary tree")
            print("2. Organism details and mutations")
            print("3. Lineage statistics")
            print("0. Back")

            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                self.show_lineage_tree()

            elif choice == "2":
                self.show_organism_details()

            elif choice == "3":
                self.show_statistics()

            elif choice == "0":
                return

            else:
                print("\nInvalid selection.")

    # --------------------------------------------------
    # RUN
    # --------------------------------------------------

    def run(self):

        print("\n========== BACTERIAL LINEAGE VISUALIZER ==========")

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

    visualizer = LineageVisualizer()
    visualizer.run()
