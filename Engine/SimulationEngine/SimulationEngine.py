
import random
from pathlib import Path


class SimulationEngine:

    def __init__(
        self,
        organism_engine,
        metabolism_engine,
        mutation_engine,
        replication_engine,
        movement_engine,
        population_engine,
        board,
        mutation_config_path=None,
        seed=None,
        environment_override=None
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
            Path(mutation_config_path)
            if mutation_config_path is not None
            else (
                Path(__file__).resolve().parents[1]
                / "OrganismEngine"
                / "config"
                / "mutation.json"
            )
        )

        self.mutation_config = self._load_mutation_config()

    # ======================================================
    # CONFIGURATION
    # ======================================================

    def _load_mutation_config(self):

        import json

        if not self.mutation_config_path.exists():
            raise FileNotFoundError(
                f"Mutation config not found: "
                f"{self.mutation_config_path}"
            )

        with self.mutation_config_path.open(
            "r",
            encoding="utf-8"
        ) as file:
            config = json.load(file)

        if "turn_mutation" not in config:
            raise ValueError(
                "Mutation config is missing turn_mutation."
            )

        mutation = config["turn_mutation"]

        probability = float(
            mutation.get("probability", 0.0)
        )

        if not 0.0 <= probability <= 1.0:
            raise ValueError(
                "Turn mutation probability must be between 0 and 1."
            )

        return config

    # ======================================================
    # ENVIRONMENT
    # ======================================================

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

        raise ValueError(
            f"Cannot determine environment from tile: {tile}"
        )

    def get_environment(self, organism):

        if self.environment_override is not None:
            return self.environment_override

        position = self.population_engine.get_position(
            organism.organism_id
        )

        if position is None:
            raise ValueError(
                f"Organism {organism.organism_id} has no position."
            )

        tile = self.board.get_tile(position)

        return self._get_environment_key(tile)

    # ======================================================
    # INITIALIZATION
    # ======================================================

    def initialize(
        self,
        ancestor=None,
        starting_position=None
    ):

        if ancestor is None:
            ancestor = self.organism_engine.create_organism()

        if not ancestor.alive:
            raise ValueError(
                "The initial ancestor must be alive."
            )

        if self.population_engine.get_living_organisms():
            raise RuntimeError(
                "Population must be empty before initialization."
            )

        if starting_position is None:

            coordinates = list(self.board.tiles.keys())

            if not coordinates:
                raise ValueError("Cannot initialize on an empty board.")

            starting_position = self.rng.choice(coordinates)

        if self.board.get_tile(starting_position) is None:
            raise ValueError(
                f"Invalid starting position: {starting_position}"
            )

        self.population_engine.register_organism(
            ancestor,
            starting_position
        )

        self.events.append({
            "event": "initial_organism",
            "turn": 0,
            "organism_id": ancestor.organism_id,
            "position": starting_position,
            "generation": ancestor.generation,
            "genome_length": len(ancestor.genome)
        })

        return ancestor

    # ======================================================
    # MOVEMENT PHASE
    # ======================================================

    def movement_phase(self, organisms):

        reports = []

        for organism in organisms:

            if not organism.alive:
                continue

            report = self.movement_engine.move_organism(
                organism
            )

            reports.append(report)

            if report.steps_taken > 0:

                self.events.append({
                    "event": "movement",
                    "turn": self.turn,
                    "organism_id": organism.organism_id,
                    "starting_position": report.starting_position,
                    "final_position": report.final_position,
                    "steps_taken": report.steps_taken
                })

        return reports

    # ======================================================
    # METABOLISM AND DEATH
    # ======================================================

    def metabolism_phase(self, organisms):

        reports = []

        for organism in organisms:

            if not organism.alive:
                continue

            environment = self.get_environment(organism)

            report = self.metabolism_engine.calculate_metabolism(
                organism,
                environment
            )

            previous_energy = organism.energy

            organism.energy += float(
                report.net_energy_change
            )

            reports.append(report)

            self.events.append({
                "event": "metabolism",
                "turn": self.turn,
                "organism_id": organism.organism_id,
                "environment": environment,
                "previous_energy": previous_energy,
                "energy_change": float(report.net_energy_change),
                "final_energy": organism.energy,
                "environmental_energy": float(
                    report.atp_adjusted_energy
                ),
                "maintenance_cost": float(
                    report.normalized_maintenance_cost
                )
            })

            if organism.energy <= 0:

                self.population_engine.register_death(
                    organism.organism_id
                )

                self.events.append({
                    "event": "death",
                    "turn": self.turn,
                    "organism_id": organism.organism_id,
                    "generation": organism.generation,
                    "reason": "energy_depletion"
                })

        return reports

    # ======================================================
    # TURN MUTATION PHASE
    # ======================================================

    def turn_mutation_phase(self, organisms):

        mutation_config = self.mutation_config[
            "turn_mutation"
        ]

        if not mutation_config.get("enabled", False):
            return []

        probability = float(
            mutation_config.get("probability", 0.0)
        )

        reports = []

        for organism in organisms:

            if not organism.alive:
                continue

            if self.rng.random() >= probability:
                continue

            mutation_report = self.mutation_engine.mutate(
                organism.genome
            )

            if mutation_report.mutation_count == 0:
                continue

            update_report = (
                self.organism_engine.update_organism_genome(
                    organism,
                    mutation_report.mutated_sequence
                )
            )

            reports.append({
                "organism_id": organism.organism_id,
                "mutation_report": mutation_report,
                "update_report": update_report
            })

            self.events.append({
                "event": "turn_mutation",
                "turn": self.turn,
                "organism_id": organism.organism_id,
                "mutation_count": mutation_report.mutation_count,
                "old_genome_length": len(
                    mutation_report.original_sequence
                ),
                "new_genome_length": len(
                    mutation_report.mutated_sequence
                )
            })

        return reports

    # ======================================================
    # REPRODUCTION PHASE
    # ======================================================

    def reproduction_phase(self, organisms):

        reports = []

        for organism in organisms:

            if not organism.alive:
                continue

            environment = self.get_environment(organism)

            report = self.replication_engine.replicate(
                organism,
                environment
            )

            reports.append(report)

            if report.success:

                daughter = report.daughter

                self.events.append({
                    "event": "birth",
                    "turn": self.turn,
                    "parent_id": organism.organism_id,
                    "daughter_id": daughter.organism_id,
                    "generation": daughter.generation,
                    "position": self.population_engine.get_position(
                        daughter.organism_id
                    ),
                    "mutation_count": (
                        report.mutation_report.mutation_count
                        if report.mutation_report is not None
                        else 0
                    )
                })

        return reports

    # ======================================================
    # TURN SUMMARY
    # ======================================================

    def record_turn(self):

        population = (
            self.population_engine.get_living_organisms()
        )

        energies = [
            organism.energy
            for organism in population
        ]

        summary = {
            "turn": self.turn,
            "population": len(population),
            "births": self.population_engine.births,
            "deaths": self.population_engine.deaths,
            "mean_energy": (
                sum(energies) / len(energies)
                if energies else 0.0
            ),
            "minimum_energy": min(energies) if energies else 0.0,
            "maximum_energy": max(energies) if energies else 0.0,
            "maximum_generation": max(
                (
                    organism.generation
                    for organism in population
                ),
                default=0
            )
        }

        self.turn_history.append(summary)

        return summary

    # ======================================================
    # MAIN TURN
    # ======================================================

    def play_turn(self):

        if self.finished:
            return None

        turn_organisms = list(
            self.population_engine.get_living_organisms()
        )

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

    # ======================================================
    # RUN SIMULATION
    # ======================================================

    def run(
        self,
        max_turns,
        ancestor=None,
        starting_position=None
    ):

        if (
            not isinstance(max_turns, int)
            or isinstance(max_turns, bool)
            or max_turns < 1
        ):
            raise ValueError(
                "max_turns must be a positive integer."
            )

        self.max_turns = max_turns

        if not self.population_engine.get_living_organisms():
            self.initialize(
                ancestor=ancestor,
                starting_position=starting_position
            )

        while (
            self.turn < self.max_turns
            and not self.finished
        ):

            self.play_turn()

        if not self.population_engine.get_living_organisms():
            self.finished = True

        return {
            "seed": self.seed,
            "turns_completed": self.turn,
            "max_turns": self.max_turns,
            "extinct": (
                len(self.population_engine.get_living_organisms()) == 0
            ),
            "events": self.events,
            "turn_history": self.turn_history,
            "population_statistics": (
                self.population_engine.get_statistics()
            ),
            "movement_statistics": (
                self.movement_engine.get_statistics()
            ),
            "replication_statistics": (
                self.replication_engine.get_statistics()
            ),
            "organism_statistics": (
                self.organism_engine.get_statistics()
            )
        }
