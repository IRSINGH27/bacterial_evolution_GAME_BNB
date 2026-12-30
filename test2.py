from copy import deepcopy

from config.game_config import create_game_config
from organisms.environmental_fitness import (
    copy_environmental_fitness,
    validate_fitness_signs,
)
from organisms.traits import EnergySource
from world.environment import Environment
from simulation.simulation_game import SimulationGame


config = create_game_config(
    player_count=2,
)

baseline = copy_environmental_fitness()
candidate = copy_environmental_fitness()

# Modify one positive fitness value.
candidate[Environment.OPEN_OCEAN][EnergySource][
    EnergySource.PHOTOTROPHY
] = 1.5

# Confirm sign constraints.
assert validate_fitness_signs(candidate)

# Create a simulation using the candidate.
game = SimulationGame(
    game_config=config,
    bot_strategies=["random", "survival"],
    seed=42,
    fitness_table=candidate,
)

# Check that the candidate reaches both engines.
assert (
    game.environmental_engine.fitness_table[
        Environment.OPEN_OCEAN
    ][EnergySource][EnergySource.PHOTOTROPHY]
    == 1.5
)

for player in game.players:
    assert (
        player.controller.strategy.fitness_table[
            Environment.OPEN_OCEAN
        ][EnergySource][EnergySource.PHOTOTROPHY]
        == 1.5
    )

# Confirm the global baseline was not modified.
assert (
    baseline[Environment.OPEN_OCEAN][EnergySource][
        EnergySource.PHOTOTROPHY
    ]
    == 1.0
)

results = game.run()

print("\nSimulation completed:", results["completed"])
print("Rounds completed:", results["rounds_completed"])

for player_id, player in results["players"].items():

    metrics = player["metrics"]

    print(f"\n{player_id}")
    print("Survived:", metrics["final_alive"])
    print("Mutations:", metrics["mutations"])
    print(
        "Categories selected:",
        metrics["mutation_categories_selected"],
    )
    print(
        "Actual trait changes:",
        metrics["actual_trait_changes"],
    )