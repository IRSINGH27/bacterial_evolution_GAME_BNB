
import random
from pathlib import Path

from Engine.MapEngine.MapEngine import MapEngine
from Engine.OrganismEngine.OrganismEngine import OrganismEngine
from Engine.OrganismEngine.MutationEngine import MutationEngine
from Engine.MovementEngine.MovementEngine import MovementEngine

from Engine.BioModel.MetabolismEngine import MetabolismEngine
from Engine.BioModel.ReferenceOrganismEngine import ReferenceOrganismEngine
from Engine.BioModel.ReplicationEngine import ReplicationEngine
from Engine.BioModel.LineageTrackEngine import LineageTrackEngine

from Engine.PopulationEngine.PopulationEngine import PopulationEngine

from Engine.SimulationEngine.SimulationEngine import SimulationEngine
from Engine.SimulationEngine.SimulationMetrics import SimulationMetrics


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class SimulationRunner:
    """
    Builds and runs independent headless simulations.

    Supports:
        1. Single-environment experiments.
        2. Paired experiments using the same ancestral genome.
        3. Heterogeneous spatial experiments.

    Each experiment receives independent biological engine
    instances and reproducible random-number streams.
    """

    ENVIRONMENTS = [
        "deep_sea",
        "open_ocean",
        "shallow_ocean",
        "island"
    ]

    def __init__(
        self,
        tile_count=60,
        initial_energy=100.0,
        max_turns=100,
        game_config_path=None,
        map_config_path=None,
        movement_config_path=None,
        mutation_config_path=None,
        metabolism_config_path=None,
        fitness_path=None,
        replication_config_path=None,
        cost_config_path=None
    ):

        self.tile_count = int(tile_count)
        self.initial_energy = float(initial_energy)
        self.max_turns = int(max_turns)

        self.game_config_path = game_config_path

        self.map_config_path = self._resolve_path(
            map_config_path,
            "Engine/MapEngine/config/map_generation.json"
        )

        self.movement_config_path = self._resolve_path(
            movement_config_path,
            "Engine/MovementEngine/config/movement.json"
        )

        self.mutation_config_path = self._resolve_path(
            mutation_config_path,
            "Engine/OrganismEngine/config/mutation.json"
        )

        self.metabolism_config_path = self._resolve_path(
            metabolism_config_path,
            "Engine/BioModel/config/metabolism.json"
        )

        self.fitness_path = self._resolve_path(
            fitness_path,
            "Engine/BioModel/config/enviroments_fitness.tsv"
        )

        self.replication_config_path = self._resolve_path(
            replication_config_path,
            "Engine/BioModel/config/replication.json"
        )

        self.cost_config_path = self._resolve_path(
            cost_config_path,
            "Engine/OrganismEngine/config/cost.json"
        )

        self.experiment_results = []

    # ======================================================
    # PATHS AND SEEDS
    # ======================================================

    @staticmethod
    def _resolve_path(path, default):

        if path is None:
            return PROJECT_ROOT / default

        return Path(path).resolve()

    @staticmethod
    def derive_seed(base_seed, offset):

        return (int(base_seed) + int(offset)) % (2 ** 32)

    # ======================================================
    # ANCESTOR GENERATION
    # ======================================================

    def generate_ancestor_genome(self, seed):

        generator_engine = OrganismEngine(
            initial_energy=self.initial_energy,
            seed=self.derive_seed(seed, 100),
            cost_config_path=str(self.cost_config_path)
        )

        ancestor = generator_engine.create_organism()

        return ancestor.genome

    # ======================================================
    # MAP GENERATION
    # ======================================================

    def create_board(self, seed):

        map_engine = MapEngine(
            seed=self.derive_seed(seed, 200),
            config_path=str(self.map_config_path)
        )

        board = map_engine.generate_map(
            self.tile_count
        )

        if board is None:
            board = map_engine.get_board()

        if board is None:
            raise RuntimeError(
                "MapEngine failed to generate a board."
            )

        if not board.is_connected():
            raise RuntimeError(
                "Generated simulation board is not connected."
            )

        return board

    # ======================================================
    # UNIFORM ENVIRONMENT
    # ======================================================

    @staticmethod
    def set_uniform_environment(board, environment_key):

        environment_key = environment_key.lower()

        if environment_key not in SimulationRunner.ENVIRONMENTS:
            raise ValueError(
                f"Unknown environment: {environment_key}"
            )

        tiles = list(board.tiles.values())

        if not tiles:
            raise ValueError(
                "Cannot assign an environment to an empty board."
            )

        environment_class = type(tiles[0].environment)

        selected_environment = None

        for candidate in environment_class:

            candidate_key = getattr(
                candidate,
                "key",
                None
            )

            candidate_name = getattr(
                candidate,
                "name",
                ""
            )

            candidate_value = getattr(
                candidate,
                "value",
                None
            )

            if (
                str(candidate_key).lower() == environment_key
                or str(candidate_name).lower() == environment_key
                or str(candidate_value).lower() == environment_key
            ):
                selected_environment = candidate
                break

        if selected_environment is None:

            raise ValueError(
                f"Could not find environment enum member "
                f"for '{environment_key}'."
            )

        for tile in tiles:
            tile.environment = selected_environment

        return board

    # ======================================================
    # ENGINE CONSTRUCTION
    # ======================================================

    def build_simulation(
        self,
        ancestor_genome,
        seed,
        environment_override=None,
        starting_position=None
    ):

        board = self.create_board(seed)

        if environment_override is not None:

            self.set_uniform_environment(
                board,
                environment_override
            )

        # --------------------------------------------------
        # Organism and cost engines
        # --------------------------------------------------

        organism_engine = OrganismEngine(
            initial_energy=self.initial_energy,
            seed=self.derive_seed(seed, 300),
            cost_config_path=str(self.cost_config_path)
        )

        ancestor = organism_engine.create_organism_from_genome(
            genome=ancestor_genome,
            parent_id=None,
            generation=0,
            initial_energy=self.initial_energy
        )

        # --------------------------------------------------
        # Lineage and population
        # --------------------------------------------------

        lineage_engine = LineageTrackEngine()

        population_engine = PopulationEngine(
            lineage_engine=lineage_engine,
            board=board
        )

        # --------------------------------------------------
        # Metabolism and reference organism
        # --------------------------------------------------

        reference_engine = ReferenceOrganismEngine(
            fitness_path=str(self.fitness_path),
            cost_config_path=str(self.cost_config_path)
        )

        metabolism_engine = MetabolismEngine(
            organism_engine=organism_engine,
            config_path=str(self.metabolism_config_path),
            fitness_path=str(self.fitness_path),
            reference_engine=reference_engine
        )

        # --------------------------------------------------
        # Mutation
        # --------------------------------------------------

        mutation_engine = MutationEngine(
            config_path=str(self.mutation_config_path),
            seed=self.derive_seed(seed, 400)
        )

        # --------------------------------------------------
        # Replication
        # --------------------------------------------------

        replication_engine = ReplicationEngine(
            organism_engine=organism_engine,
            metabolism_engine=metabolism_engine,
            lineage_engine=lineage_engine,
            mutation_engine=mutation_engine,
            config_path=str(self.replication_config_path),
            mutation_config_path=str(self.mutation_config_path),
            seed=self.derive_seed(seed, 500),
            population_engine=population_engine
        )

        # --------------------------------------------------
        # Movement
        # --------------------------------------------------

        movement_engine = MovementEngine(
            population_engine=population_engine,
            board=board,
            config_path=str(self.movement_config_path),
            seed=self.derive_seed(seed, 600)
        )

        # --------------------------------------------------
        # Simulation
        # --------------------------------------------------

        simulation = SimulationEngine(
            organism_engine=organism_engine,
            metabolism_engine=metabolism_engine,
            mutation_engine=mutation_engine,
            replication_engine=replication_engine,
            movement_engine=movement_engine,
            population_engine=population_engine,
            board=board,
            mutation_config_path=str(self.mutation_config_path),
            seed=self.derive_seed(seed, 700),
            environment_override=environment_override
        )

        simulation.initialize(
            ancestor=ancestor,
            starting_position=starting_position
        )

        return {
            "simulation": simulation,
            "organism_engine": organism_engine,
            "metabolism_engine": metabolism_engine,
            "mutation_engine": mutation_engine,
            "replication_engine": replication_engine,
            "movement_engine": movement_engine,
            "population_engine": population_engine,
            "lineage_engine": lineage_engine,
            "board": board,
            "ancestor": ancestor
        }

    # ======================================================
    # SINGLE EXPERIMENT
    # ======================================================

    def run_single_experiment(
        self,
        seed,
        ancestor_genome=None,
        environment=None,
        starting_position=None,
        max_turns=None
    ):

        if ancestor_genome is None:

            ancestor_genome = (
                self.generate_ancestor_genome(seed)
            )

        engines = self.build_simulation(
            ancestor_genome=ancestor_genome,
            seed=seed,
            environment_override=environment,
            starting_position=starting_position
        )

        simulation = engines["simulation"]

        simulation_result = simulation.run(
            max_turns=max_turns or self.max_turns
        )

        metrics_engine = SimulationMetrics()

        metrics = metrics_engine.calculate_all(
            simulation_result=simulation_result,
            population_engine=engines["population_engine"]
        )

        result = {
            "seed": seed,
            "environment": environment or "heterogeneous",
            "simulation": simulation_result,
            "metrics": metrics
        }

        self.experiment_results.append(result)

        return result

    # ======================================================
    # PAIRED ENVIRONMENT EXPERIMENT
    # ======================================================

    def run_paired_environment_experiment(
        self,
        seed,
        environments=None,
        max_turns=None
    ):

        if environments is None:
            environments = self.ENVIRONMENTS

        environments = [
            environment.lower()
            for environment in environments
        ]

        invalid = [
            environment
            for environment in environments
            if environment not in self.ENVIRONMENTS
        ]

        if invalid:
            raise ValueError(
                f"Invalid environments: {invalid}"
            )

        # One ancestor genome shared across all treatments.
        ancestor_genome = self.generate_ancestor_genome(
            seed
        )

        # Use the same map topology and starting coordinate
        # for each treatment in this paired comparison.
        reference_board = self.create_board(seed)

        coordinates = list(
            reference_board.tiles.keys()
        )

        starting_rng = random.Random(
            self.derive_seed(seed, 800)
        )

        starting_position = starting_rng.choice(
            coordinates
        )

        results = {}

        for environment in environments:

            result = self.run_single_experiment(
                seed=seed,
                ancestor_genome=ancestor_genome,
                environment=environment,
                starting_position=starting_position,
                max_turns=max_turns
            )

            results[environment] = result

        return {
            "replicate_seed": seed,
            "ancestor_genome_length": len(
                ancestor_genome
            ),
            "starting_position": starting_position,
            "environments": results
        }

    # ======================================================
    # HETEROGENEOUS SPATIAL EXPERIMENT
    # ======================================================

    def run_spatial_experiment(
        self,
        seed,
        ancestor_genome=None,
        max_turns=None
    ):

        if ancestor_genome is None:

            ancestor_genome = (
                self.generate_ancestor_genome(seed)
            )

        return self.run_single_experiment(
            seed=seed,
            ancestor_genome=ancestor_genome,
            environment=None,
            max_turns=max_turns
        )

    # ======================================================
    # MULTIPLE REPLICATES
    # ======================================================

    def run_paired_replicates(
        self,
        replicate_count,
        base_seed=None,
        environments=None,
        max_turns=None
    ):

        if replicate_count < 1:
            raise ValueError(
                "replicate_count must be at least 1."
            )

        results = []

        for replicate_index in range(replicate_count):

            replicate_seed = self.derive_seed(
                base_seed,
                replicate_index * 10000
            )

            result = self.run_paired_environment_experiment(
                seed=replicate_seed,
                environments=environments,
                max_turns=max_turns
            )

            result["replicate"] = replicate_index

            results.append(result)

        return results

    def run_spatial_replicates(
        self,
        replicate_count,
        base_seed=None,
        max_turns=None
    ):

        if replicate_count < 1:
            raise ValueError(
                "replicate_count must be at least 1."
            )

        results = []

        for replicate_index in range(replicate_count):

            replicate_seed = self.derive_seed(
                base_seed,
                replicate_index * 10000
            )

            result = self.run_spatial_experiment(
                seed=replicate_seed,
                max_turns=max_turns
            )

            result["replicate"] = replicate_index

            results.append(result)

        return results
