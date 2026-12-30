
import random
import time

from copy import deepcopy
from dataclasses import dataclass

from config.game_config import validate_game_config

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
from mechanics.necrosis import NecrosisEngine

from players.human import HumanPlayer
from players.bot import BotPlayer

from interface.board_renderer import BoardRenderer
from interface.startup_menu import StartupMenu
from interface.game_menu import GameMenu

from utils.save_manager import SaveManager


# --------------------------------------------------
# DISPLAY SETTINGS
# --------------------------------------------------

SECTION_DELAY = 0.8
TEXT_DELAY = 0.015

PLAYER_COUNT_MIN = 2
PLAYER_COUNT_MAX = 4

MAX_SEED = 2**32 - 1


def pause(duration=SECTION_DELAY):
    time.sleep(duration)


def slow_print(message, delay=TEXT_DELAY):

    for character in str(message):
        print(character, end="", flush=True)
        time.sleep(delay)

    print()


# --------------------------------------------------
# PLAYER STATE
# --------------------------------------------------

@dataclass
class GamePlayer:

    player_id: str
    name: str
    bacterium: Bacterium
    lineage: Lineage
    controller: object
    mutation_engine: MutationEngine
    movement_engine: MovementEngine

    @property
    def alive(self):
        return self.bacterium.alive

    def get_save_state(self):

        controller_data = {
            "player_type": self.controller.player_type,
            "strategy": getattr(
                self.controller,
                "strategy_name",
                None,
            ),
            "seed": getattr(
                self.controller,
                "seed",
                None,
            ),
        }

        return {
            "player_id": self.player_id,
            "name": self.name,
            "bacterium": self.bacterium.get_save_state(),
            "lineage": self.lineage.get_save_state(),
            "mutation_engine": self.mutation_engine.get_save_state(),
            "movement_engine": self.movement_engine.get_save_state(),
            "controller": controller_data,
        }


# --------------------------------------------------
# PLAYER INPUT
# --------------------------------------------------

def create_player_name(player_number):

    while True:

        name = input(
            f"\nEnter name for Player {player_number} "
            f"(blank for Player {player_number}): "
        ).strip()

        if not name:
            return f"Player {player_number}"

        if len(name) <= 30:
            return name

        print("Player name must be 30 characters or fewer.")


def create_lineage_name(player_name):

    while True:

        name = input(
            f"Enter lineage name for {player_name}: "
        ).strip()

        if name:
            return name

        print("Lineage name cannot be empty.")


# --------------------------------------------------
# PLAYER CONTROLLER INPUT
# --------------------------------------------------

def choose_player_type(player_name):

    while True:

        print(f"\n========== {player_name}: PLAYER TYPE ==========")
        print("1. Human")
        print("2. Bot")

        choice = input("Choose player type: ").strip()

        if choice == "1":
            return "human"

        if choice == "2":
            return "bot"

        print("Enter 1 or 2.")


def choose_bot_strategy():

    strategies = {
        "1": "random",
        "2": "survival",
        "3": "explorer",
        "4": "adaptive",
    }

    while True:

        print("\n========== BOT STRATEGY ==========")
        print("1. Random")
        print("2. Survival")
        print("3. Explorer")
        print("4. Adaptive")

        choice = input("Choose bot strategy: ").strip()

        if choice in strategies:
            return strategies[choice]

        print("Enter a number between 1 and 4.")


# --------------------------------------------------
# DISPLAY FUNCTIONS
# --------------------------------------------------

def display_traits(bacterium):

    nutritional = bacterium.traits.nutritional_strategy

    slow_print(
        f"Energy source: {nutritional.energy_source.name}"
    )

    slow_print(
        f"Carbon source: {nutritional.carbon_source.name}"
    )

    slow_print(
        f"Electron donor: {nutritional.electron_donor.name}"
    )

    slow_print(
        f"Respiration: "
        f"{bacterium.traits.respiration_strategy.name}"
    )

    slow_print(
        f"Movement: "
        f"{bacterium.traits.movement_strategy.name}"
    )


def display_lineage(lineage):

    slow_print(f"Lineage: {lineage.name}")
    slow_print(f"Lineage ID: {lineage.lineage_id}")

    slow_print(
        f"Recorded mutation events: "
        f"{lineage.total_mutation_events}"
    )


def display_player_status(player):

    bacterium = player.bacterium

    slow_print(f"\nPlayer: {player.name}")
    slow_print(f"Player ID: {player.player_id}")
    slow_print(f"Bacterium: {bacterium.name}")
    slow_print(f"ATP: {bacterium.atp:.2f}")
    slow_print(f"Location: {bacterium.location}")
    slow_print(f"Alive: {bacterium.alive}")

    if bacterium.death_reason:
        slow_print(f"Death reason: {bacterium.death_reason}")

    slow_print("\nCurrent traits:")
    display_traits(bacterium)

    slow_print("\nLineage status:")
    display_lineage(player.lineage)


def display_scoreboard(players, round_number):

    slow_print("\n========== PLAYER STATUS ==========")
    slow_print(f"Round: {round_number}")

    for player in players:

        bacterium = player.bacterium

        status = "ALIVE" if bacterium.alive else "ELIMINATED"

        slow_print(
            f"{player.name}: "
            f"ATP={bacterium.atp:.2f} | "
            f"Location={bacterium.location} | "
            f"{status}"
        )


# --------------------------------------------------
# BOARD SERIALIZATION
# --------------------------------------------------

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

    if not isinstance(tiles_data, list) or not tiles_data:
        raise ValueError("Saved board is missing or invalid.")

    tiles = {}

    for tile_data in tiles_data:

        if not isinstance(tile_data, dict):
            raise ValueError("Invalid tile data in save file.")

        coordinate_data = tile_data.get("coordinate")

        if (
            not isinstance(coordinate_data, list)
            or len(coordinate_data) != 2
            or any(
                not isinstance(value, int) or isinstance(value, bool)
                for value in coordinate_data
            )
        ):
            raise ValueError("Invalid tile coordinate in save file.")

        coordinate = tuple(coordinate_data)

        if coordinate in tiles:
            raise ValueError(
                f"Duplicate tile coordinate in save: {coordinate}"
            )

        environment_key = tile_data.get("environment")

        if not isinstance(environment_key, str):
            raise ValueError("Invalid tile environment in save file.")

        environment = EnvironmentData.from_key(environment_key)

        neighbours_data = tile_data.get("neighbours")

        if not isinstance(neighbours_data, dict):
            raise ValueError("Invalid tile neighbours in save file.")

        neighbours = {}

        for direction, neighbour_coordinate in neighbours_data.items():

            if (
                not isinstance(neighbour_coordinate, list)
                or len(neighbour_coordinate) != 2
                or any(
                    not isinstance(value, int)
                    or isinstance(value, bool)
                    for value in neighbour_coordinate
                )
            ):
                raise ValueError(
                    f"Invalid neighbour coordinate for tile {coordinate}."
                )

            neighbours[direction] = tuple(neighbour_coordinate)

        tile = Tile(
            coordinate=coordinate,
            environment=environment,
            neighbours=neighbours,
        )

        tiles[coordinate] = tile

    board = Board(tiles=tiles)

    if not board.is_connected():
        raise ValueError("Saved board is disconnected.")

    for coordinate, tile in board.tiles.items():

        for neighbour in tile.neighbours.values():

            if neighbour not in board.tiles:
                raise ValueError(
                    f"Tile {coordinate} references "
                    f"non-existent neighbour {neighbour}."
                )

    return board


# --------------------------------------------------
# PLAYER CREATION
# --------------------------------------------------

def create_player(
    player_number,
    player_name,
    lineage_name,
    starting_location,
    starting_atp,
    game_random,
    mutation_config,
    atp_multiplier,
    necrosis_engine,
    player_type="human",
    bot_strategy="random",
):

    player_id = f"P{player_number}"
    bacterium_id = f"B{player_number}"
    lineage_id = f"L{player_number:03d}"

    # ----------------------------------------------
    # CREATE INDEPENDENT TRAITS
    # ----------------------------------------------

    nutritional_strategy = NutritionalStrategy(
        energy_source=game_random.choice(list(EnergySource)),
        carbon_source=game_random.choice(list(CarbonSource)),
        electron_donor=game_random.choice(list(ElectronDonor)),
    )

    traits = TraitSet(
        nutritional_strategy=nutritional_strategy,
        respiration_strategy=game_random.choice(
            list(RespirationStrategy)
        ),
        movement_strategy=game_random.choice(
            list(MovementStrategy)
        ),
    )

    # ----------------------------------------------
    # CREATE BACTERIUM
    # ----------------------------------------------

    bacterium = Bacterium(
        bacterium_id=bacterium_id,
        name=f"{player_name}'s Bacterium",
        atp=starting_atp,
        location=starting_location,
        traits=traits,
        created_turn=0,
    )

    # ----------------------------------------------
    # CREATE LINEAGE
    # ----------------------------------------------

    lineage = Lineage(
        lineage_id=lineage_id,
        name=lineage_name,
        founder_id=bacterium_id,
        created_turn=0,
    )

    # ----------------------------------------------
    # CREATE INDEPENDENT RANDOM SEEDS
    # ----------------------------------------------

    mutation_seed = game_random.getrandbits(64)
    movement_seed = game_random.getrandbits(64)
    controller_seed = game_random.getrandbits(64)

    # ----------------------------------------------
    # CREATE INDEPENDENT ENGINES
    # ----------------------------------------------

    mutation_engine = MutationEngine(
        seed=mutation_seed,
        config_data={
            "mutation": mutation_config
        },
    )

    movement_engine = MovementEngine(
        seed=movement_seed,
        mutation_engine=mutation_engine,
        necrosis_engine=necrosis_engine,
    )

    # ----------------------------------------------
    # CREATE CONTROLLER
    # ----------------------------------------------

    if player_type == "human":

        controller = HumanPlayer(
            player_id=player_id,
            name=player_name,
        )

    elif player_type == "bot":

        controller = BotPlayer(
            player_id=player_id,
            name=player_name,
            strategy=bot_strategy,
            seed=controller_seed,
        )

        controller.strategy.atp_multiplier = atp_multiplier

    else:

        raise ValueError(
            f"Unknown player type: {player_type}"
        )

    return GamePlayer(
        player_id=player_id,
        name=player_name,
        bacterium=bacterium,
        lineage=lineage,
        controller=controller,
        mutation_engine=mutation_engine,
        movement_engine=movement_engine,
    )


# --------------------------------------------------
# PLAYER RESTORATION
# --------------------------------------------------

def restore_player(
    player_data,
    mutation_config,
    atp_multiplier,
    necrosis_engine,
):

    if not isinstance(player_data, dict):
        raise ValueError("Invalid player data in save file.")

    required_fields = {
        "player_id",
        "name",
        "bacterium",
        "lineage",
        "mutation_engine",
        "movement_engine",
    }

    missing_fields = required_fields - set(player_data)

    if missing_fields:
        raise ValueError(
            f"Player save is missing fields: {missing_fields}"
        )

    player_id = player_data["player_id"]
    player_name = player_data["name"]

    bacterium = Bacterium.from_save_state(
        player_data["bacterium"]
    )

    lineage_data = player_data["lineage"]

    lineage = Lineage(
        lineage_id=lineage_data["lineage_id"],
        name=lineage_data["name"],
        founder_id=lineage_data["founder_id"],
        created_turn=lineage_data["created_turn"],
    )

    lineage.load_save_state(lineage_data)

    # ----------------------------------------------
    # RESTORE MUTATION ENGINE
    # ----------------------------------------------

    mutation_engine = MutationEngine(
        seed=0,
        config_data={
            "mutation": mutation_config
        },
    )

    mutation_engine.load_save_state(
        player_data["mutation_engine"]
    )

    # ----------------------------------------------
    # RESTORE MOVEMENT ENGINE
    # ----------------------------------------------

    movement_engine = MovementEngine(
        seed=0,
        mutation_engine=mutation_engine,
        necrosis_engine=necrosis_engine,
    )

    movement_engine.load_save_state(
        player_data["movement_engine"]
    )

    # ----------------------------------------------
    # RESTORE CONTROLLER
    # ----------------------------------------------

    controller_data = player_data.get(
        "controller",
        {},
    )

    if not isinstance(controller_data, dict):
        raise ValueError("Invalid controller data in save file.")

    player_type = controller_data.get(
        "player_type",
        "human",
    )

    if player_type == "human":

        controller = HumanPlayer(
            player_id=player_id,
            name=player_name,
        )

    elif player_type == "bot":

        bot_strategy = controller_data.get(
            "strategy",
            "random",
        )

        bot_seed = controller_data.get("seed")

        if (
            not isinstance(bot_seed, int)
            or isinstance(bot_seed, bool)
        ):
            raise ValueError("Invalid bot seed in save file.")

        controller = BotPlayer(
            player_id=player_id,
            name=player_name,
            strategy=bot_strategy,
            seed=bot_seed,
        )

        controller.strategy.atp_multiplier = atp_multiplier

    else:

        raise ValueError(
            f"Unknown saved player type: {player_type}"
        )

    return GamePlayer(
        player_id=player_id,
        name=player_name,
        bacterium=bacterium,
        lineage=lineage,
        controller=controller,
        mutation_engine=mutation_engine,
        movement_engine=movement_engine,
    )


# --------------------------------------------------
# SAVE DATA VALIDATION
# --------------------------------------------------

def validate_loaded_game(save_data, game_config):

    if not isinstance(save_data, dict):
        raise ValueError("Invalid multiplayer save data.")

    if save_data.get("schema_version") != 2:
        raise ValueError(
            "This save is not a multiplayer save "
            "with schema version 2."
        )

    player_count = game_config["game"]["player_count"]
    max_turns = game_config["game"]["max_turns"]

    # ----------------------------------------------
    # VALIDATE COMMON WORLD SEED
    # ----------------------------------------------

    seed = game_config["game"].get("seed")

    if (
        not isinstance(seed, int)
        or isinstance(seed, bool)
        or not 0 <= seed <= MAX_SEED
    ):
        raise ValueError(
            "Invalid or missing world generation seed in save."
        )

    # ----------------------------------------------
    # VALIDATE ROUND
    # ----------------------------------------------

    round_number = save_data.get("round")

    if (
        not isinstance(round_number, int)
        or isinstance(round_number, bool)
        or not 1 <= round_number <= max_turns
    ):
        raise ValueError(
            "Invalid round number in save file."
        )

    # ----------------------------------------------
    # VALIDATE ACTIVE PLAYER INDEX
    # ----------------------------------------------

    current_player_index = save_data.get(
        "current_player_index"
    )

    if (
        not isinstance(current_player_index, int)
        or isinstance(current_player_index, bool)
        or not 0 <= current_player_index < player_count
    ):
        raise ValueError(
            "Invalid current player index in save file."
        )

    # ----------------------------------------------
    # VALIDATE PLAYER LIST
    # ----------------------------------------------

    player_data = save_data.get("players")

    if not isinstance(player_data, list):
        raise ValueError(
            "Saved player list is missing or invalid."
        )

    if len(player_data) != player_count:
        raise ValueError(
            "Saved player count does not match game configuration."
        )

    if not PLAYER_COUNT_MIN <= len(player_data) <= PLAYER_COUNT_MAX:
        raise ValueError(
            "Saved player count must be between 2 and 4."
        )

    player_ids = [
        item.get("player_id")
        for item in player_data
        if isinstance(item, dict)
    ]

    if len(player_ids) != player_count:
        raise ValueError(
            "One or more player records are invalid."
        )

    if len(set(player_ids)) != player_count:
        raise ValueError(
            "Duplicate player IDs found in save file."
        )

    # ----------------------------------------------
    # VALIDATE BOARD
    # ----------------------------------------------

    board = deserialize_board(
        save_data.get("board")
    )

    if len(board) < player_count:
        raise ValueError(
            "Saved board does not contain enough tiles "
            "for the configured players."
        )

    # ----------------------------------------------
    # VALIDATE CONFIGURATION CONSISTENCY
    # ----------------------------------------------

    if len(board) != game_config["game"]["map_size"]:
        raise ValueError(
            "Saved board size does not match game configuration."
        )

    return board


# --------------------------------------------------
# SAVE GAME DATA
# --------------------------------------------------

def create_save_data(
    game_config,
    round_number,
    current_player_index,
    board,
    players,
):

    return {
        "schema_version": 2,

        "game_config": deepcopy(game_config),

        "round": round_number,
        "current_player_index": current_player_index,

        "board": serialize_board(board),

        "players": [
            player.get_save_state()
            for player in players
        ],
    }


# --------------------------------------------------
# MOVEMENT AND MUTATION
# --------------------------------------------------

def process_player_movement(
    player,
    board,
    round_number,
):

    bacterium = player.bacterium

    slow_print(
        f"\n========== {player.name.upper()}'S TURN =========="
    )

    slow_print(f"Starting ATP: {bacterium.atp:.2f}")
    slow_print(f"Location: {bacterium.location}")

    pause()

    choices = player.controller.choose_movement(
        bacterium,
        board,
    )

    event = player.movement_engine.move(
        bacterium,
        board,
        turn=round_number,
        **choices,
    )

    # ----------------------------------------------
    # RECORD MUTATION EVENTS
    # ----------------------------------------------

    for mutation_event in event.mutation_results:

        player.lineage.record_mutation(
            mutation_event
        )

    # ----------------------------------------------
    # MOVEMENT RESULTS
    # ----------------------------------------------

    slow_print("\n========== MOVEMENT RESULT ==========")

    slow_print(f"Action: {event.action}")
    slow_print(f"Moved: {event.moved}")
    slow_print(f"Starting position: {event.start}")
    slow_print(f"Ending position: {event.end}")

    pause()

    for detail in event.details:

        slow_print(detail)
        pause(0.3)

    # ----------------------------------------------
    # UPDATED STATUS
    # ----------------------------------------------

    slow_print("\n========== UPDATED STATUS ==========")

    display_player_status(player)


# --------------------------------------------------
# TURN MANAGEMENT
# --------------------------------------------------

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
# GAME SUMMARY
# --------------------------------------------------

def display_game_summary(
    players,
    round_number,
    max_turns,
):

    slow_print("\n========== GAME ENDED ==========")

    display_scoreboard(
        players,
        round_number,
    )

    survivors = [
        player
        for player in players
        if player.alive
    ]

    if len(survivors) == 1:

        winner = survivors[0]

        slow_print("\n========== WINNER ==========")
        slow_print(f"Winner: {winner.name}")
        slow_print(f"Lineage: {winner.lineage.name}")
        slow_print(f"Bacterium: {winner.bacterium.name}")
        slow_print(f"Final ATP: {winner.bacterium.atp:.2f}")

    elif len(survivors) == 0:

        slow_print("\nAll bacteria have been eliminated.")
        slow_print("The game ended in a draw.")

    else:

        slow_print("\nMaximum round limit reached.")

        slow_print("\nSurviving players:")

        for player in survivors:

            slow_print(
                f"{player.name}: "
                f"{player.bacterium.atp:.2f} ATP"
            )

    slow_print("\n========== LINEAGE HISTORIES ==========")

    for player in players:

        slow_print(f"\n{player.name}")
        display_lineage(player.lineage)

        if player.bacterium.death_reason:
            slow_print(
                f"Death reason: "
                f"{player.bacterium.death_reason}"
            )


# --------------------------------------------------
# SEED MANAGEMENT
# --------------------------------------------------

def prepare_game_seed(game_config):

    game_section = game_config.get("game")

    if not isinstance(game_section, dict):
        raise ValueError("Game configuration is invalid.")

    seed = game_section.get("seed")

    if seed is None:

        seed = random.SystemRandom().randint(
            0,
            MAX_SEED,
        )

        game_section["seed"] = seed

    if (
        not isinstance(seed, int)
        or isinstance(seed, bool)
        or not 0 <= seed <= MAX_SEED
    ):
        raise ValueError(
            "World generation seed must be an integer "
            f"between 0 and {MAX_SEED}."
        )

    return seed


# --------------------------------------------------
# MAIN GAME
# --------------------------------------------------

def main(game_config=None, save_data=None):

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    if save_data is not None:

        if not isinstance(save_data, dict):
            raise ValueError("Invalid save data.")

        if save_data.get("schema_version") != 2:
            raise ValueError(
                "This save is not a multiplayer save "
                "with schema version 2."
            )

        game_config = save_data.get("game_config")

        if not isinstance(game_config, dict):
            raise ValueError(
                "Saved game configuration is missing or invalid."
            )

    elif game_config is None:

        raise ValueError(
            "Game configuration was not provided."
        )

    game_config = deepcopy(game_config)

    if save_data is None:
        seed = prepare_game_seed(game_config)

    else:
        seed = game_config.get("game", {}).get("seed")

    validate_game_config(game_config)

    mode = game_config["mode"]

    map_size = game_config["game"]["map_size"]
    starting_atp = game_config["game"]["starting_atp"]
    max_turns = game_config["game"]["max_turns"]
    player_count = game_config["game"]["player_count"]

    mutation_config = game_config["mutation"]

    atp_multiplier = (
        game_config["environmental_effect"]
        ["atp_fitness_multiplier"]
    )

    if not PLAYER_COUNT_MIN <= player_count <= PLAYER_COUNT_MAX:
        raise ValueError(
            "Player count must be between 2 and 4."
        )

    if map_size < player_count:
        raise ValueError(
            "Map size must be at least equal to the number of players."
        )

    # --------------------------------------------------
    # INITIALIZE SHARED SYSTEMS
    # --------------------------------------------------

    environmental_engine = EnvironmentalEffectEngine()
    environmental_engine.multiplier = atp_multiplier

    # Shared survival engine used by environmental effects
    # and every player's movement engine.
    necrosis_engine = NecrosisEngine()

    renderer = BoardRenderer()
    game_menu = GameMenu()
    save_manager = SaveManager()

    # --------------------------------------------------
    # NEW GAME
    # --------------------------------------------------

    if save_data is None:

        slow_print("\n========== GENERATING WORLD ==========")

        map_generator = MapGenerator(seed=seed)

        game_random = random.Random(seed)

        slow_print(f"World generation seed: {seed}")

        board = map_generator.generate(
            tile_count=map_size
        )

        # ----------------------------------------------
        # DISTINCT STARTING LOCATIONS
        # ----------------------------------------------

        starting_locations = game_random.sample(
            list(board.tiles.keys()),
            player_count,
        )

        # ----------------------------------------------
        # CREATE PLAYERS
        # ----------------------------------------------

        players = []

        for index in range(player_count):

            player_number = index + 1

            player_name = create_player_name(
                player_number
            )

            player_type = choose_player_type(
                player_name
            )

            bot_strategy = "random"

            if player_type == "bot":
                bot_strategy = choose_bot_strategy()

            lineage_name = create_lineage_name(
                player_name
            )

            player = create_player(
                player_number=player_number,
                player_name=player_name,
                lineage_name=lineage_name,
                starting_location=starting_locations[index],
                starting_atp=starting_atp,
                game_random=game_random,
                mutation_config=mutation_config,
                atp_multiplier=atp_multiplier,
                necrosis_engine=necrosis_engine,
                player_type=player_type,
                bot_strategy=bot_strategy,
            )

            players.append(player)

        round_number = 1
        current_player_index = 0

    # --------------------------------------------------
    # LOAD GAME
    # --------------------------------------------------

    else:

        slow_print("\nRestoring multiplayer game...")

        board = validate_loaded_game(
            save_data,
            game_config,
        )

        round_number = save_data["round"]

        current_player_index = save_data[
            "current_player_index"
        ]

        players = [
            restore_player(
                player_data,
                mutation_config,
                atp_multiplier,
                necrosis_engine,
            )
            for player_data in save_data["players"]
        ]

        # ----------------------------------------------
        # VALIDATE PLAYER LOCATIONS
        # ----------------------------------------------

        for player in players:

            if player.bacterium.location not in board.tiles:
                raise ValueError(
                    f"{player.name}'s bacterium is located "
                    f"outside the saved board: "
                    f"{player.bacterium.location}"
                )

    # --------------------------------------------------
    # INITIAL NECROSIS CHECK
    # --------------------------------------------------

    for player in players:

        if not necrosis_engine.evaluate(player.bacterium):

            slow_print(
                f"\n{player.name}'s bacterium is eliminated: "
                f"{player.bacterium.death_reason}"
            )

    # --------------------------------------------------
    # INITIAL GAME DISPLAY
    # --------------------------------------------------

    slow_print("\n========== BACTERIAL EVOLUTION ==========")
    slow_print(f"Game mode: {mode}")
    slow_print(f"Players: {player_count}")
    slow_print(f"Map size: {map_size}")
    slow_print(f"Maximum rounds: {max_turns}")
    slow_print(f"World seed: {seed}")

    pause()

    for player in players:

        slow_print("\n========== PLAYER ==========")

        player.controller.display_identity()

        display_lineage(player.lineage)

        slow_print(
            f"\nBacterium: {player.bacterium.name}"
        )

        slow_print(
            f"Starting ATP: {player.bacterium.atp}"
        )

        slow_print(
            f"Starting location: "
            f"{player.bacterium.location}"
        )

        slow_print("\nInitial traits:")
        display_traits(player.bacterium)

        if not player.alive:
            slow_print(
                f"Status: ELIMINATED "
                f"({player.bacterium.death_reason})"
            )

        pause()

    renderer.render(
        board,
        [player.bacterium for player in players],
    )

    # --------------------------------------------------
    # GAME LOOP
    # --------------------------------------------------

    try:

        while (
            round_number <= max_turns
            and sum(player.alive for player in players) > 1
        ):

            player = players[current_player_index]

            # ------------------------------------------
            # SKIP ELIMINATED PLAYERS
            # ------------------------------------------

            if not player.alive:

                slow_print(
                    f"\nSkipping {player.name}: "
                    "their bacterium has been eliminated."
                )

                round_number, current_player_index = advance_turn(
                    round_number,
                    current_player_index,
                    player_count,
                )

                continue

            # ------------------------------------------
            # PLAYER TURN
            # ------------------------------------------

            slow_print(
                f"\n\n========== ROUND {round_number} =========="
            )

            slow_print(
                f"========== {player.name.upper()} =========="
            )

            pause()

            # ------------------------------------------
            # ENVIRONMENTAL EFFECT
            # ------------------------------------------

            current_tile = board.get_tile(
                player.bacterium.location
            )

            if current_tile is None:
                raise ValueError(
                    f"{player.name}'s bacterium is not "
                    f"on the board: {player.bacterium.location}"
                )

            slow_print(
                f"\nStarting ATP: {player.bacterium.atp:.2f}"
            )

            slow_print(
                f"Location: {player.bacterium.location}"
            )

            slow_print(
                f"Environment: {current_tile.environment.name}"
            )

            environmental_event = environmental_engine.evaluate(
                player.bacterium,
                current_tile.environment,
            )

            if environmental_event:

                slow_print("\nTrait fitness:")

                for category, fitness in (
                    environmental_event.trait_fitness.items()
                ):

                    slow_print(
                        f"{category}: {fitness:+d}"
                    )

                slow_print(
                    f"Total fitness: "
                    f"{environmental_event.total_fitness:+d}"
                )

                slow_print(
                    f"ATP adjustment: "
                    f"{environmental_event.atp_adjustment:+.2f}"
                )

                slow_print(
                    f"Actual ATP change: "
                    f"{environmental_event.actual_atp_change:+.2f}"
                )

            slow_print(
                f"ATP after environmental effect: "
                f"{player.bacterium.atp:.2f}"
            )

            # ------------------------------------------
            # ENVIRONMENTAL NECROSIS CHECK
            # ------------------------------------------

            if not necrosis_engine.evaluate(player.bacterium):

                slow_print(
                    f"\n{player.name}'s bacterium died "
                    f"from environmental ATP changes."
                )

                slow_print(
                    f"Death reason: "
                    f"{player.bacterium.death_reason}"
                )

            pause()

            # ------------------------------------------
            # MOVEMENT
            # ------------------------------------------

            if player.alive:

                renderer.render(
                    board,
                    [p.bacterium for p in players],
                )

                process_player_movement(
                    player,
                    board,
                    round_number,
                )

            # ------------------------------------------
            # ELIMINATION
            # ------------------------------------------

            if not player.alive:

                slow_print(
                    f"\n{player.name} has been eliminated."
                )

            # ------------------------------------------
            # UPDATE BOARD
            # ------------------------------------------

            renderer.render(
                board,
                [p.bacterium for p in players],
            )

            display_scoreboard(
                players,
                round_number,
            )

            # ------------------------------------------
            # ADVANCE TURN
            # ------------------------------------------

            round_number, current_player_index = advance_turn(
                round_number,
                current_player_index,
                player_count,
            )

            # ------------------------------------------
            # CHECK WIN CONDITION
            # ------------------------------------------

            if sum(player.alive for player in players) <= 1:
                break

            # ------------------------------------------
            # CHECK ROUND LIMIT
            # ------------------------------------------

            if round_number > max_turns:
                break

            # ------------------------------------------
            # GAME MENU
            # ------------------------------------------

            action, save_name = game_menu.display()

            if action == "save_exit":

                save_data = create_save_data(
                    game_config=game_config,
                    round_number=round_number,
                    current_player_index=current_player_index,
                    board=board,
                    players=players,
                )

                save_manager.save_game(
                    save_name,
                    save_data,
                )

                slow_print(
                    f"\nGame saved successfully: {save_name}"
                )

                return

            pause()

        # --------------------------------------------------
        # GAME END CONDITIONS
        # --------------------------------------------------

        if round_number > max_turns:

            slow_print(
                "\nMaximum round limit reached."
            )

        elif sum(player.alive for player in players) <= 1:

            slow_print(
                "\nThe game has ended because only "
                "one or zero bacteria remain."
            )

    except (KeyboardInterrupt, EOFError):

        print("\n\nGame stopped by player.")
        return

    # --------------------------------------------------
    # GAME SUMMARY
    # --------------------------------------------------

    pause()

    completed_round = min(round_number, max_turns)

    display_game_summary(
        players,
        completed_round,
        max_turns,
    )


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    menu = StartupMenu()

    action, selection = menu.display()

    # ----------------------------------------------
    # NEW GAME
    # ----------------------------------------------

    if action == "new":

        from config.game_config import create_game_config

        game_config = create_game_config(
            player_count=selection,
        )

        main(
            game_config=game_config,
        )

    # ----------------------------------------------
    # LOAD GAME
    # ----------------------------------------------

    elif action == "load":

        save_manager = SaveManager()

        try:

            saved_file = save_manager.load_game(
                selection
            )

            main(
                save_data=saved_file["game_data"],
            )

        except (
            ValueError,
            KeyError,
            FileNotFoundError,
            TypeError,
        ) as error:

            print(
                f"\nUnable to load game: {error}"
            )

    # ----------------------------------------------
    # EXIT
    # ----------------------------------------------

    elif action == "exit":

        print("\nGoodbye!")
