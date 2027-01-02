
from OrganismEngine.Organism import Organism
from OrganismEngine.OrganismEngine import OrganismEngine
from BioModel.MetabolismEngine import MetabolismEngine
from InteractionEngine.InteractionEngine import InteractionEngine


# ==================================================
# ENGINE SETUP
# ==================================================

organism_engine = OrganismEngine(initial_energy=100.0)

metabolism_engine = MetabolismEngine(
    organism_engine=organism_engine
)

interaction_engine = InteractionEngine(
    metabolism_engine=metabolism_engine,
    seed=None
)

ENVIRONMENT = "deep_sea"


# ==================================================
# ORGANISM FACTORY
# ==================================================

def make_organism(traits, energy=100.0):

    expressed_traits = []

    for category, trait, similarity in traits:

        expressed_traits.append({
            "category": category,
            "trait": trait,
            "similarity": similarity,
            "present": True
        })

    return Organism(
        traits=expressed_traits,
        energy=energy
    )


# ==================================================
# RESULT HELPERS
# ==================================================

def get_trait_result(report, category, trait):

    for result in report.trait_results:

        if (
            result.category == category
            and result.trait == trait
        ):
            return result

    raise AssertionError(
        f"Trait result not found: {category}, {trait}"
    )


def check_close(actual, expected, message=""):

    assert abs(actual - expected) < 1e-9, (
        f"{message} Expected {expected}, got {actual}"
    )


def print_report(report):

    print(f"\nOutcome: {report.outcome}")
    print(f"Organism A: {report.organism_a_id}")
    print(f"Organism B: {report.organism_b_id}")

    print("\nTrait-level results:")

    for result in report.trait_results:

        print(
            f"{result.category}/{result.trait} | "
            f"Sign: {result.sign:+d} | "
            f"A: {result.organism_a_similarity:.3f} | "
            f"B: {result.organism_b_similarity:.3f} | "
            f"Combined: {result.combined_similarity:.3f}"
        )

        print(
            f"    Contributions: "
            f"A = {result.organism_a_environmental_contribution:+.3f}, "
            f"B = {result.organism_b_environmental_contribution:+.3f}"
        )


# ==================================================
# TEST 1: MUTUAL COOPERATION
# ==================================================

def test_mutual_cooperation():

    print("\n========== TEST 1: COOPERATE / COOPERATE ==========")

    organism_a = make_organism([
        ("energy_source", "chemotrophy", 0.6)
    ])

    organism_b = make_organism([
        ("energy_source", "chemotrophy", 0.4)
    ])

    report = interaction_engine.interact(
        organism_a,
        organism_b,
        ENVIRONMENT,
        decision_a="cooperate",
        decision_b="cooperate"
    )

    result = get_trait_result(
        report,
        "energy_source",
        "chemotrophy"
    )

    # Combined similarity:
    # (0.6 + 0.4) / 2 + 0.5 * 0.4 = 0.7

    check_close(result.combined_similarity, 0.7)

    # Each organism receives half.

    check_close(result.organism_a_similarity, 0.35)
    check_close(result.organism_b_similarity, 0.35)

    assert report.outcome == "cooperate_cooperate"

    print_report(report)

    print("TEST 1 PASSED")


# ==================================================
# TEST 2: COMPLEMENTARY TRAITS
# ==================================================

def test_complementary_traits():

    print("\n========== TEST 2: COMPLEMENTARY TRAITS ==========")

    organism_a = make_organism([
        ("energy_source", "chemotrophy", 0.8)
    ])

    organism_b = make_organism([
        ("carbon_source", "heterotrophy", 0.6)
    ])

    report = interaction_engine.interact(
        organism_a,
        organism_b,
        ENVIRONMENT,
        decision_a="cooperate",
        decision_b="cooperate"
    )

    # Both traits are beneficial in deep sea.
    # Each organism receives half of the other's
    # complementary metabolic contribution.

    chemotrophy = get_trait_result(
        report,
        "energy_source",
        "chemotrophy"
    )

    heterotrophy = get_trait_result(
        report,
        "carbon_source",
        "heterotrophy"
    )

    check_close(chemotrophy.organism_a_similarity, 0.4)
    check_close(chemotrophy.organism_b_similarity, 0.4)

    check_close(heterotrophy.organism_a_similarity, 0.3)
    check_close(heterotrophy.organism_b_similarity, 0.3)

    print_report(report)

    print("TEST 2 PASSED")


# ==================================================
# TEST 3: NEGATIVE TRAIT REDUCTION
# ==================================================

def test_negative_trait_reduction():

    print("\n========== TEST 3: NEGATIVE TRAIT REDUCTION ==========")

    # Phototrophy is disadvantageous in deep sea.

    organism_a = make_organism([
        ("energy_source", "phototrophy", 0.6)
    ])

    organism_b = make_organism([
        ("energy_source", "phototrophy", 0.4)
    ])

    report = interaction_engine.interact(
        organism_a,
        organism_b,
        ENVIRONMENT,
        decision_a="cooperate",
        decision_b="cooperate"
    )

    result = get_trait_result(
        report,
        "energy_source",
        "phototrophy"
    )

    # Negative similarity:
    # (0.6 + 0.4) / 2 - 0.5 * 0.4 = 0.3

    check_close(result.combined_similarity, 0.3)

    check_close(result.organism_a_similarity, 0.3)
    check_close(result.organism_b_similarity, 0.3)

    check_close(
        result.organism_a_environmental_contribution,
        -0.3
    )

    check_close(
        result.organism_b_environmental_contribution,
        -0.3
    )

    print_report(report)

    print("TEST 3 PASSED")


# ==================================================
# TEST 4: ONE-SIDED COOPERATION
# ==================================================

def test_cooperate_defect():

    print("\n========== TEST 4: COOPERATE / DEFECT ==========")

    organism_a = make_organism([
        ("energy_source", "chemotrophy", 0.6)
    ])

    organism_b = make_organism([
        ("energy_source", "chemotrophy", 0.4)
    ])

    report = interaction_engine.interact(
        organism_a,
        organism_b,
        ENVIRONMENT,
        decision_a="cooperate",
        decision_b="defect"
    )

    result = get_trait_result(
        report,
        "energy_source",
        "chemotrophy"
    )

    # B exploits half of A's contribution.
    # B = 0.4 + (0.5 * 0.6) = 0.7

    check_close(result.organism_a_similarity, 0.6)
    check_close(result.organism_b_similarity, 0.7)

    assert report.outcome == "cooperate_defect"

    print_report(report)

    print("TEST 4 PASSED")


# ==================================================
# TEST 5: DEFECT / COOPERATE
# ==================================================

def test_defect_cooperate():

    print("\n========== TEST 5: DEFECT / COOPERATE ==========")

    organism_a = make_organism([
        ("energy_source", "chemotrophy", 0.6)
    ])

    organism_b = make_organism([
        ("energy_source", "chemotrophy", 0.4)
    ])

    report = interaction_engine.interact(
        organism_a,
        organism_b,
        ENVIRONMENT,
        decision_a="defect",
        decision_b="cooperate"
    )

    result = get_trait_result(
        report,
        "energy_source",
        "chemotrophy"
    )

    # A exploits half of B's contribution.
    # A = 0.6 + (0.5 * 0.4) = 0.8

    check_close(result.organism_a_similarity, 0.8)
    check_close(result.organism_b_similarity, 0.4)

    assert report.outcome == "defect_cooperate"

    print_report(report)

    print("TEST 5 PASSED")


# ==================================================
# TEST 6: MUTUAL DEFECTION
# ==================================================

def test_mutual_defection():

    print("\n========== TEST 6: DEFECT / DEFECT ==========")

    organism_a = make_organism([
        ("energy_source", "chemotrophy", 0.6)
    ])

    organism_b = make_organism([
        ("energy_source", "chemotrophy", 0.4)
    ])

    report = interaction_engine.interact(
        organism_a,
        organism_b,
        ENVIRONMENT,
        decision_a="defect",
        decision_b="defect"
    )

    result = get_trait_result(
        report,
        "energy_source",
        "chemotrophy"
    )

    check_close(result.organism_a_similarity, 0.6)
    check_close(result.organism_b_similarity, 0.4)

    assert report.outcome == "defect_defect"

    print_report(report)

    print("TEST 6 PASSED")


# ==================================================
# TEST 7: ORGANISM STATE PRESERVATION
# ==================================================

def test_organism_state_preservation():

    print("\n========== TEST 7: ORGANISM STATE PRESERVATION ==========")

    organism_a = make_organism([
        ("energy_source", "chemotrophy", 0.6)
    ])

    organism_b = make_organism([
        ("energy_source", "chemotrophy", 0.4)
    ])

    state_a_before = organism_a.get_state()
    state_b_before = organism_b.get_state()

    interaction_engine.interact(
        organism_a,
        organism_b,
        ENVIRONMENT,
        decision_a="cooperate",
        decision_b="cooperate"
    )

    state_a_after = organism_a.get_state()
    state_b_after = organism_b.get_state()

    assert state_a_before == state_a_after
    assert state_b_before == state_b_after

    print("Organism A energy unchanged.")
    print("Organism B energy unchanged.")
    print("Organism traits unchanged.")

    print("TEST 7 PASSED")


# ==================================================
# TEST 8: STOCHASTIC DECISION GENERATION
# ==================================================

def test_stochastic_decisions():

    print("\n========== TEST 8: STOCHASTIC DECISIONS ==========")

    decisions = [
        interaction_engine.choose_decision()
        for _ in range(1000)
    ]

    cooperate_count = decisions.count("cooperate")
    defect_count = decisions.count("defect")

    assert cooperate_count + defect_count == 1000

    assert all(
        decision in {"cooperate", "defect"}
        for decision in decisions
    )

    print(f"Cooperation decisions: {cooperate_count}")
    print(f"Defection decisions: {defect_count}")

    print("TEST 8 PASSED")


# ==================================================
# RUN TESTS
# ==================================================

def main():

    print("\n==========================================")
    print("       INTERACTION ENGINE TEST SUITE")
    print("==========================================")

    test_mutual_cooperation()
    test_complementary_traits()
    test_negative_trait_reduction()
    test_cooperate_defect()
    test_defect_cooperate()
    test_mutual_defection()
    test_organism_state_preservation()
    test_stochastic_decisions()

    print("\n==========================================")
    print("       ALL TESTS COMPLETED")
    print("==========================================")

    print("\nInteraction statistics:")

    statistics = interaction_engine.get_statistics()

    print(statistics)

print("\n========== RANDOMNESS CHECK ==========")

engine = InteractionEngine(
    metabolism_engine,
    seed=None
)

print("Random values:")

for _ in range(10):
    print(engine.random.random())

print("\nDecisions:")

for _ in range(20):
    print(engine.choose_decision())

if __name__ == "__main__":
    main()
