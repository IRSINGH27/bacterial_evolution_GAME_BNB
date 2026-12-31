
from copy import deepcopy

from world.board import Board
from world.tile import Tile
from world.environment import EnvironmentData


PLAYER_COUNT_MIN = 2
PLAYER_COUNT_MAX = 4

CURRENT_GAME_SCHEMA = 3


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
# SAVE VALIDATION
# --------------------------------------------------

def validate_loaded_game(save_data, game_config):

    if not isinstance(save_data, dict):
        raise ValueError("Invalid multiplayer save data.")

    schema_version = save_data.get("schema_version")

    if schema_version not in (2, 3):
        raise ValueError(
            f"Unsupported multiplayer save schema: {schema_version}"
        )

    if not isinstance(game_config, dict):
        raise ValueError("Invalid saved game configuration.")

    game_section = game_config.get("game")

    if not isinstance(game_section, dict):
        raise ValueError("Invalid game configuration section.")

    player_count = game_section.get("player_count")
    max_turns = game_section.get("max_turns")
    map_size = game_section.get("map_size")
    seed = game_section.get("seed")

    if (
        not isinstance(player_count, int)
        or isinstance(player_count, bool)
        or not PLAYER_COUNT_MIN <= player_count <= PLAYER_COUNT_MAX
    ):
        raise ValueError("Invalid player count in saved configuration.")

    if (
        not isinstance(max_turns, int)
        or isinstance(max_turns, bool)
        or max_turns < 1
    ):
        raise ValueError("Invalid maximum round count in saved configuration.")

    if (
        not isinstance(map_size, int)
        or isinstance(map_size, bool)
        or map_size < player_count
    ):
        raise ValueError("Invalid map size in saved configuration.")

    if (
        not isinstance(seed, int)
        or isinstance(seed, bool)
        or not 0 <= seed <= 2**32 - 1
    ):
        raise ValueError(
            "Invalid or missing world generation seed in save."
        )

    # ----------------------------------------------
    # ROUND AND PLAYER INDEX
    # ----------------------------------------------

    round_number = save_data.get("round")

    if (
        not isinstance(round_number, int)
        or isinstance(round_number, bool)
        or not 1 <= round_number <= max_turns
    ):
        raise ValueError("Invalid round number in save file.")

    current_player_index = save_data.get(
        "current_player_index"
    )

    if (
        not isinstance(current_player_index, int)
        or isinstance(current_player_index, bool)
        or not 0 <= current_player_index < player_count
    ):
        raise ValueError("Invalid current player index in save file.")

    # ----------------------------------------------
    # PLAYERS
    # ----------------------------------------------

    player_data = save_data.get("players")

    if not isinstance(player_data, list):
        raise ValueError("Saved player list is missing or invalid.")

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
        raise ValueError("One or more player records are invalid.")

    if len(set(player_ids)) != player_count:
        raise ValueError("Duplicate player IDs found in save file.")

    # ----------------------------------------------
    # BOARD
    # ----------------------------------------------

    board = deserialize_board(
        save_data.get("board")
    )

    if len(board) < player_count:
        raise ValueError(
            "Saved board does not contain enough tiles "
            "for the configured players."
        )

    if len(board) != map_size:
        raise ValueError(
            "Saved board size does not match game configuration."
        )

    # ----------------------------------------------
    # HISTORY
    # ----------------------------------------------

    history_data = save_data.get(
        "history",
        {"events": []},
    )

    if not isinstance(history_data, dict):
        raise ValueError("Invalid game history in save file.")

    if not isinstance(history_data.get("events", []), list):
        raise ValueError(
            "Invalid game history events in save file."
        )

    return board


# --------------------------------------------------
# SAVE DATA CREATION
# --------------------------------------------------

def create_save_data(
    game_config,
    round_number,
    current_player_index,
    board,
    players,
    history,
):

    return {
        "schema_version": CURRENT_GAME_SCHEMA,
        "game_config": deepcopy(game_config),
        "round": round_number,
        "current_player_index": current_player_index,
        "board": serialize_board(board),
        "players": [
            player.get_save_state()
            for player in players
        ],
        "history": history.get_save_state(),
    }
