
from OrganismEngine.OrganismEngine import OrganismEngine

from BioModel.MetabolismEngine import MetabolismEngine
from BioModel.LineageTrackEngine import LineageTrackEngine
from BioModel.ReplicationEngine import ReplicationEngine

from PopulationEngine.PopulationEngine import PopulationEngine


# ==================================================
# SIMPLE BOARD FOR TESTING
# ==================================================

class TestTile:

    def __init__(self, neighbours=None):

        self.neighbours = neighbours or {}


class TestBoard:

    def __init__(self, tiles):

        self.tiles = tiles

    def get_tile(self, coordinate):

        return self.tiles.get(coordinate)


# ==================================================
# INITIALIZATION
# ==================================================

organism_engine = OrganismEngine(
    initial_energy=100.0
)

metabolism_engine = MetabolismEngine(
    organism_engine=organism_engine
)

lineage_engine = LineageTrackEngine()

board = TestBoard({

    (0, 0): TestTile({
        "east": (1, 0)
    }),

    (1, 0): TestTile({
        "west": (0, 0)
    })

})

population_engine = PopulationEngine(
    lineage_engine=lineage_engine,
    board=board
)

replication_engine = ReplicationEngine(
    organism_engine=organism_engine,
    metabolism_engine=metabolism_engine,
    lineage_engine=lineage_engine,
    population_engine=population_engine
)


# ==================================================
# CREATE INITIAL ORGANISMS
# ==================================================

organism_a = organism_engine.create_organism()
organism_b = organism_engine.create_organism()

# Give the first organism sufficient energy for replication.
organism_a.energy = 1_000_000.0

population_engine.register_organism(
    organism_a,
    position=(0, 0)
)

population_engine.register_organism(
    organism_b,
    position=(1, 0)
)


# ==================================================
# INITIAL POPULATION
# ==================================================

print("\n========== INITIAL POPULATION ==========")

print(population_engine.get_statistics())

print(
    "Organisms at (0, 0):",
    len(population_engine.get_organisms_at((0, 0)))
)

print(
    "Organisms at (1, 0):",
    len(population_engine.get_organisms_at((1, 0)))
)


# ==================================================
# NEIGHBOUR DETECTION
# ==================================================

print("\n========== NEIGHBOUR DETECTION ==========")

nearby = population_engine.get_nearby_organisms(
    organism_a.organism_id
)

print("Organism A:", organism_a.organism_id)

print(
    "Nearby organisms:",
    [organism.organism_id for organism in nearby]
)

assert organism_b in nearby


# ==================================================
# REPLICATION
# ==================================================

print("\n========== REPLICATION ==========")

replication_report = replication_engine.replicate(
    organism_a,
    "deep_sea"
)

print("Success:", replication_report.success)
print("Reason:", replication_report.reason)

assert replication_report.success

daughter = replication_report.daughter

print("Parent ID:", organism_a.organism_id)
print("Daughter ID:", daughter.organism_id)

print("Daughter generation:", daughter.generation)

print(
    "Parent position:",
    population_engine.get_position(organism_a.organism_id)
)

print(
    "Daughter position:",
    population_engine.get_position(daughter.organism_id)
)

assert (
    population_engine.get_position(daughter.organism_id)
    == population_engine.get_position(organism_a.organism_id)
)


# ==================================================
# POPULATION AFTER REPLICATION
# ==================================================

print("\n========== POPULATION AFTER REPLICATION ==========")

print(population_engine.get_statistics())

print(
    "Living organisms:",
    [
        organism.organism_id
        for organism in population_engine.get_living_organisms()
    ]
)

# Daughter should also be detected on the parent's tile.
nearby = population_engine.get_nearby_organisms(
    organism_a.organism_id
)

print(
    "Nearby organisms after replication:",
    [organism.organism_id for organism in nearby]
)

assert daughter in nearby


# ==================================================
# DEATH REGISTRATION
# ==================================================

print("\n========== DEATH REGISTRATION ==========")

population_engine.register_death(
    organism_a.organism_id
)

print("Parent alive:", organism_a.alive)

print(
    "Parent in active population:",
    organism_a.organism_id in population_engine.active_organisms
)

print(
    "Parent historical position:",
    population_engine.get_position(organism_a.organism_id)
)

print(
    "Dead organisms:",
    [
        organism.organism_id
        for organism in population_engine.get_dead_organisms()
    ]
)

assert not organism_a.alive

assert (
    organism_a.organism_id
    not in population_engine.active_organisms
)

# Death should be idempotent.
assert population_engine.register_death(
    organism_a.organism_id
) is False


# ==================================================
# SNAPSHOT
# ==================================================

print("\n========== POPULATION SNAPSHOT ==========")

snapshot = population_engine.get_population_snapshot()

for entry in snapshot:

    print(
        entry["organism"]["organism_id"],
        "Generation:",
        entry["organism"]["generation"],
        "Alive:",
        entry["organism"]["alive"],
        "Position:",
        entry["position"]
    )


# ==================================================
# FINAL STATISTICS
# ==================================================

print("\n========== FINAL POPULATION STATISTICS ==========")

print(population_engine.get_statistics())

print("\n========== FINAL LINEAGE STATISTICS ==========")

print(lineage_engine.get_statistics())

print("\n========== REPLICATION STATISTICS ==========")

print(replication_engine.get_statistics())


# ==================================================
# CONSISTENCY VALIDATION
# ==================================================

print("\n========== CONSISTENCY VALIDATION ==========")

validation = population_engine.validate_population()

print(validation)

assert validation["valid"], validation["errors"]

print("\nALL POPULATION TESTS PASSED.")
