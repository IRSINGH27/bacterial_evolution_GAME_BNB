
import math
from collections import Counter, defaultdict


class SimulationMetrics:
    """
    Calculates population, energy, evolutionary and phenotypic
    metrics from a completed SimulationEngine run.

    This class observes the simulation. It does not influence
    biological processes or organism behaviour.
    """

    def __init__(self):
        self.results = {}

    # ======================================================
    # BASIC HELPERS
    # ======================================================

    @staticmethod
    def _safe_mean(values):

        values = list(values)

        if not values:
            return 0.0

        return sum(values) / len(values)

    @staticmethod
    def _shannon_diversity(counts):

        total = sum(counts.values())

        if total == 0:
            return 0.0

        entropy = 0.0

        for count in counts.values():

            if count <= 0:
                continue

            frequency = count / total

            entropy -= frequency * math.log(frequency)

        return entropy

    @staticmethod
    def _normalized_shannon(counts):

        nonzero_categories = sum(
            count > 0 for count in counts.values()
        )

        if nonzero_categories <= 1:
            return 0.0

        entropy = SimulationMetrics._shannon_diversity(
            counts
        )

        return entropy / math.log(nonzero_categories)

    @staticmethod
    def _get_trait_records(organism):

        traits = getattr(organism, "traits", {})

        if isinstance(traits, dict):
            records = []

            for category, category_traits in traits.items():

                if isinstance(category_traits, dict):

                    for trait_name, trait_data in (
                        category_traits.items()
                    ):

                        if isinstance(trait_data, dict):
                            record = dict(trait_data)
                            record.setdefault(
                                "category", category
                            )
                            record.setdefault(
                                "trait", trait_name
                            )
                            records.append(record)

                elif isinstance(category_traits, list):

                    for trait_data in category_traits:

                        if isinstance(trait_data, dict):
                            record = dict(trait_data)
                            record.setdefault(
                                "category", category
                            )
                            records.append(record)

            return records

        if isinstance(traits, list):

            return [
                dict(trait)
                for trait in traits
                if isinstance(trait, dict)
            ]

        return []

    # ======================================================
    # POPULATION METRICS
    # ======================================================

    def calculate_population_metrics(
        self,
        simulation_result,
        population_engine
    ):

        statistics = population_engine.get_statistics()

        living = population_engine.get_living_organisms()
        registered = list(
            population_engine.organisms.values()
        )

        initial_population = 1

        final_population = len(living)

        total_births = statistics.get("births", 0)
        total_deaths = statistics.get("deaths", 0)

        turns = simulation_result.get(
            "turns_completed", 0
        )

        history = simulation_result.get(
            "turn_history", []
        )

        population_values = [
            row["population"]
            for row in history
        ]

        peak_population = max(
            population_values,
            default=initial_population
        )

        mean_population = self._safe_mean(
            population_values
        )

        persistence = (
            turns / simulation_result.get("max_turns", turns)
            if simulation_result.get("max_turns", turns) > 0
            else 0.0
        )

        return {
            "initial_population": initial_population,
            "final_population": final_population,
            "peak_population": peak_population,
            "mean_population": mean_population,
            "total_registered": len(registered),
            "total_births": total_births,
            "total_deaths": total_deaths,
            "births_per_turn": (
                total_births / turns if turns else 0.0
            ),
            "deaths_per_turn": (
                total_deaths / turns if turns else 0.0
            ),
            "persistence_fraction": persistence,
            "extinct": final_population == 0,
            "population_history": population_values
        }

    # ======================================================
    # ENERGY METRICS
    # ======================================================

    def calculate_energy_metrics(
        self,
        population_engine,
        turn_history
    ):

        living = population_engine.get_living_organisms()

        energies = [
            float(organism.energy)
            for organism in living
        ]

        historical_mean_energy = [
            row.get("mean_energy", 0.0)
            for row in turn_history
        ]

        return {
            "final_mean_energy": self._safe_mean(energies),
            "final_minimum_energy": min(
                energies, default=0.0
            ),
            "final_maximum_energy": max(
                energies, default=0.0
            ),
            "mean_energy_over_time": self._safe_mean(
                historical_mean_energy
            ),
            "energy_history": historical_mean_energy
        }

    # ======================================================
    # EVOLUTIONARY METRICS
    # ======================================================

    def calculate_evolution_metrics(
        self,
        population_engine,
        events
    ):

        organisms = list(
            population_engine.organisms.values()
        )

        generations = [
            organism.generation
            for organism in organisms
        ]

        genome_lengths = [
            len(organism.genome)
            for organism in organisms
        ]

        mutation_events = [
            event
            for event in events
            if event.get("event") == "turn_mutation"
        ]

        birth_events = [
            event
            for event in events
            if event.get("event") == "birth"
        ]

        mutation_count = sum(
            event.get("mutation_count", 0)
            for event in mutation_events
        )

        maximum_generation = max(
            generations, default=0
        )

        return {
            "maximum_generation": maximum_generation,
            "mean_generation": self._safe_mean(
                generations
            ),
            "organisms_with_descendants": len(
                set(
                    event.get("parent_id")
                    for event in birth_events
                )
            ),
            "mutation_events": len(mutation_events),
            "total_turn_mutations": mutation_count,
            "birth_events": len(birth_events),
            "mean_genome_length": self._safe_mean(
                genome_lengths
            ),
            "minimum_genome_length": min(
                genome_lengths, default=0
            ),
            "maximum_genome_length": max(
                genome_lengths, default=0
            )
        }

    # ======================================================
    # PHENOTYPIC DIVERSITY
    # ======================================================

    def calculate_trait_metrics(self, population_engine):

        living = population_engine.get_living_organisms()

        category_counts = defaultdict(Counter)
        category_presence = defaultdict(Counter)

        for organism in living:

            for trait in self._get_trait_records(organism):

                if trait.get("present", True) is False:
                    continue

                category = trait.get("category")
                trait_name = trait.get("trait")

                if category is None or trait_name is None:
                    continue

                category_counts[category][trait_name] += 1

                category_presence[category][
                    trait_name
                ] += 1

        diversity = {}
        normalized_diversity = {}
        frequencies = {}

        for category, counts in category_counts.items():

            diversity[category] = (
                self._shannon_diversity(counts)
            )

            normalized_diversity[category] = (
                self._normalized_shannon(counts)
            )

            total = sum(counts.values())

            frequencies[category] = {
                trait: count / total
                for trait, count in counts.items()
            } if total else {}

        return {
            "trait_frequencies": frequencies,
            "shannon_diversity": diversity,
            "normalized_shannon_diversity": (
                normalized_diversity
            ),
            "mean_shannon_diversity": self._safe_mean(
                diversity.values()
            )
        }

    # ======================================================
    # COMBINED REPORT
    # ======================================================

    def calculate_all(
        self,
        simulation_result,
        population_engine
    ):

        events = simulation_result.get("events", [])

        turn_history = simulation_result.get(
            "turn_history", []
        )

        result = {
            "population": self.calculate_population_metrics(
                simulation_result,
                population_engine
            ),

            "energy": self.calculate_energy_metrics(
                population_engine,
                turn_history
            ),

            "evolution": self.calculate_evolution_metrics(
                population_engine,
                events
            ),

            "phenotype": self.calculate_trait_metrics(
                population_engine
            )
        }

        self.results = result

        return result
