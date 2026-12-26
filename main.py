
import random
import time

from config.settings import (
    DEFAULT_SEED,
    DEFAULT_MAP_SIZE,
    ATP_FITNESS_MULTIPLIER,
)

from world.map_generator import MapGenerator
from organisms.bacterium import Bacterium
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


# -----------------------------
# GAME SETTINGS
# -----------------------------

SEED = DEFAULT_SEED
MAP_SIZE = DEFAULT_MAP_SIZE

STARTING_ATP = 100
MAX_TURNS = 100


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


def display_traits(bacterium):

    nutritional = bacterium.traits.nutritional_strategy

    slow_print(f"Energy source: {nutritional.energy_source.name}")
    slow_print(f"Carbon source: {nutritional.carbon_source.name}")
    slow_print(f"Electron donor: {nutritional.electron_donor.name}")
    slow_print(
        f"Respiration: {bacterium.traits.respiration_strategy.name}"
    )
    slow_print(f"Movement: {bacterium.traits.movement_strategy.name}")


def main():

    random.seed(SEED)

    # -----------------------------
    # GENERATE WORLD
    # -----------------------------

    map_generator = MapGenerator(seed=SEED)

    board = map_generator.generate(
        tile_count=MAP_SIZE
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
        respiration_strategy=random.choice(
            list(RespirationStrategy)
        ),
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

    environmental_engine = EnvironmentalEffectEngine()

    human_player = HumanPlayer()
    renderer = BoardRenderer()

    # -----------------------------
    # INITIAL GAME DISPLAY
    # -----------------------------

    slow_print("\n========== BACTERIAL EVOLUTION ==========")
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

        while turn <= MAX_TURNS and bacterium.alive:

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
                **choices
            )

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

            renderer.render(board, bacterium)

            if not bacterium.alive:
                slow_print("\nBacterium died.")
                break

            turn += 1

            pause()

        if turn > MAX_TURNS:
            slow_print("\nMaximum turn limit reached.")

    except (KeyboardInterrupt, EOFError):
        print("\n\nGame stopped by player.")

    # -----------------------------
    # GAME SUMMARY
    # -----------------------------

    pause()

    slow_print("\n========== GAME ENDED ==========")

    slow_print(
        f"Turns completed: "
        f"{turn if not bacterium.alive else turn - 1}"
    )
    slow_print(f"Final ATP: {bacterium.atp}")
    slow_print(f"Final location: {bacterium.location}")
    slow_print(f"Alive: {bacterium.alive}")

    if bacterium.death_reason:
        slow_print(f"Death reason: {bacterium.death_reason}")


if __name__ == "__main__":
    main()
