import random
from pathlib import Path


class SimulationEngine:

    def __init__(
        self, organism_engine, metabolism_engine, mutation_engine,
        replication_engine, movement_engine, population_engine, board,
        mutation_config_path=None, seed=None, environment_override=None
    ):
        self.organism_engine = organism_engine
        self.metabolism_engine = metabolism_engine
        self.mutation_engine = mutation_engine
        self.replication_engine = replication_engine
        self.movement_engine = movement_engine
        self.population_engine = population_engine
        self.board = board
        self.rng = random.Random(seed)
        self.seed = seed
        self.environment_override = environment_override
        self.turn = 0
        self.max_turns = 0
        self.finished = False
        self.events = []
        self.turn_history = []

        self.mutation_config_path = (
            Path(mutation_config_path) if mutation_config_path is not None
            else (
                Path(__file__).resolve().parents[1]
                / "OrganismEngine" / "config" / "mutation.json"
            )
        )
        self.mutation_config = self._load_mutation_config()

    def _load_mutation_config(self):
        import json
        if not self.mutation_config_path.exists():
            raise FileNotFoundError(
                f"Mutation config not found: {self.mutation_config_path}"
            )
        with self.mutation_config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)
        if "turn_mutation" not in config:
            raise ValueError("Mutation config is missing turn_mutation.")
        probability = float(config["turn_mutation"].get("probability", 0.0))
        if not 0.0 <= probability <= 1.0:
            raise ValueError("Turn mutation probability must be between 0 and 1.")
        return config

    @staticmethod
    def _get_environment_key(tile):
        if tile is None:
            raise ValueError("Organism is not on a valid tile.")
        environment = tile.environment
        if hasattr(environment, "value"):
            value = environment.value
            if hasattr(value, "key"):
                return value.key.lower()
        if hasattr(environment, "key"):
            return environment.key.lower()
        if hasattr(environment, "name"):
            return environment.name.lower()
        raise ValueError(f"Cannot determine environment from tile: {tile}")

    def get_environment(self, organism):
        if self.environment_override is not None:
            return self.environment_override
        position = self.population_engine.get_position(organism.organism_id)
        if position is None:
            raise ValueError(f"Organism {organism.organism_id} has no position.")
        return self._get_environment_key(self.board.get_tile(position))

    def _record_population_snapshot(self):
        population = self.population_engine.get_living_organisms()
        energies = [organism.energy for organism in population]
        summary = {
            "turn": self.turn,
            "population": len(population),
            "births": self.population_engine.births,
            "deaths": self.population_engine.deaths,
            "mean_energy": sum(energies) / len(energies) if energies else 0.0,
            "minimum_energy": min(energies) if energies else 0.0,
            "maximum_energy": max(energies) if energies else 0.0,
            "maximum_generation": max(
                (organism.generation for organism in population), default=0
            )
        }
        self.turn_history.append(summary)
        return summary

    def initialize(self, ancestor=None, starting_position=None, ancestors=None):
        # Backwards-compatible single-ancestor argument plus multi-founder support.
        if ancestors is None:
            founders = [ancestor] if ancestor is not None else [
                self.organism_engine.create_organism()
            ]
        else:
            founders = list(ancestors)
            if ancestor is not None:
                raise ValueError("Pass either ancestor or ancestors, not both.")

        if not founders:
            raise ValueError("At least one founder is required.")
        if any(not founder.alive for founder in founders):
            raise ValueError("All initial founders must be alive.")
        if self.population_engine.organisms:
            raise RuntimeError("Population must be empty before initialization.")

        coordinates = list(self.board.tiles.keys())
        if not coordinates:
            raise ValueError("Cannot initialize on an empty board.")

        for founder in founders:
            position = (
                starting_position
                if starting_position is not None
                else self.rng.choice(coordinates)
            )
            if self.board.get_tile(position) is None:
                raise ValueError(f"Invalid starting position: {position}")

            self.population_engine.register_organism(
                founder, position, count_as_birth=False
            )
            self.events.append({
                "event": "initial_organism",
                "turn": 0,
                "organism_id": founder.organism_id,
                "position": position,
                "generation": founder.generation,
                "genome_length": len(founder.genome)
            })

        self.initial_population = len(founders)
        self._record_population_snapshot()
        return founders[0] if len(founders) == 1 else founders

    def movement_phase(self, organisms):
        reports = []
        for organism in organisms:
            if not organism.alive:
                continue
            report = self.movement_engine.move_organism(organism)
            reports.append(report)
            if report.steps_taken > 0:
                self.events.append({
                    "event": "movement", "turn": self.turn,
                    "organism_id": organism.organism_id,
                    "starting_position": report.starting_position,
                    "final_position": report.final_position,
                    "steps_taken": report.steps_taken
                })
        return reports

    def metabolism_phase(self, organisms):
        reports = []
        for organism in organisms:
            if not organism.alive:
                continue
            environment = self.get_environment(organism)
            report = self.metabolism_engine.calculate_metabolism(
                organism, environment
            )
            previous_energy = organism.energy
            organism.energy += float(report.net_energy_change)
            reports.append(report)
            self.events.append({
                "event": "metabolism", "turn": self.turn,
                "organism_id": organism.organism_id,
                "environment": environment,
                "previous_energy": previous_energy,
                "energy_change": float(report.net_energy_change),
                "final_energy": organism.energy,
                "environmental_energy": float(report.atp_adjusted_energy),
                "maintenance_cost": float(report.normalized_maintenance_cost)
            })
            if organism.energy <= 0:
                self.population_engine.register_death(organism.organism_id)
                self.events.append({
                    "event": "death", "turn": self.turn,
                    "organism_id": organism.organism_id,
                    "generation": organism.generation,
                    "reason": "energy_depletion"
                })
        return reports

    def turn_mutation_phase(self, organisms):
        mutation_config = self.mutation_config["turn_mutation"]
        if not mutation_config.get("enabled", False):
            return []
        probability = float(mutation_config.get("probability", 0.0))
        reports = []
        for organism in organisms:
            if not organism.alive or self.rng.random() >= probability:
                continue
            old_genome = organism.genome
            mutation_report = self.mutation_engine.mutate(old_genome)
            if mutation_report.mutation_count == 0:
                continue
            update_report = self.organism_engine.update_organism_genome(
                organism, mutation_report.mutated_sequence
            )
            reports.append({
                "organism_id": organism.organism_id,
                "mutation_report": mutation_report,
                "update_report": update_report
            })
            self.events.append({
                "event": "turn_mutation", "turn": self.turn,
                "organism_id": organism.organism_id,
                "mutation_count": mutation_report.mutation_count,
                "old_genome_length": len(old_genome),
                "new_genome_length": len(organism.genome),
                "old_genome": old_genome,
                "new_genome": organism.genome
            })
        return reports

    def reproduction_phase(self, organisms):
        reports = []
        for organism in organisms:
            if not organism.alive:
                continue
            environment = self.get_environment(organism)
            report = self.replication_engine.replicate(organism, environment)
            reports.append(report)
            if report.success:
                daughter = report.daughter
                event = {
                    "event": "birth", "turn": self.turn,
                    "parent_id": organism.organism_id,
                    "daughter_id": daughter.organism_id,
                    "generation": daughter.generation,
                    "position": self.population_engine.get_position(
                        daughter.organism_id
                    ),
                    "mutation_count": (
                        report.mutation_report.mutation_count
                        if report.mutation_report is not None else 0
                    )
                }
                if report.mutation_report is not None:
                    event["inherited_genome"] = daughter.genome
                self.events.append(event)
        return reports

    def record_turn(self):
        return self._record_population_snapshot()

    def play_turn(self):
        if self.finished:
            return None
        turn_organisms = list(self.population_engine.get_living_organisms())
        if not turn_organisms:
            self.finished = True
            return None
        self.turn += 1
        self.movement_phase(turn_organisms)
        self.metabolism_phase(turn_organisms)
        self.turn_mutation_phase(turn_organisms)
        self.reproduction_phase(turn_organisms)
        summary = self.record_turn()
        if summary["population"] == 0:
            self.finished = True
        return summary

    def run(self, max_turns, ancestor=None, starting_position=None, ancestors=None):
        if (
            not isinstance(max_turns, int)
            or isinstance(max_turns, bool)
            or max_turns < 1
        ):
            raise ValueError("max_turns must be a positive integer.")
        self.max_turns = max_turns
        if not self.population_engine.organisms:
            self.initialize(
                ancestor=ancestor,
                ancestors=ancestors,
                starting_position=starting_position
            )
        while self.turn < self.max_turns and not self.finished:
            self.play_turn()
        if not self.population_engine.get_living_organisms():
            self.finished = True
        return {
            "seed": self.seed,
            "initial_population": getattr(self, "initial_population", 1),
            "turns_completed": self.turn,
            "max_turns": self.max_turns,
            "extinct": len(self.population_engine.get_living_organisms()) == 0,
            "events": self.events,
            "turn_history": self.turn_history,
            "population_statistics": self.population_engine.get_statistics(),
            "movement_statistics": self.movement_engine.get_statistics(),
            "replication_statistics": self.replication_engine.get_statistics(),
            "organism_statistics": self.organism_engine.get_statistics()
        }
