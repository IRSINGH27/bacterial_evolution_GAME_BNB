
from dataclasses import dataclass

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

from players.human import HumanPlayer
from players.bot import BotPlayer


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
# PLAYER FACTORY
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
    fitness_table=None,
):

    player_id = f"P{player_number}"
    bacterium_id = f"B{player_number}"
    lineage_id = f"L{player_number:03d}"

    # --------------------------------------------------
    # TRAITS
    # --------------------------------------------------

    nutritional_strategy = NutritionalStrategy(
        energy_source=game_random.choice(
            list(EnergySource)
        ),
        carbon_source=game_random.choice(
            list(CarbonSource)
        ),
        electron_donor=game_random.choice(
            list(ElectronDonor)
        ),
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

    # --------------------------------------------------
    # BACTERIUM AND LINEAGE
    # --------------------------------------------------

    bacterium = Bacterium(
        bacterium_id=bacterium_id,
        name=f"{player_name}'s Bacterium",
        atp=starting_atp,
        location=starting_location,
        traits=traits,
        created_turn=0,
    )

    lineage = Lineage(
        lineage_id=lineage_id,
        name=lineage_name,
        founder_id=bacterium_id,
        created_turn=0,
    )

    # --------------------------------------------------
    # RANDOM SEEDS
    # --------------------------------------------------

    mutation_seed = game_random.getrandbits(64)
    movement_seed = game_random.getrandbits(64)
    controller_seed = game_random.getrandbits(64)

    # --------------------------------------------------
    # ENGINES
    # --------------------------------------------------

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

    # --------------------------------------------------
    # CONTROLLER
    # --------------------------------------------------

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
            fitness_table=fitness_table,
        )

        controller.strategy.atp_multiplier = atp_multiplier

    else:

        raise ValueError(
            f"Unknown player type: {player_type}"
        )

    # --------------------------------------------------
    # RETURN PLAYER
    # --------------------------------------------------

    return GamePlayer(
        player_id=player_id,
        name=player_name,
        bacterium=bacterium,
        lineage=lineage,
        controller=controller,
        mutation_engine=mutation_engine,
        movement_engine=movement_engine,
    )
