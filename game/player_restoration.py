
from organisms.bacterium import Bacterium
from organisms.lineage import Lineage
from organisms.mutation import MutationEngine

from mechanics.movement import MovementEngine

from players.human import HumanPlayer
from players.bot import BotPlayer

from game.player_factory import GamePlayer


def restore_player(
    player_data,
    mutation_config,
    atp_multiplier,
    necrosis_engine,
):

    if not isinstance(player_data, dict):
        raise ValueError(
            "Invalid player data in save file."
        )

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

    mutation_engine = MutationEngine(
        seed=0,
        config_data={
            "mutation": mutation_config
        },
    )

    mutation_engine.load_save_state(
        player_data["mutation_engine"]
    )

    movement_engine = MovementEngine(
        seed=0,
        mutation_engine=mutation_engine,
        necrosis_engine=necrosis_engine,
    )

    movement_engine.load_save_state(
        player_data["movement_engine"]
    )

    controller_data = player_data.get(
        "controller",
        {},
    )

    if not isinstance(controller_data, dict):
        raise ValueError(
            "Invalid controller data in save file."
        )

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
            raise ValueError(
                "Invalid bot seed in save file."
            )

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
