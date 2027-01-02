from dataclasses import dataclass, field

from MovementEngine.MovementEngine import MovementEngine


# ============================================================
# MOCK OBJECTS
# ============================================================

@dataclass
class MockTile:

    coordinate: tuple
    neighbours: dict = field(default_factory=dict)


class MockBoard:

    def __init__(self, tiles):

        self.tiles = tiles

    def get_tile(self, coordinate):

        return self.tiles.get(coordinate)


class MockPopulationEngine:

    def __init__(self):

        self.positions = {}
        self.organisms = {}

    def register(self, organism, position):

        self.organisms[organism.organism_id] = organism
        self.positions[organism.organism_id] = position

    def get_position(self, organism_id):

        return self.positions.get(organism_id)

    def move_organism(self, organism_id, destination):

        self.positions[organism_id] = destination

    def get_living_organisms(self):

        return [
            organism
            for organism in self.organisms.values()
            if organism.alive
        ]


@dataclass
class MockOrganism:

    organism_id: str
    traits: list
    alive: bool = True


# ============================================================
# TEST BOARD
# ============================================================

def create_board():

    tiles = {}

    coordinates = [
        (0, 0),
        (1, 0),
        (0, 1),
        (1, 1),
        (2, 0)
    ]

    for coordinate in coordinates:

        tiles[coordinate] = MockTile(
            coordinate=coordinate
        )

    tiles[(0, 0)].neighbours = {
        "east": (1, 0),
        "south": (0, 1)
    }

    tiles[(1, 0)].neighbours = {
        "west": (0, 0),
        "south": (1, 1),
        "east": (2, 0)
    }

    tiles[(0, 1)].neighbours = {
        "north": (0, 0),
        "east": (1, 1)
    }

    tiles[(1, 1)].neighbours = {
        "north": (1, 0),
        "west": (0, 1)
    }

    tiles[(2, 0)].neighbours = {
        "west": (1, 0)
    }

    return MockBoard(tiles)


# ============================================================
# TEST ORGANISMS
# ============================================================

def create_organism(
    organism_id,
    motile_similarity=1.0,
    non_motile_similarity=0.0,
    shape_similarity=0.0
):

    traits = [
        {
            "category": "movement",
            "trait": "motile",
            "similarity": motile_similarity,
            "present": motile_similarity >= 0.30
        },
        {
            "category": "movement",
            "trait": "non_motile",
            "similarity": non_motile_similarity,
            "present": non_motile_similarity >= 0.30
        },
        {
            "category": "shape",
            "trait": "advantage",
            "similarity": shape_similarity,
            "present": shape_similarity >= 0.30
        }
    ]

    return MockOrganism(
        organism_id=organism_id,
        traits=traits
    )


# ============================================================
# MAIN TEST
# ============================================================

def main():

    print("\n========== MOVEMENT ENGINE TEST ==========\n")

    board = create_board()

    population = MockPopulationEngine()

    movement_engine = MovementEngine(
        population_engine=population,
        board=board,
        seed=None
    )

    # --------------------------------------------------------
    # Test 1: Motile without shape advantage
    # --------------------------------------------------------

    organism_a = create_organism(
        "organism_a",
        motile_similarity=1.0,
        shape_similarity=0.0
    )

    population.register(organism_a, (0, 0))

    report_a = movement_engine.move_organism(
        organism_a
    )

    print("TEST 1: Motile organism")

    print(report_a.get_state())

    assert report_a.steps_taken == 1

    # --------------------------------------------------------
    # Test 2: Motile with perfect shape advantage
    # --------------------------------------------------------

    organism_b = create_organism(
        "organism_b",
        motile_similarity=1.0,
        shape_similarity=1.0
    )

    population.register(organism_b, (1, 0))

    report_b = movement_engine.move_organism(
        organism_b
    )

    print("\nTEST 2: Perfect shape advantage")

    print(report_b.get_state())

    assert report_b.extra_step_probability == 1.0
    assert report_b.extra_step_attempted
    assert report_b.extra_step_successful
    assert report_b.steps_taken == 2

    # --------------------------------------------------------
    # Test 3: Non-motile organism
    # --------------------------------------------------------

    organism_c = create_organism(
        "organism_c",
        motile_similarity=0.0,
        non_motile_similarity=1.0,
        shape_similarity=1.0
    )

    population.register(organism_c, (0, 1))

    report_c = movement_engine.move_organism(
        organism_c
    )

    print("\nTEST 3: Non-motile organism")

    print(report_c.get_state())

    assert report_c.steps_taken == 0
    assert report_c.reason == "non_motile"

    # --------------------------------------------------------
    # Test 4: Probability boundaries
    # --------------------------------------------------------

    print("\nTEST 4: Shape probability")

    for similarity in [
        0.0,
        0.25,
        0.50,
        0.75,
        1.0
    ]:

        probability = (
            movement_engine.calculate_extra_step_probability(
                similarity
            )
        )

        print(
            f"Similarity: {similarity:.2f} | "
            f"Probability: {probability:.4f}"
        )

    assert (
        movement_engine.calculate_extra_step_probability(0.0)
        == 0.0
    )

    assert (
        movement_engine.calculate_extra_step_probability(1.0)
        == 1.0
    )

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    print("\n========== STATISTICS ==========")

    print(movement_engine.get_statistics())

    print("\n========== ALL TESTS PASSED ==========\n")


if __name__ == "__main__":

    main()