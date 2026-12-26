
import random
import time

from config.game_config import create_game_config, validate_game_config

from world.map_generator import MapGenerator
from world.board import Board
from world.tile import Tile
from world.environment import EnvironmentData

from organisms.bacterium import Bacterium
from organisms.lineage import Lineage
from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    RespirationStrategy,
    MovementStrategy,
    NutritionalStrategy,
    TraitSet,
)
from organisms.mutation import MutationEngine

from mechanics.movement import MovementEngine
from mechanics.environmental_effect import EnvironmentalEffectEngine

from players.human import HumanPlayer

from interface.board_renderer import BoardRenderer
from interface.startup_menu import StartupMenu
from interface.game_menu import GameMenu

from utils.save_manager import SaveManager


# -----------------------------
# DISPLAY SETTINGS
# -----------------------------

SECTION_DELAY = 0.8
TEXT_DELAY = 0.015


def pause(duration=SECTION_DELAY):
    time.sleep(duration)


def slow_print(message, delay=TEXT_DELAY):

    for character in str(message):
        print(character, end="", flush=True)
        time.sleep(delay)

    print()


# -----------------------------
# LINEAGE CREATION
# -----------------------------

def create_lineage_name():

    while True:

        name = input("\nEnter a name for your lineage: ").strip()

        if name:
            return name

        print("Lineage name cannot be empty.")


# -----------------------------
# DISPLAY FUNCTIONS
# -----------------------------

def display_traits(bacterium):

    nutritional = bacterium.traits.nutritional_strategy

    slow_print(f"Energy source: {nutritional.energy_source.name}")
    slow_print(f"Carbon source: {nutritional.carbon_source.name}")
    slow_print(f"Electron donor: {nutritional.electron_donor.name}")

    slow_print(
        f"Respiration: {bacterium.traits.respiration_strategy.name}"
    )

    slow_print(
        f"Movement: {bacterium.traits.movement_strategy.name}"
    )


def display_lineage(lineage):

    slow_print(f"Lineage: {lineage.name}")
    slow_print(f"Lineage ID: {lineage.lineage_id}")
    slow_print(
        f"Recorded mutation events: "
        f"{lineage.total_mutation_events}"
    )


# -----------------------------
# BOARD SERIALIZATION
# -----------------------------

def serialize_board(board):

    tiles_data = []

    for tile in board:

        tiles_data.append({
            "coordinate": list(tile.coordinate),
            "environment": tile.environment.key,
            "neighbours": {
                direction: list(coordinate)
                for direction, coordinate in tile.neighbours.items()
            },
        })

    return tiles_data


def deserialize_board(tiles_data):

    tiles = {}

    for tile_data in tiles_data:

        coordinate = tuple(tile_data["coordinate"])

        environment = EnvironmentData.from_key(
            tile_data["environment"]
        )

        neighbours = {
            direction: tuple(neighbour_coordinate)
            for direction, neighbour_coordinate
            in tile_data["neighbours"].items()
        }

        tile = Tile(
            coordinate=coordinate,
            environment=environment,
            neighbours=neighbours,
        )

        tiles[coordinate] = tile

    return Board(tiles=tiles)

def state_to_tuple(value):
    """Convert JSON-loaded lists back into tuples for random.setstate()."""

    if isinstance(value, list):
        return tuple(state_to_tuple(item) for item in value)

    return value

# -----------------------------
# MAIN GAME
# -----------------------------

def main(game_config=None,save_data=None):

    # -----------------------------
    # GAME CONFIGURATION
    # -----------------------------

    if save_data is not None:

        if save_data.get("schema_version") != 1:
            raise ValueError("Unsupported save file version.")

        game_config = save_data["game_config"]

    elif game_config is None:

        game_config = create_game_config()

    validate_game_config(game_config)

    game_config = game_config.copy()

    mode = game_config["mode"]

    seed = game_config["game"]["seed"]
    map_size = game_config["game"]["map_size"]
    starting_atp = game_config["game"]["starting_atp"]
    max_turns = game_config["game"]["max_turns"]

    atp_multiplier = (
        game_config["environmental_effect"]["atp_fitness_multiplier"]
    )

    # -----------------------------
    # INITIALIZE GAME STATE
    # -----------------------------

    if save_data is None:

        # NEW GAME

        random.seed(seed)

        # Create lineage
        lineage_name = create_lineage_name()

        lineage = Lineage(
            lineage_id="L001",
            name=lineage_name,
            founder_id="B1",
            created_turn=0,
        )

        # Generate world
        map_generator = MapGenerator(seed=seed)

        board = map_generator.generate(
            tile_count=map_size
        )

        # Create bacterium
        starting_location = random.choice(
            list(board.tiles.keys())
        )

        nutritional_strategy = NutritionalStrategy(
            energy_source=random.choice(list(EnergySource)),
            carbon_source=random.choice(list(CarbonSource)),
            electron_donor=random.choice(list(ElectronDonor)),
        )

        traits = TraitSet(
            nutritional_strategy=nutritional_strategy,
            respiration_strategy=random.choice(
                list(RespirationStrategy)
            ),
            movement_strategy=random.choice(list(MovementStrategy)),
        )

        bacterium = Bacterium(
            bacterium_id="B1",
            name="Human Bacterium",
            atp=starting_atp,
            location=starting_location,
            traits=traits,
            created_turn=0,
        )

        turn = 1

    else:

        # LOAD GAME

        print("\nRestoring saved game...")

        turn = save_data["turn"]

        # Restore world
        board = deserialize_board(
            save_data["board"]
        )

        # Restore bacterium
        bacterium = Bacterium.from_save_state(
            save_data["bacterium"]
        )

        # Restore lineage
        lineage_data = save_data["lineage"]

        lineage = Lineage(
            lineage_id=lineage_data["lineage_id"],
            name=lineage_data["name"],
            founder_id=lineage_data["founder_id"],
            created_turn=lineage_data["created_turn"],
        )

        lineage.load_save_state(lineage_data)

    # -----------------------------
    # INITIALIZE GAME SYSTEMS
    # -----------------------------

    mutation_engine = MutationEngine(
        seed=seed,
        config_data={
            "mutation": game_config["mutation"]
        },
    )

    movement_engine = MovementEngine(
        seed=seed,
        mutation_engine=mutation_engine,
    )

    environmental_engine = EnvironmentalEffectEngine()
    environmental_engine.multiplier = atp_multiplier

    # Restore game-system states
    if save_data is not None:

        mutation_engine.load_save_state(
            save_data["mutation_engine"]
        )

        movement_engine.load_save_state(
            save_data["movement_engine"]
        )

        # Restore global random state last
        random.setstate(
            state_to_tuple(save_data["random_state"])
        )

    human_player = HumanPlayer()
    renderer = BoardRenderer()

    game_menu = GameMenu()
    save_manager = SaveManager()

    # -----------------------------
    # INITIAL GAME DISPLAY
    # -----------------------------

    slow_print("\n========== BACTERIAL EVOLUTION ==========")
    slow_print(f"Game mode: {mode}")
    slow_print(f"Mutation lambda: {mutation_engine.lambda_value}")

    pause()

    slow_print("\n========== LINEAGE ==========")
    display_lineage(lineage)

    pause()

    slow_print(f"\nBacterium: {bacterium.name}")
    slow_print(f"ATP: {bacterium.atp}")
    slow_print(f"Current location: {bacterium.location}")

    pause()

    slow_print("\nCurrent traits:")
    display_traits(bacterium)

    pause()

    renderer.render(board, bacterium)
    # -----------------------------
    # INITIAL GAME DISPLAY
    # -----------------------------

    slow_print("\n========== BACTERIAL EVOLUTION ==========")
    slow_print(f"Game mode: {mode}")
    slow_print(f"Mutation lambda: {mutation_engine.lambda_value}")

    pause()

    slow_print("\n========== LINEAGE ==========")
    display_lineage(lineage)

    pause()

    slow_print(f"\nBacterium: {bacterium.name}")
    slow_print(f"ATP: {bacterium.atp}")
    slow_print(f"Starting location: {bacterium.location}")

    pause()

    slow_print("\nInitial traits:")
    display_traits(bacterium)

    pause()

    renderer.render(board, bacterium)

    # -----------------------------
    # GAME LOOP
    # -----------------------------

    turn = 1

    try:

        while turn <= max_turns and bacterium.alive:

            slow_print(f"\n========== TURN {turn} ==========")
            pause()

            slow_print(f"\nStarting ATP: {bacterium.atp}")
            slow_print(f"Location: {bacterium.location}")

            pause()

            # -----------------------------
            # ENVIRONMENTAL FITNESS
            # -----------------------------

            current_tile = board.get_tile(bacterium.location)

            slow_print("\n========== ENVIRONMENTAL EFFECT ==========")
            pause()

            slow_print(f"Environment: {current_tile.environment.name}")
            pause()

            environmental_event = environmental_engine.evaluate(
                bacterium,
                current_tile.environment,
            )

            if environmental_event:

                slow_print("\nTrait fitness:")

                for category, fitness in environmental_event.trait_fitness.items():
                    slow_print(f"{category}: {fitness:+d}")

                pause()

                slow_print(
                    f"Total fitness: "
                    f"{environmental_event.total_fitness:+d}"
                )

                slow_print(
                    f"ATP multiplier: "
                    f"{environmental_event.multiplier}"
                )

                slow_print(
                    f"ATP adjustment: "
                    f"{environmental_event.atp_adjustment:+.2f}"
                )

                slow_print(
                    f"Actual ATP change: "
                    f"{environmental_event.actual_atp_change:+.2f}"
                )

            pause()

            slow_print(f"ATP after environmental effect: {bacterium.atp}")

            if not bacterium.alive:
                slow_print("\nBacterium died from ATP depletion.")
                break

            pause()

            # -----------------------------
            # DISPLAY MAP
            # -----------------------------

            renderer.render(board, bacterium)

            # -----------------------------
            # HUMAN MOVEMENT
            # -----------------------------

            slow_print("\n========== YOUR TURN ==========")
            pause()

            choices = human_player.choose_movement(
                bacterium,
                board
            )

            event = movement_engine.move(
                bacterium,
                board,
                turn=turn,
                **choices
            )

            # -----------------------------
            # RECORD LINEAGE EVENTS
            # -----------------------------

            for mutation_event in event.mutation_results:
                lineage.record_mutation(mutation_event)

            # -----------------------------
            # MOVEMENT RESULTS
            # -----------------------------

            slow_print("\n========== MOVEMENT RESULT ==========")
            pause()

            slow_print(f"Action: {event.action}")
            slow_print(f"Moved: {event.moved}")
            slow_print(f"Starting position: {event.start}")
            slow_print(f"Ending position: {event.end}")

            pause()

            for detail in event.details:
                slow_print(detail)
                pause(0.3)

            pause()

            # -----------------------------
            # UPDATED BACTERIUM STATUS
            # -----------------------------

            slow_print("\n========== UPDATED STATUS ==========")
            pause()

            slow_print(f"ATP: {bacterium.atp}")
            slow_print(f"Location: {bacterium.location}")
            slow_print(f"Alive: {bacterium.alive}")

            pause()

            slow_print("\nCurrent traits:")
            display_traits(bacterium)

            pause()

            slow_print("\n========== LINEAGE STATUS ==========")
            display_lineage(lineage)

            pause()

            renderer.render(board, bacterium)

            if not bacterium.alive:
                slow_print("\nBacterium died.")
                break

            # -----------------------------
            # COMPLETE TURN
            # -----------------------------

            turn += 1

            # -----------------------------
            # GAME MENU
            # -----------------------------

            action, save_name = game_menu.display()

            if action == "save_exit":

                save_data = {
                    "schema_version": 1,

                    # Configuration
                    "game_config": game_config,

                    # Game progress
                    "turn": turn,

                    # World
                    "board": serialize_board(board),

                    # Organism
                    "bacterium": bacterium.get_save_state(),

                    # Evolutionary history
                    "lineage": lineage.get_save_state(),

                    # Mutation system
                    "mutation_engine": mutation_engine.get_save_state(),

                    # Movement system
                    "movement_engine": movement_engine.get_save_state(),

                    # Global random state
                    "random_state": random.getstate(),
                }
                save_manager.save_game(save_name, save_data)

                slow_print(f"\nGame saved successfully: {save_name}")
                return

            pause()

        if turn > max_turns:
            slow_print("\nMaximum turn limit reached.")

    except (KeyboardInterrupt, EOFError):
        print("\n\nGame stopped by player.")

    # -----------------------------
    # GAME SUMMARY
    # -----------------------------

    pause()

    slow_print("\n========== GAME ENDED ==========")

    display_lineage(lineage)

    slow_print(
        f"Turns completed: "
        f"{turn if not bacterium.alive else turn - 1}"
    )

    slow_print(f"Final ATP: {bacterium.atp}")
    slow_print(f"Final location: {bacterium.location}")
    slow_print(f"Alive: {bacterium.alive}")

    if bacterium.death_reason:
        slow_print(f"Death reason: {bacterium.death_reason}")


# -----------------------------
# APPLICATION ENTRY POINT
# -----------------------------

if __name__ == "__main__":

    menu = StartupMenu()
    action, save_slot = menu.display()

    if action == "new":

        main()

    elif action == "load":

        save_manager = SaveManager()

        try:
            saved_file = save_manager.load_game(save_slot)

            main(
                save_data=saved_file["game_data"]
            )

        except (ValueError, KeyError, FileNotFoundError) as error:
            print(f"\nUnable to load game: {error}")

    elif action == "exit":

        print("\nGoodbye!")
