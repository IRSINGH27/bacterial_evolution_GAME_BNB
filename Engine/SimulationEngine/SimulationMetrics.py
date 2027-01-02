import math
from collections import Counter, defaultdict


class SimulationMetrics:

    def __init__(self):
        self.results = {}

    @staticmethod
    def _safe_mean(values):
        values = list(values)
        return sum(values) / len(values) if values else 0.0

    @staticmethod
    def _shannon_diversity(counts):
        total = sum(counts.values())
        if not total:
            return 0.0
        return -sum(
            (count / total) * math.log(count / total)
            for count in counts.values() if count > 0
        )

    @staticmethod
    def _normalized_shannon(counts):
        categories = sum(count > 0 for count in counts.values())
        if categories <= 1:
            return 0.0
        return SimulationMetrics._shannon_diversity(counts) / math.log(categories)

    @staticmethod
    def _get_trait_records(organism):
        traits = getattr(organism, "traits", {})
        if isinstance(traits, list):
            return [dict(t) for t in traits if isinstance(t, dict)]
        if isinstance(traits, dict):
            records = []
            for category, values in traits.items():
                if isinstance(values, dict):
                    for name, data in values.items():
                        if isinstance(data, dict):
                            record = dict(data)
                            record.setdefault("category", category)
                            record.setdefault("trait", name)
                            records.append(record)
                elif isinstance(values, list):
                    for data in values:
                        if isinstance(data, dict):
                            record = dict(data)
                            record.setdefault("category", category)
                            records.append(record)
            return records
        return []

    def calculate_population_metrics(self, simulation_result, population_engine):
        statistics = population_engine.get_statistics()
        living = population_engine.get_living_organisms()
        registered = list(population_engine.organisms.values())
        events = simulation_result.get("events", [])
        initial_population = simulation_result.get("initial_population")
        if initial_population is None:
            initial_population = sum(
                event.get("event") == "initial_organism" for event in events
            )
        if initial_population == 0:
            initial_population = max(0, len(registered) - statistics.get("births", 0))

        final_population = len(living)
        turns = simulation_result.get("turns_completed", 0)
        max_turns = simulation_result.get("max_turns", turns)
        history = simulation_result.get("turn_history", [])
        population_values = [row["population"] for row in history]
        peak_population = max(population_values, default=initial_population)
        mean_population = self._safe_mean(population_values)

        return {
            "initial_population": initial_population,
            "final_population": final_population,
            "peak_population": peak_population,
            "mean_population": mean_population,
            "total_registered": len(registered),
            "total_births": statistics.get("births", 0),
            "total_deaths": statistics.get("deaths", 0),
            "births_per_turn": statistics.get("births", 0) / turns if turns else 0.0,
            "deaths_per_turn": statistics.get("deaths", 0) / turns if turns else 0.0,
            "persistence_fraction": turns / max_turns if max_turns else 0.0,
            "extinct": final_population == 0,
            "population_history": population_values
        }

    def calculate_energy_metrics(self, population_engine, turn_history):
        living = population_engine.get_living_organisms()
        energies = [float(o.energy) for o in living]
        historical = [row.get("mean_energy", 0.0) for row in turn_history]
        return {
            "final_mean_energy": self._safe_mean(energies),
            "final_minimum_energy": min(energies, default=0.0),
            "final_maximum_energy": max(energies, default=0.0),
            "mean_energy_over_time": self._safe_mean(historical),
            "energy_history": historical
        }

    def calculate_evolution_metrics(self, population_engine, events):
        organisms = list(population_engine.organisms.values())
        generations = [o.generation for o in organisms]
        genome_lengths = [len(o.genome) for o in organisms]
        mutations = [e for e in events if e.get("event") == "turn_mutation"]
        births = [e for e in events if e.get("event") == "birth"]
        return {
            "maximum_generation": max(generations, default=0),
            "mean_generation": self._safe_mean(generations),
            "organisms_with_descendants": len({
                e.get("parent_id") for e in births if e.get("parent_id")
            }),
            "mutation_events": len(mutations),
            "total_turn_mutations": sum(e.get("mutation_count", 0) for e in mutations),
            "birth_events": len(births),
            "mean_genome_length": self._safe_mean(genome_lengths),
            "minimum_genome_length": min(genome_lengths, default=0),
            "maximum_genome_length": max(genome_lengths, default=0)
        }

    def calculate_trait_metrics(self, population_engine):
        living = population_engine.get_living_organisms()
        counts_by_category = defaultdict(Counter)
        for organism in living:
            for trait in self._get_trait_records(organism):
                if trait.get("present", True) is False:
                    continue
                category, name = trait.get("category"), trait.get("trait")
                if category is not None and name is not None:
                    counts_by_category[category][name] += 1

        diversity, normalized, frequencies = {}, {}, {}
        for category, counts in counts_by_category.items():
            diversity[category] = self._shannon_diversity(counts)
            normalized[category] = self._normalized_shannon(counts)
            total = sum(counts.values())
            frequencies[category] = {
                name: count / total for name, count in counts.items()
            } if total else {}

        return {
            "trait_frequencies": frequencies,
            "shannon_diversity": diversity,
            "normalized_shannon_diversity": normalized,
            "mean_shannon_diversity": self._safe_mean(diversity.values())
        }

    def calculate_all(self, simulation_result, population_engine):
        events = simulation_result.get("events", [])
        history = simulation_result.get("turn_history", [])
        result = {
            "population": self.calculate_population_metrics(
                simulation_result, population_engine
            ),
            "energy": self.calculate_energy_metrics(population_engine, history),
            "evolution": self.calculate_evolution_metrics(
                population_engine, events
            ),
            "phenotype": self.calculate_trait_metrics(population_engine)
        }
        self.results = result
        return result
