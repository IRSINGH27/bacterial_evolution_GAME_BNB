from Engine.SimulationEngine.SimulationRunner import SimulationRunner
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


class PopulationSimulationRunner(SimulationRunner):
    """Multi-founder runner; existing SimulationRunner remains unchanged."""

    def build_population_simulation(
        self, ancestor_genome, seed, initial_population=500,
        environment="deep_sea"
    ):
        if not isinstance(initial_population, int) or initial_population < 1:
            raise ValueError("initial_population must be a positive integer.")

        board = self.create_board(seed)
        if environment is not None:
            self.set_uniform_environment(board, environment)

        organism_engine = OrganismEngine(
            initial_energy=self.initial_energy,
            seed=self.derive_seed(seed, 300),
            cost_config_path=str(self.cost_config_path)
        )

        founders = [
            organism_engine.create_organism_from_genome(
                genome=ancestor_genome,
                parent_id=None,
                generation=0,
                initial_energy=self.initial_energy
            )
            for _ in range(initial_population)
        ]

        lineage_engine = LineageTrackEngine()
        population_engine = PopulationEngine(
            lineage_engine=lineage_engine, board=board
        )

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
        mutation_engine = MutationEngine(
            config_path=str(self.mutation_config_path),
            seed=self.derive_seed(seed, 400)
        )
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
        movement_engine = MovementEngine(
            population_engine=population_engine,
            board=board,
            config_path=str(self.movement_config_path),
            seed=self.derive_seed(seed, 600)
        )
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
            environment_override=environment
        )
        simulation.initialize(ancestors=founders)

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
            "founders": founders,
            "ancestor_genome": ancestor_genome
        }

    @staticmethod
    def _organism_record(organism, position, founder_id):
        traits = getattr(organism, "traits", [])
        return {
            "organism_id": organism.organism_id,
            "founder_id": founder_id,
            "parent_id": organism.parent_id,
            "generation": organism.generation,
            "alive": organism.alive,
            "energy": organism.energy,
            "genome": organism.genome,
            "genome_length": len(organism.genome),
            "gene_count": len(getattr(organism, "genes", [])),
            "traits": traits,
            "position_x": position[0] if position is not None else None,
            "position_y": position[1] if position is not None else None
        }

    def run_population_replicate(
        self, seed, initial_population=500, environment="deep_sea",
        max_turns=500
    ):
        ancestor_genome = self.generate_ancestor_genome(seed)
        engines = self.build_population_simulation(
            ancestor_genome=ancestor_genome,
            seed=seed,
            initial_population=initial_population,
            environment=environment
        )
        simulation_result = engines["simulation"].run(max_turns=max_turns)
        population = engines["population_engine"]
        metrics = SimulationMetrics().calculate_all(
            simulation_result, population
        )

        lineage_engine = engines["lineage_engine"]
        root_by_id = {}
        for organism_id, record in lineage_engine.records.items():
            current = record
            while current.parent_id is not None:
                current = lineage_engine.records[current.parent_id]
            root_by_id[organism_id] = current.organism_id

        organism_records = [
            self._organism_record(
                organism,
                population.get_position(organism.organism_id),
                root_by_id[organism.organism_id]
            )
            for organism in population.organisms.values()
        ]

        lineage_records = []
        for founder in engines["founders"]:
            descendants = lineage_engine.get_descendants(founder.organism_id)
            members = [founder.organism_id] + [r.organism_id for r in descendants]
            living_members = [
                organism_id for organism_id in members
                if lineage_engine.records[organism_id].alive
            ]
            lineage_records.append({
                "founder_id": founder.organism_id,
                "descendant_count": len(descendants),
                "total_lineage_size": len(members),
                "living_count": len(living_members),
                "extinct": len(living_members) == 0,
                "maximum_generation": max(
                    (lineage_engine.records[i].generation for i in members),
                    default=0
                ),
                "organism_ids": members
            })

        mutation_records = [
            event for event in simulation_result["events"]
            if event.get("event") in ("turn_mutation", "birth")
            and (
                event.get("event") == "turn_mutation"
                or event.get("mutation_count", 0) > 0
            )
        ]

        return {
            "seed": seed,
            "environment": environment,
            "initial_population": initial_population,
            "simulation": simulation_result,
            "metrics": metrics,
            "ancestor_genome": ancestor_genome,
            "organisms": organism_records,
            "lineages": lineage_records,
            "mutation_events": mutation_records
        }
