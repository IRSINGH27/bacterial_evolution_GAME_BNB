from dataclasses import dataclass, field


@dataclass
class LineageRecord:

    organism_id: str
    parent_id: str
    generation: int

    children: list = field(default_factory=list)

    alive: bool = True


class LineageTrackEngine:

    def __init__(self):

        self.records = {}

        self.total_registered = 0
        self.total_deaths = 0

    # --------------------------------------------------
    # REGISTRATION
    # --------------------------------------------------

    def register_organism(self, organism):

        organism_id = organism.organism_id
        parent_id = organism.parent_id
        generation = organism.generation

        if organism_id in self.records:
            raise ValueError(
                f"Organism already registered: {organism_id}"
            )

        # Validate initial organism.
        if parent_id is None:

            if generation != 0:
                raise ValueError(
                    "Initial organisms must have generation 0."
                )

        # Validate daughter organism.
        else:

            if parent_id not in self.records:
                raise ValueError(
                    f"Parent not found in lineage records: {parent_id}"
                )

            parent_record = self.records[parent_id]

            if generation != parent_record.generation + 1:
                raise ValueError(
                    "Daughter generation must be exactly one "
                    "greater than its parent's generation."
                )

        record = LineageRecord(
            organism_id=organism_id,
            parent_id=parent_id,
            generation=generation,
            alive=organism.alive
        )

        self.records[organism_id] = record

        # Connect parent and daughter.
        if parent_id is not None:

            self.records[parent_id].children.append(
                organism_id
            )

        self.total_registered += 1

        return record

    # --------------------------------------------------
    # DEATH TRACKING
    # --------------------------------------------------

    def register_death(self, organism_id):

        if organism_id not in self.records:
            raise ValueError(
                f"Unknown organism: {organism_id}"
            )

        record = self.records[organism_id]

        if not record.alive:
            return False

        record.alive = False
        self.total_deaths += 1

        return True

    # --------------------------------------------------
    # LINEAGE RETRIEVAL
    # --------------------------------------------------

    def get_organism(self, organism_id):

        return self.records.get(organism_id)

    def get_ancestors(self, organism_id):

        if organism_id not in self.records:
            raise ValueError(
                f"Unknown organism: {organism_id}"
            )

        ancestors = []

        current = self.records[organism_id]

        while current.parent_id is not None:

            parent = self.records[current.parent_id]

            ancestors.append(parent)
            current = parent

        return ancestors

    def get_descendants(self, organism_id):

        if organism_id not in self.records:
            raise ValueError(
                f"Unknown organism: {organism_id}"
            )

        descendants = []

        stack = list(
            self.records[organism_id].children
        )

        while stack:

            current_id = stack.pop()

            current = self.records[current_id]

            descendants.append(current)

            stack.extend(current.children)

        return descendants

    # --------------------------------------------------
    # LINEAGE STATISTICS
    # --------------------------------------------------

    def get_statistics(self):

        living = sum(
            record.alive
            for record in self.records.values()
        )

        return {
            "total_registered": self.total_registered,
            "living_organisms": living,
            "dead_organisms": self.total_deaths,
            "total_lineages": sum(
                record.parent_id is None
                for record in self.records.values()
            ),
            "maximum_generation": max(
                (
                    record.generation
                    for record in self.records.values()
                ),
                default=0
            )
        }

    # --------------------------------------------------
    # LINEAGE TREE
    # --------------------------------------------------

    def get_lineage_tree(self, organism_id):

        if organism_id not in self.records:
            raise ValueError(
                f"Unknown organism: {organism_id}"
            )

        record = self.records[organism_id]

        return {
            "organism_id": record.organism_id,
            "generation": record.generation,
            "alive": record.alive,
            "children": [
                self.get_lineage_tree(child_id)
                for child_id in record.children
            ]
        }
