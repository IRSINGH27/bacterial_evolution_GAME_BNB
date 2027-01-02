
import os
import sys
import json
import time
import shutil
import ctypes
import re

from pathlib import Path
from collections import defaultdict


class GameController:

    DIRECTIONS = (
        "N", "NE", "E", "SE",
        "S", "SW", "W", "NW"
    )

    VALID_MOVEMENTS = set(DIRECTIONS) | {"STAY"}

    DEFAULT_CONTROLS = {
        "movement": {
            "Q": "NW",
            "W": "N",
            "E": "NE",
            "A": "W",
            "X": "STAY",
            "D": "E",
            "Z": "SW",
            "S": "S",
            "C": "SE"
        },
        "quit": ["ESC"],
        "next_turn": ["SPACE"],
        "movement_enabled": True
    }

    PLAYER_COLOURS = (
        "\033[91m",
        "\033[94m",
        "\033[92m",
        "\033[93m"
    )

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"

    CONFIG_PATH = (
        Path(__file__).resolve().parent
        / "config"
        / "controls.json"
    )

    # ========================================================
    # INITIALIZATION
    # ========================================================

    def __init__(
        self,
        game_session,
        animation_delay=0.01,
        pause_delay=0.5,
        animations=True,
        controls_path=None
    ):

        self.game = game_session

        self.running = False
        self.turn_history = []

        self.animation_delay = animation_delay
        self.pause_delay = pause_delay
        self.animations = animations

        self.selected_organism_id = None

        self.player_colours = {
            player.player_id: self.PLAYER_COLOURS[
                index % len(self.PLAYER_COLOURS)
            ]
            for index, player in enumerate(self.game.players)
        }

        self.controls = {}
        self.load_controls(controls_path)

        self.enable_terminal_ansi()

    # ========================================================
    # CONFIGURATION
    # ========================================================

    def load_controls(self, config_path=None):

        if config_path is None:
            config_path = self.CONFIG_PATH

        config_path = Path(config_path)

        loaded = {}

        if config_path.exists():

            with open(
                config_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            loaded = data.get("controls", {})

        movement = self.DEFAULT_CONTROLS["movement"].copy()
        movement.update(loaded.get("movement", {}))

        normalized_movement = {}

        for key, direction in movement.items():

            if not isinstance(key, str) or len(key) != 1:
                raise ValueError(
                    f"Movement key must be one character: {key}"
                )

            direction = str(direction).upper()

            if direction not in self.VALID_MOVEMENTS:
                raise ValueError(
                    f"Invalid movement direction: {direction}"
                )

            normalized_movement[key.upper()] = direction

        self.controls = {
            "movement": normalized_movement,

            "quit": [
                str(key).upper()
                for key in loaded.get("quit", ["ESC"])
            ],

            "next_turn": [
                str(key).upper()
                for key in loaded.get("next_turn", ["SPACE"])
            ],

            "movement_enabled": loaded.get(
                "movement_enabled", True
            )
        }

    # ========================================================
    # TERMINAL
    # ========================================================

    @staticmethod
    def enable_terminal_ansi():

        if os.name != "nt":
            return

        try:

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)

            mode = ctypes.c_uint()

            if kernel32.GetConsoleMode(
                handle,
                ctypes.byref(mode)
            ):

                kernel32.SetConsoleMode(
                    handle,
                    mode.value | 0x0004
                )

        except Exception:
            pass

    @staticmethod
    def terminal_size():

        size = shutil.get_terminal_size(
            fallback=(100, 30)
        )

        return max(50, size.columns), max(15, size.lines)

    @staticmethod
    def clear_screen():

        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()

    @staticmethod
    def hide_cursor():

        sys.stdout.write("\033[?25l")
        sys.stdout.flush()

    @staticmethod
    def show_cursor():

        sys.stdout.write("\033[?25h")
        sys.stdout.flush()

    def pause(self, duration=None):

        if not self.animations:
            return

        if duration is None:
            duration = self.pause_delay

        time.sleep(duration)

    def write_frame(self, lines):

        frame = "\033[H\033[2J" + "\n".join(lines)

        sys.stdout.write(frame)
        sys.stdout.flush()

        if self.animations:
            time.sleep(self.animation_delay)

    # ========================================================
    # KEYBOARD INPUT
    # ========================================================

    @staticmethod
    def read_key():

        if os.name == "nt":

            import msvcrt

            key = msvcrt.getwch()

            if key in ("\x00", "\xe0"):

                extended = msvcrt.getwch()

                return {
                    "H": "UP",
                    "M": "RIGHT",
                    "P": "DOWN",
                    "K": "LEFT"
                }.get(extended, "")

            if key == "\x1b":
                return "ESC"

            if key == " ":
                return "SPACE"

            return key.upper()

        return input("Input: ").strip().upper()

    def read_direction(self):

        movement = self.controls["movement"]
        quit_keys = self.controls["quit"]

        while True:

            key = self.read_key()

            if key in quit_keys:
                return "QUIT"

            if key in movement:
                return movement[key]

            if key in self.DIRECTIONS or key == "STAY":
                return key

    def wait_for_turn(self):

        self.display_map()

        width, _ = self.terminal_size()

        prompt = "SPACE = Next turn     ESC = Quit"

        sys.stdout.write(
            f"\n{self.DIM}{prompt[:width]}{self.RESET}"
        )

        sys.stdout.flush()

        while True:

            key = self.read_key()

            if key in self.controls["quit"]:
                return False

            if key in self.controls["next_turn"]:
                return True

    # ========================================================
    # COLOUR HELPERS
    # ========================================================

    def colour(self, player_id, text):

        colour = self.player_colours.get(
            player_id,
            self.WHITE
        )

        return f"{colour}{text}{self.RESET}"

    @staticmethod
    def environment_colour(symbol):

        return {
            "D": "\033[94m",
            "O": "\033[96m",
            "S": "\033[36m",
            "I": "\033[92m"
        }.get(symbol, "\033[97m")

    # ========================================================
    # ENVIRONMENT HELPERS
    # ========================================================

    @staticmethod
    def get_environment_data(tile):

        environment = tile.environment

        value = getattr(
            environment,
            "value",
            environment
        )

        key = getattr(value, "key", None)

        if key is None:
            key = getattr(environment, "name", None)

        if key is None:
            key = str(value).lower()

        symbol = getattr(value, "symbol", "?")

        return str(key), str(symbol)[0]

    # ========================================================
    # ORGANISM HELPERS
    # ========================================================

    def get_selected_organism(self):

        population = self.game.population_engine

        if self.selected_organism_id is not None:

            organism = population.get_organism(
                self.selected_organism_id
            )

            if organism is not None and organism.alive:
                return organism

        living = population.get_living_organisms()

        if living:

            self.selected_organism_id = living[0].organism_id

            return living[0]

        return None

    def select_organism(self, organism):

        if organism is not None:
            self.selected_organism_id = organism.organism_id

    # ========================================================
    # BIOLOGICAL INFORMATION PANEL
    # ========================================================

    def organism_information(self, organism, panel_width=38):

        if organism is None:
            return ["No selected organism."]

        population = self.game.population_engine

        owner = self.game.get_organism_owner(
            organism.organism_id
        )

        position = population.get_position(
            organism.organism_id
        )

        tile = self.game.board.get_tile(position)

        environment_key = None

        if tile is not None:
            environment_key, _ = self.get_environment_data(tile)

        lines = [
            f"{self.BOLD}{self.CYAN}SELECTED ORGANISM{self.RESET}",
            "-" * panel_width,
            f"Player: {owner.name if owner else 'Unknown'}",
            f"ID: {organism.organism_id[:12]}",
            f"Generation: {organism.generation}",
            f"Energy: {organism.energy:.2f}",
            f"Position: {position}",
            f"Status: {'ALIVE' if organism.alive else 'DEAD'}",
            "",
            f"{self.BOLD}CURRENT ENVIRONMENT{self.RESET}",
            "-" * panel_width,
            f"Environment: {environment_key or 'Unknown'}",
            "",
            f"{self.BOLD}EXPRESSED TRAITS{self.RESET}",
            "-" * panel_width
        ]

        expressed = {}

        for trait in organism.traits:

            if not trait.get("present", True):
                continue

            category = trait.get("category", "?")
            name = trait.get("trait", "?")

            similarity = float(
                trait.get("similarity", 0.0)
            )

            expressed[(category, name)] = similarity

            lines.append(
                f"{category}: {name}"
            )

            lines.append(
                f"  Similarity: {similarity:.3f}"
            )

        if not expressed:
            lines.append("No expressed traits.")

        metabolism_engine = getattr(
            self.game,
            "metabolism_engine",
            None
        )

        metabolism_report = None

        if (
            metabolism_engine is not None
            and environment_key is not None
        ):

            try:

                metabolism_report = (
                    metabolism_engine.calculate_metabolism(
                        organism,
                        environment_key
                    )
                )

            except Exception as error:

                lines.extend([
                    "",
                    f"{self.RED}Metabolism calculation error:{self.RESET}",
                    str(error)
                ])

        if metabolism_engine is not None and environment_key:

            lines.extend([
                "",
                f"{self.BOLD}ENVIRONMENTAL REQUIREMENTS{self.RESET}",
                "-" * panel_width,
                "Trait                  Fit"
            ])

            total_categories = 0
            matched_categories = 0

            for (category, trait_name), fitness in (
                metabolism_engine.fitness_table.items()
            ):

                if environment_key not in fitness:
                    continue

                sign = fitness[environment_key]

                if sign == 0:
                    continue

                total_categories += 1

                similarity = expressed.get(
                    (category, trait_name),
                    0.0
                )

                if similarity >= 0.30:
                    matched_categories += 1

                requirement = {
                    1: "+ Favoured",
                    -1: "- Penalized"
                }.get(sign, "Neutral")

                match_text = (
                    f"{similarity:.2f}"
                    if similarity >= 0.30
                    else "--"
                )

                lines.append(
                    f"{category[:12]:<12} "
                    f"{trait_name[:13]:<13} "
                    f"{match_text}"
                )

                lines.append(
                    f"  {requirement}"
                )

            if total_categories:

                lines.extend([
                    "",
                    f"Matching traits: "
                    f"{matched_categories}/{total_categories}"
                ])

        if metabolism_report is not None:

            lines.extend([
                "",
                f"{self.BOLD}PREDICTED METABOLISM{self.RESET}",
                "-" * panel_width,
                (
                    f"Environmental energy: "
                    f"{metabolism_report.environmental_energy:.3f}"
                ),
                (
                    f"ATP multiplier: "
                    f"{metabolism_report.atp_multiplier:.2f}"
                ),
                (
                    f"ATP yield: "
                    f"{metabolism_report.atp_adjusted_energy:.3f}"
                ),
                (
                    f"Maintenance: "
                    f"{float(metabolism_report.normalized_maintenance_cost):.3f}"
                ),
                (
                    f"Replication cost: "
                    f"{float(metabolism_report.normalized_replication_cost):.3f}"
                ),
                (
                    f"Net energy change: "
                    f"{float(metabolism_report.net_energy_change):+.3f}"
                )
            ])

            net = float(
                metabolism_report.net_energy_change
            )

            if net > 0:

                lines.append(
                    f"{self.GREEN}Positive energy balance{self.RESET}"
                )

            elif net < 0:

                lines.append(
                    f"{self.RED}Negative energy balance{self.RESET}"
                )

            else:

                lines.append("Energy balance: neutral")

        return lines

    # ========================================================
    # MAP RENDERING
    # ========================================================

    def render_octagon(self, width, symbol, marker):

        width = max(5, width)

        inner = width - 2

        top = " " + "_" * inner
        bottom = " " + "-" * inner

        middle = (
            "|"
            + symbol
            + marker
            + " " * max(0, inner - 2)
            + "|"
        )

        return [
            top[:width],
            middle[:width],
            bottom[:width]
        ]

    def build_map(self, selected_organism, available_width):

        board = self.game.board
        population = self.game.population_engine

        if not board.tiles:
            return ["Map is empty."], 0

        coordinates = list(board.tiles)

        min_x = min(x for x, y in coordinates)
        max_x = max(x for x, y in coordinates)

        min_y = min(y for x, y in coordinates)
        max_y = max(y for x, y in coordinates)

        x_count = max_x - min_x + 1
        y_count = max_y - min_y + 1

        tile_width = max(
            5,
            min(7, available_width // max(1, x_count))
        )

        x_spacing = tile_width
        y_spacing = 3

        width = (
            (x_count - 1) * x_spacing
            + tile_width
        )

        height = (
            (y_count - 1) * y_spacing
            + 3
        )

        canvas = [
            [" "] * width
            for _ in range(height)
        ]

        colour_positions = {}

        occupants = defaultdict(list)

        for organism in population.get_living_organisms():

            position = population.get_position(
                organism.organism_id
            )

            if position is not None:
                occupants[position].append(organism)

        for coordinate, tile in board.tiles.items():

            x, y = coordinate

            column = (x - min_x) * x_spacing
            row = (y - min_y) * y_spacing

            _, symbol = self.get_environment_data(tile)

            organisms_here = occupants.get(
                coordinate,
                []
            )

            marker = " "
            marker_owner = None

            if organisms_here:

                selected_here = (
                    selected_organism is not None
                    and any(
                        organism.organism_id
                        == selected_organism.organism_id
                        for organism in organisms_here
                    )
                )

                if selected_here:

                    marker = "@"

                    owner = self.game.get_organism_owner(
                        selected_organism.organism_id
                    )

                    if owner:
                        marker_owner = owner.player_id

                elif len(organisms_here) > 1:

                    marker = "*"

                else:

                    owner = self.game.get_organism_owner(
                        organisms_here[0].organism_id
                    )

                    if owner:

                        marker = owner.player_id[-1]
                        marker_owner = owner.player_id

                    else:

                        marker = "?"

            tile_lines = self.render_octagon(
                tile_width,
                symbol,
                marker
            )

            for line_index, line in enumerate(tile_lines):

                for char_index, character in enumerate(line):

                    canvas_row = row + line_index
                    canvas_column = column + char_index

                    if (
                        0 <= canvas_row < height
                        and 0 <= canvas_column < width
                    ):

                        canvas[canvas_row][canvas_column] = character

            symbol_position = (row + 1, column + 1)

            colour_positions[symbol_position] = (
                self.environment_colour(symbol)
            )

            if marker_owner is not None:

                marker_position = (row + 1, column + 2)

                colour_positions[marker_position] = (
                    self.player_colours.get(
                        marker_owner,
                        self.WHITE
                    )
                )

        map_lines = []

        for row_index, row in enumerate(canvas):

            rendered = ""

            for column_index, character in enumerate(row):

                colour = colour_positions.get(
                    (row_index, column_index)
                )

                if colour:
                    rendered += colour + character + self.RESET
                else:
                    rendered += character

            map_lines.append(rendered.rstrip())

        return map_lines, width

    # ========================================================
    # POPULATION PANEL
    # ========================================================

    def population_information(self):

        population = self.game.population_engine

        lines = [
            f"{self.BOLD}{self.CYAN}POPULATION{self.RESET}",
            "---------------------------",
            f"Living: {population.get_organism_count()}",
            "",
            f"{self.BOLD}PLAYERS{self.RESET}",
            "---------------------------"
        ]

        for player in self.game.players:

            organisms = self.game.get_player_living_organisms(
                player.player_id
            )

            lines.append(
                f"{self.colour(player.player_id, '●')} "
                f"{player.name}: {len(organisms)}"
            )

        selected = self.get_selected_organism()

        if selected is not None:

            lines.extend([
                "",
                "Selected:",
                selected.organism_id[:12],
                f"Generation: {selected.generation}",
                f"Energy: {selected.energy:.2f}"
            ])

        return lines

    # ========================================================
    # MAIN DISPLAY
    # ========================================================

    def display_map(self, selected_organism=None):

        if selected_organism is not None:
            self.select_organism(selected_organism)

        selected_organism = (
            selected_organism
            or self.get_selected_organism()
        )

        terminal_width, terminal_height = (
            self.terminal_size()
        )

        population = self.game.population_engine

        panel_width = min(
            42,
            max(32, terminal_width // 3)
        )

        use_side_panel = terminal_width >= 105

        if use_side_panel:

            map_available_width = (
                terminal_width - panel_width - 4
            )

        else:

            map_available_width = terminal_width - 2

        map_lines, _ = self.build_map(
            selected_organism,
            map_available_width
        )

        if selected_organism is not None:

            panel = self.organism_information(
                selected_organism,
                panel_width=panel_width
            )

        else:

            panel = self.population_information()

        output = [
            (
                f"{self.CYAN}{self.BOLD}"
                "BACTERIAL EVOLUTION"
                f"{self.RESET}"
                f"     TURN {self.game.turn}"
                f"     POPULATION {population.get_organism_count()}"
            ),
            "=" * min(terminal_width, 110)
        ]

        if use_side_panel:

            left_width = max(
                5,
                terminal_width - panel_width - 4
            )

            for index in range(
                max(len(map_lines), len(panel))
            ):

                left = (
                    map_lines[index]
                    if index < len(map_lines)
                    else ""
                )

                right = (
                    panel[index]
                    if index < len(panel)
                    else ""
                )

                visible_left = self.strip_ansi(left)

                padding = max(
                    1,
                    left_width - len(visible_left)
                )

                output.append(
                    left + " " * padding + right
                )

        else:

            output.extend(map_lines)

            output.extend([
                "",
                "-" * min(terminal_width, 110)
            ])

            output.extend(panel)

        output.extend([
            "",
            "-" * min(terminal_width, 110),
            "ENVIRONMENTS: D Deep Sea | O Open Ocean | "
            "S Shallow Ocean | I Island",
            "ORGANISMS: @ Selected | * Multiple organisms",
            "MOVEMENT: Q W E / A X D / Z S C",
            "SPACE: Next turn | ESC: Quit"
        ])

        output = output[:terminal_height]

        self.write_frame(output)

    # ========================================================
    # ANSI TEXT WIDTH
    # ========================================================

    @staticmethod
    def strip_ansi(text):

        return re.sub(
            r"\033\[[0-9;]*m",
            "",
            text
        )

    # ========================================================
    # HUMAN MOVEMENT
    # ========================================================

    def _human_movement(self, organism, player):

        movement_engine = self.game.movement_engine
        population = self.game.population_engine

        position = population.get_position(
            organism.organism_id
        )

        if not self.controls["movement_enabled"]:
            return None

        if not movement_engine.is_motile(organism):

            self.display_map(organism)
            self.pause()

            return None

        tile = self.game.board.get_tile(position)

        if tile is None:
            return None

        available = {
            direction.upper(): destination
            for direction, destination in tile.neighbours.items()
            if self.game.board.get_tile(destination) is not None
        }

        self.display_map(organism)

        if not available:
            return None

        while True:

            choice = self.read_direction()

            if choice == "QUIT":
                raise KeyboardInterrupt

            if choice == "STAY":
                return None

            if choice not in available:
                continue

            destination = available[choice]

            report = movement_engine.move_organism(
                organism,
                destination=destination
            )

            self.display_map(organism)

            return report

    # ========================================================
    # BOT MOVEMENT
    # ========================================================

    def _bot_movement(self, organism):

        return self.game.movement_engine.move_organism(
            organism
        )

    # ========================================================
    # MOVEMENT PHASE
    # ========================================================

    def movement_phase(self, turn_organisms):

        reports = []

        for organism in turn_organisms:

            if not organism.alive:
                continue

            owner = self.game.get_organism_owner(
                organism.organism_id
            )

            if owner is None:

                raise RuntimeError(
                    f"Organism has no owner: "
                    f"{organism.organism_id}"
                )

            self.select_organism(organism)

            if owner.controller == "human":

                report = self._human_movement(
                    organism,
                    owner
                )

            elif owner.controller == "bot":

                report = self._bot_movement(organism)

                self.display_map(organism)
                self.pause(0.15)

            else:

                raise ValueError(
                    f"Unknown controller type: "
                    f"{owner.controller}"
                )

            if report is not None:

                if hasattr(report, "get_state"):
                    reports.append(report.get_state())

                elif isinstance(report, dict):
                    reports.append(report)

        return reports

    # ========================================================
    # METABOLISM PHASE
    # ========================================================

    def metabolism_phase(self, turn_organisms):

        reports = []

        population = self.game.population_engine
        metabolism_engine = self.game.metabolism_engine

        for organism in turn_organisms:

            if not organism.alive:
                continue

            position = population.get_position(
                organism.organism_id
            )

            if position is None:

                raise RuntimeError(
                    f"Organism has no position: "
                    f"{organism.organism_id}"
                )

            tile = self.game.board.get_tile(position)

            if tile is None:

                raise RuntimeError(
                    f"Organism is located on an invalid tile: "
                    f"{position}"
                )

            environment_key, _ = self.get_environment_data(
                tile
            )

            energy_before = float(organism.energy)

            report = metabolism_engine.calculate_metabolism(
                organism,
                environment_key
            )

            energy_change = float(
                report.net_energy_change
            )

            energy_after = energy_before + energy_change

            died = energy_after <= 0.0

            if died:

                organism.energy = 0.0

                population.register_death(
                    organism.organism_id
                )

            else:

                organism.energy = energy_after

            reports.append({

                "organism_id": organism.organism_id,

                "environment": environment_key,

                "energy_before": energy_before,

                "environmental_energy": (
                    report.environmental_energy
                ),

                "atp_yield": (
                    report.atp_adjusted_energy
                ),

                "maintenance_cost": float(
                    report.normalized_maintenance_cost
                ),

                "energy_change": energy_change,

                "energy_after": float(organism.energy),

                "died": died

            })

        return reports

    # ========================================================
    # MUTATION HELPERS
    # ========================================================

    @staticmethod
    def get_trait_dictionary(traits):

        result = {}

        for trait in traits:

            if not trait.get("present", True):
                continue

            key = (
                trait.get("category", "?"),
                trait.get("trait", "?")
            )

            result[key] = float(
                trait.get("similarity", 0.0)
            )

        return result

    @staticmethod
    def compare_trait_lists(old_traits, new_traits):

        old = GameController.get_trait_dictionary(
            old_traits
        )

        new = GameController.get_trait_dictionary(
            new_traits
        )

        gained = []
        lost = []
        changed = []
        unchanged = []

        for key, similarity in new.items():

            if key not in old:

                gained.append((key, similarity))

            elif abs(old[key] - similarity) > 0.0001:

                changed.append((
                    key,
                    old[key],
                    similarity
                ))

            else:

                unchanged.append(key)

        for key, similarity in old.items():

            if key not in new:
                lost.append((key, similarity))

        return {
            "gained": gained,
            "lost": lost,
            "changed": changed,
            "unchanged": unchanged
        }

    @staticmethod
    def compare_traits(parent, daughter):

        return GameController.compare_trait_lists(
            parent.traits,
            daughter.traits
        )

    @staticmethod
    def serialize_mutation_report(mutation_report):

        if mutation_report is None:
            return []

        events = []

        for mutation in mutation_report.events:

            events.append({

                "position": mutation.position,

                "type": mutation.mutation_type,

                "original": mutation.original_base,

                "mutated": mutation.mutated_base

            })

        return events

    # ========================================================
    # TURN MUTATION PHASE
    # ========================================================

    def turn_mutation_phase(self, turn_organisms):

        mutation_engine = (
            self.game.replication_engine.mutation_engine
        )

        organism_engine = self.game.organism_engine

        config = mutation_engine.config

        turn_config = config.get(
            "turn_mutation",
            {}
        )

        enabled = turn_config.get(
            "enabled",
            True
        )

        probability = float(
            turn_config.get("probability", 0.01)
        )

        if not 0 <= probability <= 1:

            raise ValueError(
                "Turn mutation probability must be between 0 and 1."
            )

        reports = []

        if not enabled:
            return reports

        for organism in turn_organisms:

            if not organism.alive:
                continue

            # One independent mutation-process check per organism
            # per turn.
            triggered = (
                mutation_engine.rng.random() < probability
            )

            event = {

                "organism_id": organism.organism_id,

                "triggered": triggered,

                "mutation_count": 0,

                "mutation_events": [],

                "phenotype_changes": None,

                "genome_changed": False

            }

            if not triggered:

                reports.append(event)
                continue

            old_traits = [
                trait.copy()
                for trait in organism.traits
            ]

            old_genome = organism.genome

            mutation_report = mutation_engine.mutate(
                old_genome
            )

            event["mutation_events"] = (
                self.serialize_mutation_report(
                    mutation_report
                )
            )

            event["mutation_count"] = (
                mutation_report.mutation_count
            )

            new_genome = (
                mutation_report.mutated_sequence
            )

            if new_genome != old_genome:

                # Recalculate genes and phenotype.
                update_report = (
                    organism_engine.update_organism_genome(
                        organism,
                        new_genome
                    )
                )

                event["genome_changed"] = True

                event["old_genome_length"] = (
                    update_report["old_genome_length"]
                )

                event["new_genome_length"] = (
                    update_report["new_genome_length"]
                )

                event["phenotype_changes"] = (
                    self.compare_trait_lists(
                        old_traits,
                        organism.traits
                    )
                )

            reports.append(event)

        return reports

    # ========================================================
    # REPLICATION PHASE
    # ========================================================

    def reproduction_phase(self, turn_organisms):

        replication_engine = getattr(
            self.game,
            "replication_engine",
            None
        )

        if replication_engine is None:

            raise RuntimeError(
                "GameSession has no ReplicationEngine."
            )

        population = self.game.population_engine

        reports = []

        for parent in turn_organisms:

            if not parent.alive:
                continue

            owner = self.game.get_organism_owner(
                parent.organism_id
            )

            if owner is None:
                continue

            if parent.energy < replication_engine.division_threshold:
                continue

            position = population.get_position(
                parent.organism_id
            )

            tile = self.game.board.get_tile(position)

            if tile is None:
                continue

            environment_key, _ = self.get_environment_data(
                tile
            )

            parent_energy_before = float(parent.energy)

            report = replication_engine.replicate(
                parent,
                environment_key
            )

            event = {

                "success": report.success,

                "reason": report.reason,

                "parent_id": parent.organism_id,

                "parent_energy_before": parent_energy_before,

                "parent_energy_after": float(parent.energy),

                "replication_cost": report.replication_cost,

                "mutation_triggered": report.mutation_triggered,

                "mutation_events": [],

                "phenotype_changes": None,

                "daughter_id": None

            }

            if report.success:

                daughter = report.daughter

                # Daughter inherits the parent's ownership.
                self.game.assign_ownership(
                    daughter.organism_id,
                    owner.player_id
                )

                event["daughter_id"] = (
                    daughter.organism_id
                )

                event["mutation_events"] = (
                    self.serialize_mutation_report(
                        report.mutation_report
                    )
                )

                event["phenotype_changes"] = (
                    self.compare_traits(
                        parent,
                        daughter
                    )
                )

            reports.append(event)

        return reports

    # ========================================================
    # MUTATION DISPLAY HELPERS
    # ========================================================

    def mutation_description(self, mutation):

        mutation_type = mutation["type"]

        original = mutation["original"]
        mutated = mutation["mutated"]

        if mutation_type == "substitution":

            return f"{original} -> {mutated}"

        if mutation_type == "insertion":

            return (
                f"Inserted {mutated} before "
                f"{original}"
            )

        if mutation_type == "deletion":

            return f"Deleted {original}"

        return f"{original} -> {mutated}"

    def add_mutation_lines(self, lines, mutations):

        if not mutations:

            lines.append(
                "No individual genome positions mutated."
            )

            return

        for mutation in mutations:

            lines.append(
                f"  Position {mutation['position']}: "
                f"{mutation['type']} | "
                f"{self.mutation_description(mutation)}"
            )

    def add_phenotype_lines(self, lines, phenotype):

        if phenotype is None:
            return

        lines.extend([
            "",
            f"{self.BOLD}PHENOTYPE COMPARISON{self.RESET}",
            f"Gained traits: {len(phenotype['gained'])}"
        ])

        for key, similarity in phenotype["gained"]:

            lines.append(
                f"  + {key[0]}: {key[1]} "
                f"({similarity:.3f})"
            )

        lines.append(
            f"Lost traits: {len(phenotype['lost'])}"
        )

        for key, similarity in phenotype["lost"]:

            lines.append(
                f"  - {key[0]}: {key[1]} "
                f"({similarity:.3f})"
            )

        lines.append(
            f"Changed similarities: "
            f"{len(phenotype['changed'])}"
        )

        for key, old, new in phenotype["changed"]:

            lines.append(
                f"  ~ {key[0]}: {key[1]} "
                f"({old:.3f} -> {new:.3f})"
            )

        if (
            not phenotype["gained"]
            and not phenotype["lost"]
            and not phenotype["changed"]
        ):

            lines.append(
                "No detectable phenotypic change."
            )

    # ========================================================
    # TURN MUTATION DISPLAY
    # ========================================================

    def display_turn_mutation_reports(self, reports):

        lines = [

            f"{self.BOLD}{self.CYAN}"
            "TURN MUTATION REPORT"
            f"{self.RESET}",

            "=" * 65

        ]

        if not reports:

            lines.append(
                "No organisms available for turn mutation."
            )

        for report in reports:

            lines.extend([
                "",
                f"Organism: {report['organism_id'][:12]}"
            ])

            if not report["triggered"]:

                lines.append(
                    "Mutation process: Not triggered."
                )

                continue

            lines.append(
                f"{self.YELLOW}Mutation process triggered.{self.RESET}"
            )

            if report["mutation_count"] == 0:

                lines.append(
                    "No genome positions mutated."
                )

            else:

                lines.append(
                    f"Mutation events: {report['mutation_count']}"
                )

                self.add_mutation_lines(
                    lines,
                    report["mutation_events"]
                )

            if report["genome_changed"]:

                lines.append(
                    f"Genome length: "
                    f"{report['old_genome_length']} -> "
                    f"{report['new_genome_length']}"
                )

            self.add_phenotype_lines(
                lines,
                report["phenotype_changes"]
            )

        self.write_frame(lines)
        self.pause(1.5)

    # ========================================================
    # REPLICATION DISPLAY
    # ========================================================

    def display_replication_reports(self, reports):

        lines = [
            f"{self.BOLD}{self.CYAN}REPLICATION REPORT{self.RESET}",
            "=" * 65
        ]

        if not reports:
            lines.append("No organisms attempted replication.")

        for report in reports:

            lines.extend([
                "",
                f"Parent: {report['parent_id'][:12]}"
            ])

            if not report["success"]:

                lines.append(
                    f"{self.YELLOW}Replication failed: "
                    f"{report['reason']}{self.RESET}"
                )

                continue

            lines.extend([
                f"{self.GREEN}Replication successful{self.RESET}",
                f"Daughter: {report['daughter_id'][:12]}",
                f"Replication cost: {report['replication_cost']:.3f}",
                (
                    f"Parent energy: "
                    f"{report['parent_energy_before']:.2f} -> "
                    f"{report['parent_energy_after']:.2f}"
                )
            ])

            if not report["mutation_triggered"]:

                lines.append(
                    "Mutation: No inheritance mutation process triggered."
                )

            elif not report["mutation_events"]:

                lines.append(
                    "Mutation process triggered, "
                    "but no genome positions mutated."
                )

            else:

                lines.append(
                    f"{self.YELLOW}Mutation events: "
                    f"{len(report['mutation_events'])}{self.RESET}"
                )

                self.add_mutation_lines(
                    lines,
                    report["mutation_events"]
                )

            self.add_phenotype_lines(
                lines,
                report["phenotype_changes"]
            )

        self.write_frame(lines)
        self.pause(1.5)

    # ========================================================
    # TURN SUMMARY
    # ========================================================

    def display_turn_summary(
        self,
        metabolism_reports=None
    ):

        population = self.game.population_engine

        metabolism_reports = metabolism_reports or []

        lines = [
            f"{self.CYAN}{self.BOLD}"
            f"TURN {self.game.turn} SUMMARY"
            f"{self.RESET}",
            "=" * 65,
            f"Living organisms: {population.get_organism_count()}",
            f"Total births: {population.births}",
            f"Total deaths: {population.deaths}",
            "",
            f"{self.BOLD}METABOLISM{self.RESET}",
            "-" * 65
        ]

        for report in metabolism_reports:

            status = (
                f"{self.RED}DEAD{self.RESET}"
                if report["died"]
                else f"{self.GREEN}ALIVE{self.RESET}"
            )

            change = report["energy_change"]

            change_colour = (
                self.GREEN if change >= 0 else self.RED
            )

            lines.append(
                f"{report['organism_id'][:8]} | "
                f"{report['environment']}"
            )

            lines.append(
                f"  Energy: {report['energy_before']:.2f} "
                f"-> {report['energy_after']:.2f} | "
                f"Change: {change_colour}{change:+.3f}{self.RESET}"
            )

            lines.append(
                f"  ATP yield: {report['atp_yield']:.3f} | "
                f"Maintenance: {report['maintenance_cost']:.3f} | "
                f"{status}"
            )

        lines.extend([
            "",
            f"{self.BOLD}PLAYER POPULATIONS{self.RESET}",
            "-" * 65
        ])

        for player in self.game.players:

            organisms = self.game.get_player_living_organisms(
                player.player_id
            )

            lines.append(
                f"\n{player.name}: "
                f"{len(organisms)} living organisms"
            )

            for organism in organisms:

                position = population.get_position(
                    organism.organism_id
                )

                lines.append(
                    f"  {organism.organism_id[:8]} | "
                    f"Gen {organism.generation} | "
                    f"Energy {organism.energy:.2f} | "
                    f"{position}"
                )

        self.write_frame(lines)
        self.pause(1.0)

        self.display_map()

    # ========================================================
    # PLAY ONE TURN
    # ========================================================

    def play_turn(self):

        living = (
            self.game.population_engine.get_living_organisms()
        )

        if not living:

            self.running = False
            return False

        # Snapshot: daughters do not act during
        # the turn in which they were created.
        turn_organisms = list(living)

        self.game.turn += 1

        if self.selected_organism_id is None:
            self.select_organism(turn_organisms[0])

        turn_record = {

            "turn": self.game.turn,

            "organisms_at_start": [
                organism.organism_id
                for organism in turn_organisms
            ],

            "movement": [],

            "metabolism": [],

            "turn_mutations": [],

            "replication": []

        }

        self.display_map()

        try:

            # ----------------------------------------------
            # PHASE 1: MOVEMENT
            # ----------------------------------------------

            movement_reports = self.movement_phase(
                turn_organisms
            )

            turn_record["movement"] = movement_reports

            # ----------------------------------------------
            # PHASE 2: METABOLISM
            # ----------------------------------------------

            metabolism_reports = self.metabolism_phase(
                turn_organisms
            )

            turn_record["metabolism"] = metabolism_reports

            # ----------------------------------------------
            # PHASE 3: TURN-ASSOCIATED MUTATION
            # ----------------------------------------------

            turn_mutation_reports = (
                self.turn_mutation_phase(
                    turn_organisms
                )
            )

            turn_record["turn_mutations"] = (
                turn_mutation_reports
            )

            self.display_turn_mutation_reports(
                turn_mutation_reports
            )

            # ----------------------------------------------
            # PHASE 4: REPRODUCTION
            # ----------------------------------------------

            replication_reports = (
                self.reproduction_phase(
                    turn_organisms
                )
            )

            turn_record["replication"] = (
                replication_reports
            )

            self.display_replication_reports(
                replication_reports
            )

        except KeyboardInterrupt:

            self.running = False
            return False

        self.turn_history.append(turn_record)

        # ----------------------------------------------
        # PHASE 5: SUMMARY
        # ----------------------------------------------

        self.display_turn_summary(
            metabolism_reports
        )

        if not self.game.population_engine.get_living_organisms():

            self.running = False

            print(
                f"\n{self.RED}All organisms have died.{self.RESET}"
            )

            return False

        return True

    # ========================================================
    # GAME LOOP
    # ========================================================

    def run(self, max_turns=None):

        self.running = True

        self.hide_cursor()

        try:

            self.select_organism(
                self.get_selected_organism()
            )

            self.display_map()
            self.pause(1.0)

            while self.running:

                if (
                    max_turns is not None
                    and self.game.turn >= max_turns
                ):
                    break

                if not self.game.population_engine.get_living_organisms():
                    break

                if not self.wait_for_turn():
                    break

                if not self.play_turn():
                    break

        finally:

            self.show_cursor()
            self.clear_screen()

        print("Game ended.")
        print(f"Turns played: {self.game.turn}")

        print("\nFinal population:")
        print(
            self.game.population_engine.get_statistics()
        )

        print("\nFinal lineage:")
        print(
            self.game.lineage_engine.get_statistics()
        )

        print("\nReplication statistics:")
        print(
            self.game.replication_engine.get_statistics()
        )

        print("\nOrganism engine statistics:")
        print(
            self.game.organism_engine.get_statistics()
        )

        self.display_map()

    # ========================================================
    # HISTORY
    # ========================================================

    def get_history(self):

        return [
            {

                **turn,

                "organisms_at_start": (
                    turn["organisms_at_start"].copy()
                ),

                "movement": [
                    report.copy()
                    for report in turn["movement"]
                ],

                "metabolism": [
                    report.copy()
                    for report in turn["metabolism"]
                ],

                "turn_mutations": [
                    report.copy()
                    for report in turn["turn_mutations"]
                ],

                "replication": [
                    report.copy()
                    for report in turn["replication"]
                ]

            }

            for turn in self.turn_history
        ]
