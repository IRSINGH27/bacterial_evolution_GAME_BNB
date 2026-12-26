
import random

from world.map_generator import MapGenerator
from world.environment import Environment
from organisms.bacterium import Bacterium
from organisms.traits import (
    EnergySource,
    CarbonSource,
    ElectronDonor,
    MovementStrategy,
    NutritionalStrategy,
    TraitSet,
)
from organisms.mutation import MutationEngine
from mechanics.movement import MovementEngine
from players.human import HumanPlayer
from interface.board_renderer import BoardRenderer


# -----------------------------
# GAME SETTINGS
# -----------------------------

SEED = 42
MAP_SIZE = 30
STARTING_ATP = 100


def main():

    random.seed(SEED)

    # -----------------------------
    # GENERATE WORLD
    # -----------------------------

    map_generator = MapGenerator(seed=SEED)

    board = map_generator.generate(
        tile_count=MAP_SIZE,
        environment_weights={
            "deep_sea": 1,
            "open_ocean": 1,
            "island": 1,
        }
    )

    # -----------------------------
    # CREATE BACTERIUM
    # -----------------------------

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
        movement_strategy=random.choice(list(MovementStrategy)),
    )

    bacterium = Bacterium(
        bacterium_id="B1",
        name="Human Bacterium",
        atp=STARTING_ATP,
        location=starting_location,
        traits=traits,
    )

    # -----------------------------
    # INITIALIZE GAME SYSTEMS
    # -----------------------------

    mutation_engine = MutationEngine(seed=SEED)

    movement_engine = MovementEngine(
        seed=SEED,
        mutation_engine=mutation_engine,
    )

    human_player = HumanPlayer()
    renderer = BoardRenderer()

    # -----------------------------
    # INITIAL GAME DISPLAY
    # -----------------------------

    print("\n========== BACTERIAL EVOLUTION ==========")

    print(f"\nBacterium: {bacterium.name}")
    print(f"ATP: {bacterium.atp}")
    print(f"Starting location: {bacterium.location}")

    print("\nInitial traits:")
    print(f"Energy source: {traits.nutritional_strategy.energy_source.name}")
    print(f"Carbon source: {traits.nutritional_strategy.carbon_source.name}")
    print(f"Electron donor: {traits.nutritional_strategy.electron_donor.name}")
    print(f"Movement: {traits.movement_strategy.name}")

    renderer.render(board, bacterium)

    # -----------------------------
    # HUMAN MOVEMENT
    # -----------------------------

    print("\n========== YOUR TURN ==========")

    choices = human_player.choose_movement(
        bacterium,
        board
    )

    event = movement_engine.move(
        bacterium,
        board,
        **choices
    )

    # -----------------------------
    # MOVEMENT RESULTS
    # -----------------------------

    print("\n========== MOVEMENT RESULT ==========")

    print(f"Action: {event.action}")
    print(f"Moved: {event.moved}")
    print(f"Starting position: {event.start}")
    print(f"Ending position: {event.end}")

    for detail in event.details:
        print(detail)

    renderer.render(board, bacterium)

    # -----------------------------
    # UPDATED BACTERIUM STATUS
    # -----------------------------

    print("\n========== UPDATED STATUS ==========")

    print(f"ATP: {bacterium.atp}")
    print(f"Location: {bacterium.location}")
    print(f"Alive: {bacterium.alive}")

    print("\nCurrent traits:")
    print(f"Energy source: {bacterium.traits.nutritional_strategy.energy_source.name}")
    print(f"Carbon source: {bacterium.traits.nutritional_strategy.carbon_source.name}")
    print(f"Electron donor: {bacterium.traits.nutritional_strategy.electron_donor.name}")
    print(f"Movement: {bacterium.traits.movement_strategy.name}")

    # -----------------------------
    # UPDATED WORLD MAP
    # -----------------------------

    # print("\n========== UPDATED WORLD ==========")

    # renderer.render(board, bacterium)


if __name__ == "__main__":
    main()
