from copy import deepcopy


class PopulationEngine:

    def __init__(self, lineage_engine, board=None):
        self.lineage_engine = lineage_engine
        self.board = board
        self.organisms = {}
        self.active_organisms = {}
        self.positions = {}
        self.births = 0
        self.deaths = 0

    def set_board(self, board):
        if board is None:
            raise ValueError("Board cannot be None.")
        for position in self.positions.values():
            if board.get_tile(position) is None:
                raise ValueError(
                    f"Existing organism position is absent from board: {position}"
                )
        self.board = board

    def _validate_position(self, position):
        if position is None:
            return
        if (
            not isinstance(position, tuple)
            or len(position) != 2
            or not all(isinstance(value, int) for value in position)
        ):
            raise ValueError("Position must be a GridCoordinate tuple: (x, y).")
        if self.board is not None and self.board.get_tile(position) is None:
            raise ValueError(f"Position does not exist on the board: {position}")

    def register_organism(self, organism, position=None, count_as_birth=True):
        organism_id = organism.organism_id
        if organism_id in self.organisms:
            raise ValueError(f"Organism already registered: {organism_id}")
        if not organism.alive:
            raise ValueError("Cannot register a dead organism.")
        self._validate_position(position)

        # Register ancestry before population membership.
        self.lineage_engine.register_organism(organism)
        self.organisms[organism_id] = organism
        self.active_organisms[organism_id] = organism

        if position is not None:
            self.positions[organism_id] = position

        if count_as_birth:
            self.births += 1
        return organism

    def register_death(self, organism_id):
        if organism_id not in self.organisms:
            raise ValueError(f"Unknown organism: {organism_id}")
        organism = self.organisms[organism_id]
        if not organism.alive:
            return False

        self.lineage_engine.register_death(organism_id)
        organism.die()
        self.active_organisms.pop(organism_id, None)
        self.deaths += 1
        return True

    def get_organism(self, organism_id):
        return self.organisms.get(organism_id)

    def get_living_organisms(self):
        return list(self.active_organisms.values())

    def get_dead_organisms(self):
        return [
            organism for organism in self.organisms.values()
            if not organism.alive
        ]

    def get_organism_count(self):
        return len(self.active_organisms)

    def set_position(self, organism_id, position):
        if organism_id not in self.active_organisms:
            raise ValueError(f"Organism is not active: {organism_id}")
        self._validate_position(position)
        if position is None:
            self.positions.pop(organism_id, None)
        else:
            self.positions[organism_id] = position
        return position

    def move_organism(self, organism_id, new_position):
        return self.set_position(organism_id, new_position)

    def get_position(self, organism_id):
        return self.positions.get(organism_id)

    def get_organisms_at(self, position):
        self._validate_position(position)
        return [
            organism for organism_id, organism in self.active_organisms.items()
            if self.positions.get(organism_id) == position
        ]

    def get_nearby_organisms(self, organism_id, include_same_tile=True):
        if self.board is None:
            raise RuntimeError("A Board must be supplied to find nearby organisms.")
        if organism_id not in self.active_organisms:
            raise ValueError(f"Organism is not active: {organism_id}")

        position = self.positions.get(organism_id)
        if position is None:
            raise ValueError(f"Organism has no assigned position: {organism_id}")

        tile = self.board.get_tile(position)
        if tile is None:
            raise ValueError(f"Organism position is not on the board: {position}")

        neighbouring_positions = set(tile.neighbours.values())
        if include_same_tile:
            neighbouring_positions.add(position)

        return [
            other for other_id, other in self.active_organisms.items()
            if other_id != organism_id
            and self.positions.get(other_id) in neighbouring_positions
        ]

    def get_population_snapshot(self):
        return [
            {
                "organism": deepcopy(organism.get_state()),
                "position": self.positions.get(organism_id)
            }
            for organism_id, organism in self.organisms.items()
        ]

    def get_statistics(self):
        living = len(self.active_organisms)
        total = len(self.organisms)
        generations = [
            organism.generation
            for organism in self.active_organisms.values()
        ]
        return {
            "total_registered": total,
            "living_organisms": living,
            "dead_organisms": total - living,
            "births": self.births,
            "deaths": self.deaths,
            "maximum_living_generation": max(generations, default=0),
            "occupied_positions": len(set(self.positions.values()))
        }

    def validate_population(self):
        errors = []
        expected_active = {
            organism_id for organism_id, organism in self.organisms.items()
            if organism.alive
        }
        if set(self.active_organisms) != expected_active:
            errors.append("Active population does not match organism alive states.")

        for organism_id, organism in self.organisms.items():
            lineage_record = self.lineage_engine.get_organism(organism_id)
            if lineage_record is None:
                errors.append(f"Missing lineage record: {organism_id}")
                continue
            if lineage_record.alive != organism.alive:
                errors.append(f"Lineage alive state mismatch: {organism_id}")
            if organism_id in self.active_organisms and not organism.alive:
                errors.append(f"Dead organism in active population: {organism_id}")
            if organism_id in self.positions:
                try:
                    self._validate_position(self.positions[organism_id])
                except ValueError as error:
                    errors.append(str(error))

        return {"valid": not errors, "errors": errors}
