
import random

from world.map_generator import MapGenerator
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
from mechanics.environmental_effect import EnvironmentalEffectEngine
from players.human import HumanPlayer
from interface.board_renderer import BoardRenderer


# -----------------------------
# GAME SETTINGS
# -----------------------------

SEED = None
MAP_SIZE = 30
STARTING_ATP = 100
MAX_TURNS = 100

ATP_FITNESS_MULTIPLIER = 2.0


def display_traits(bacterium):

    nutritional = bacterium.traits.nutritional_strategy

    print(f"Energy source: {nutritional.energy_source.name}")
    print(f"Carbon source: {nutritional.carbon_source.name}")
    print(f"Electron donor: {nutritional.electron_donor.name}")
    print(f"Movement: {bacterium.traits.movement_strategy.name}")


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

    environmental_engine = EnvironmentalEffectEngine(
        multiplier=ATP_FITNESS_MULTIPLIER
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
    display_traits(bacterium)

    renderer.render(board, bacterium)

    # -----------------------------
    # GAME LOOP
    # -----------------------------

    turn = 1

    try:

        while turn <= MAX_TURNS and bacterium.alive:

            print(f"\n========== TURN {turn} ==========")

            print(f"\nStarting ATP: {bacterium.atp}")
            print(f"Location: {bacterium.location}")

            # -----------------------------
            # ENVIRONMENTAL FITNESS
            # -----------------------------

            current_tile = board.get_tile(bacterium.location)

            print("\n========== ENVIRONMENTAL EFFECT ==========")

            print(f"Environment: {current_tile.environment.name}")

            environmental_event = environmental_engine.evaluate(
                bacterium,
                current_tile.environment,
            )

            if environmental_event:

                print("\nTrait fitness:")

                for category, fitness in environmental_event.trait_fitness.items():
                    print(f"{category}: {fitness:+d}")

                print(
                    f"\nTotal fitness: "
                    f"{environmental_event.total_fitness:+d}"
                )

                print(
                    f"ATP multiplier: "
                    f"{environmental_event.multiplier}"
                )

                print(
                    f"ATP adjustment: "
                    f"{environmental_event.atp_adjustment:+.2f}"
                )

                print(
                    f"Actual ATP change: "
                    f"{environmental_event.actual_atp_change:+.2f}"
                )

            print(f"ATP after environmental effect: {bacterium.atp}")

            # Check survival before movement
            if not bacterium.alive:
                print("\nBacterium died from ATP depletion.")
                break

            # -----------------------------
            # DISPLAY CURRENT MAP
            # -----------------------------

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

            # -----------------------------
            # UPDATED BACTERIUM STATUS
            # -----------------------------

            print("\n========== UPDATED STATUS ==========")

            print(f"ATP: {bacterium.atp}")
            print(f"Location: {bacterium.location}")
            print(f"Alive: {bacterium.alive}")

            print("\nCurrent traits:")
            display_traits(bacterium)

            renderer.render(board, bacterium)

            if not bacterium.alive:
                print("\nBacterium died.")
                break

            turn += 1

        if turn > MAX_TURNS:
            print("\nMaximum turn limit reached.")

    except (KeyboardInterrupt, EOFError):
        print("\n\nGame stopped by player.")

    # -----------------------------
    # GAME SUMMARY
    # -----------------------------

    print("\n========== GAME ENDED ==========")

    print(f"Turns completed: {turn if not bacterium.alive else turn - 1}")
    print(f"Final ATP: {bacterium.atp}")
    print(f"Final location: {bacterium.location}")
    print(f"Alive: {bacterium.alive}")

    if bacterium.death_reason:
        print(f"Death reason: {bacterium.death_reason}")


if __name__ == "__main__":
    main()
