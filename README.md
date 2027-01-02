# 🦠 Bacterial Evolution Game

### A little world of bacteria, evolution, survival and chaos.

A Python-based bacterial evolution game and artificial-life simulation framework.

The project began as a digital adaptation of a physical laboratory board game. It has gradually evolved into a computational playground for exploring how genomes, gene expression, metabolism, mutation, inheritance, reproduction and environmental selection shape evolving populations.

The basic idea is to generate a world, introduce organisms with different biological capabilities, and let them attempt to survive, reproduce and evolve.

Rather than directly programming evolutionary outcomes, the project aims to build the biological and environmental rules from which those outcomes can emerge.

**Currently a personal side project. Nothing too serious (for now).** 😄

🔗 **Repository:** https://github.com/IRSINGH27/bacterial_evolution_game

---

# 🎮 1. The Game World

## Procedurally Generated Environments

Every game takes place in a procedurally generated world containing different environments.

### Available environments

- 🌊 Deep Sea
- 🌊 Open Ocean
- 🪸 Shallow Ocean
- 🏝️ Island / Terrain

### Map generation

- Configurable map dimensions.
- Random environmental distribution.
- Connected world generation.
- Eight-direction movement (N, NE, E, SE, S, SW, W, NW).
- Explicit neighbour relationships between tiles.
- Configurable world-generation seeds.

Each tile represents a spatial location with an associated environment. Organisms move through this world and experience different environmental conditions.

---

# 🧬 2. OrganismEngine — From Genome to Organism

One of the major developments in this project is the introduction of a dedicated OrganismEngine.

Instead of treating an organism as a collection of manually assigned biological traits, the engine provides a framework for generating and interpreting genomic information.

The architecture separates:

1. Genome generation.
2. Codon-table construction.
3. Gene identification.
4. Genetic translation.
5. Gene expression.
6. Trait generation.
7. Organism construction.

The intended information flow is:

```mermaid
flowchart TD
    A[Binary Genome] --> B[Codon Table]
    B --> C[Gene Detection]
    C --> D[Genetic Translation]
    D --> E[Translated Sequences]
    E --> F[Expression Engine]
    F --> G[Trait Generation]
    G --> H[Organism]
```

## 2.1 Binary Genome Representation

Each organism possesses a binary genome.

The genome is the inherited information from which genes and their associated biological characteristics are derived.

Genome generation is configurable, allowing different genome sizes and genomic configurations to be explored.

This representation provides a common substrate for genetic translation, mutation and inheritance.

## 2.2 Codon Table

The codon table provides the mapping between binary sequences and an abstract genetic alphabet.

A codon is a fixed-length binary sequence. The codon generator enumerates possible binary combinations and associates them with symbols in the configured alphabet.

The current implementation uses configurable codon parameters, including codon size and alphabet configuration.

The alphabet reserves special symbols for gene organization:

- A designated start symbol marks the beginning of a gene.
- A designated stop symbol marks the end of a gene.
- Other symbols represent translated sequence residues.

The alphabet can be expanded within the supported configuration limits.

Conceptually:

```text
Binary Genome
      |
      v
Codon segmentation
      |
      v
Codon lookup
      |
      v
Translated sequence
      |
      v
Gene identification and processing
```

This is an abstract genetic encoding system designed for the simulation. It is not intended to reproduce the complete genetic code of any particular bacterial species.

## 2.3 Gene Detection and Genetic Translation

The GeneticEngine processes the binary genome using the generated codon table.

It identifies gene boundaries using the configured start and stop symbols and translates the corresponding genomic sequences into abstract residue sequences.

This creates an intermediate representation between the raw genome and the expressed phenotype.

It also allows mutations in the binary genome to potentially affect:

- Codon identities.
- Gene boundaries.
- Translated sequences.
- Gene availability.
- Expressed traits.

Consequently, a genomic mutation does not necessarily result in a phenotypic change.

## 2.4 Gene Expression

The ExpressionEngine processes translated genetic information and evaluates its relationship to the configured trait definitions.

Trait expression is based on sequence similarity rather than simply assigning a trait from a single nucleotide or binary position.

The current trait-matching model uses a similarity threshold of 0.30 for identifying sufficiently similar sequences.

This provides a simplified genotype-to-phenotype mapping in which different genomic sequences can potentially produce similar expressed characteristics.

The expression framework is designed to be extended with more sophisticated regulatory and gene-interaction mechanisms.

## 2.5 Trait Generation

The trait generator provides the abstract sequence definitions associated with organism characteristics.

The current organism model includes six major trait categories:

| Category | Examples |
|---|---|
| Energy source | Phototrophy, Chemotrophy |
| Carbon source | Autotrophy, Heterotrophy |
| Electron donor | Lithotrophy, Organotrophy |
| Respiration | Aerobic, Anaerobic |
| Movement | Flagella, Non-motile |
| Shape | Configurable shape-related advantages |

Trait definitions and their associated sequence representations are configurable.

The intention is to allow genomic variation to produce variation in expressed biological capabilities.

---

# ⚡ 3. Organism Costs and Energy Budgets

Biological processes are not free.

The CostEngine estimates costs associated with genomic information and gene translation.

The current cost model separates genome-associated and translation-associated costs.

| Component | Current allocation |
|---|---:|
| Genome cost | 40% |
| Translation cost | 60% |

These fractions are configurable.

The model provides a way to compare the energetic burden of organisms with different genome lengths and translated sequence sizes.

The cost framework is intended to distinguish the cost of maintaining an organism from the additional cost of producing a new organism.

Replication costs are handled separately by the biological replication framework.

---

# 🧫 4. Organism Representation

The Organism class is the data model representing an individual biological entity.

Each organism maintains:

- Unique organism identifier.
- Parent identifier.
- Binary genome.
- Detected genes.
- Expressed traits.
- Energy reserves.
- Generation.
- Survival status.

The organism is deliberately separated from the engines that generate and process it.

This allows the same organism representation to be used by metabolism, mutation, replication, lineage tracking, population simulation and gameplay.

---

# 🌱 5. BioModel — Biological Processes

The BioModel contains processes that operate on organisms and determine their biological performance.

The current architecture includes metabolism, reference organism calculations, replication and lineage tracking.

## 5.1 MetabolismEngine

The MetabolismEngine evaluates the relationship between an organism's expressed traits and its environment.

Environmental compatibility is currently represented through configurable fitness values.

The four environmental fitness categories are:

- Energy source.
- Carbon source.
- Electron donor.
- Respiration.

Fitness values use qualitative signs:

| Value | Interpretation |
|---|---|
| +1 | Advantage |
| 0 | Neutral |
| -1 | Disadvantage |

A simplified environmental contribution is:

$$
F_{\mathrm{env}} =
F_{\mathrm{energy}}+
F_{\mathrm{carbon}}+
F_{\mathrm{donor}}+
F_{\mathrm{respiration}}
$$

Trait similarity contributes to the strength of the environmental effect.

The environmental contribution is converted into an energy yield through a configurable ATP multiplier.

Energy expenditure is evaluated separately and includes:

- Genome-associated costs.
- Translation costs.
- Maintenance costs.
- Replication costs.

The intention is to establish an explicit energy budget in which organisms must balance energy acquisition, maintenance and reproduction.

The numerical values are model assumptions rather than universal biological constants.

## 5.2 ReferenceOrganismEngine

The ReferenceOrganismEngine constructs an idealized reference organism for a given environmental fitness configuration.

It identifies traits with positive environmental fitness and uses their configured ideal sequences to construct a reference genome.

The resulting reference organism provides a baseline for comparing genomic and translation costs.

This is important because the cost of an organism should be interpreted relative to the biological and environmental model being used.

## 5.3 ReplicationEngine

The ReplicationEngine handles organism reproduction.

Replication is controlled by configurable parameters such as:

- Division threshold.
- Daughter initial energy.
- Replication cost multiplier.
- Inheritance fidelity.

The intended process is:

1. Evaluate whether an organism can reproduce.
2. Check the energy and replication-cost requirements.
3. Generate inherited genomic information.
4. Introduce variation through mutation.
5. Construct the offspring.
6. Register the offspring in the population and lineage systems.

The replication framework is being developed around explicit energy constraints rather than arbitrary population growth.

## 5.4 LineageTrackEngine

The LineageTrackEngine maintains the ancestry of organisms.

Each organism can be connected to its parent and descendants, allowing the reconstruction of evolutionary histories.

This makes it possible to distinguish individual survival from the long-term persistence of a lineage.

---

# 🔀 6. Mutation and Evolution

Mutation is handled by a dedicated MutationEngine.

The current mutation framework supports genomic changes through:

- Substitution.
- Insertion.
- Deletion.

Mutation parameters are configurable, including the point mutation rate and the relative probabilities of different mutation operations.

The mutation process can change the binary genome, which may subsequently affect codons, genes, translated sequences and expressed traits.

The important distinction is between:

- A mutation event.
- A genomic sequence change.
- A gene-level change.
- A change in expressed phenotype.
- A change in biological performance.

These are separate outcomes and should be analysed independently.

The long-term objective is to study how genomic variation propagates through expression and metabolism to influence survival and reproduction.

---

# 🌍 7. Environment and Movement

The EnvironmentEngine defines the environmental conditions experienced by organisms.

The MapEngine constructs the spatial world, including tiles, environmental assignments and neighbour relationships.

The MovementEngine determines how organisms move between locations.

Movement capabilities are associated with expressed organism traits, while movement execution is handled independently from decision-making.

This separation allows different player and bot strategies to use the same underlying movement mechanics.

---

# 🤝 8. Biological Interactions

The InteractionEngine provides a separate framework for interactions between organisms.

The current development includes configurable cooperation and resource contributions.

Parameters include:

- Interaction probability.
- Cooperation probability.
- Maximum contribution fraction.
- Benefit-cost ratio.
- Maximum interactions per organism per round.

The interaction framework is intended to support further ecological mechanisms, including:

- Competition.
- Predation.
- Cross-feeding.
- Horizontal gene transfer.
- Cooperative metabolic interactions.

These extensions will allow interactions between organisms to influence their survival and evolutionary trajectories.

---

# 🤖 9. Population and Simulation Engines

The PopulationEngine maintains the population of organisms.

It distinguishes between:

- The complete organism registry, containing living and dead organisms.
- The active population, containing organisms that are currently alive.

This distinction preserves historical information while allowing the simulation to update only active organisms.

The SimulationEngine coordinates the biological processes across simulation turns.

A simplified simulation cycle includes:

1. Movement.
2. Metabolism.
3. Mutation.
4. Replication.
5. Population updates.
6. Event and history recording.

The exact ordering of processes is part of the simulation model and can be extended as the biological framework develops.

---

# 📊 10. Simulation Metrics and Experiments

The project includes a headless simulation framework for executing experiments without requiring interactive gameplay.

This allows the biological engines to be evaluated independently of the user interface.

### Population dynamics

- Initial and final population.
- Population history.
- Peak population.
- Mean population.
- Births and deaths.
- Extinction.
- Population persistence.
- Population growth.

### Energy dynamics

- Organism energy.
- Mean population energy.
- Energy changes over time.
- Energy acquisition and expenditure.

### Evolutionary dynamics

- Maximum generation.
- Mutation events.
- Mutations per turn.
- Genome length.
- Organisms with descendants.
- Lineage persistence.

### Phenotypic diversity

- Trait frequencies.
- Nutritional strategy frequencies.
- Complete phenotype frequencies.
- Shannon diversity.
- Normalized Shannon diversity.

The framework supports repeated experiments across environments and random seeds.

Paired environmental experiments can use the same ancestral genome across different environmental conditions, helping isolate the effects of environmental variation.

Results are exported in structured JSON and CSV formats for further analysis.

---

# 🧠 11. Parameter Optimization

The project includes a Bayesian optimization framework using Optuna's Tree-structured Parzen Estimator (TPE).

The current optimization direction focuses on identifying parameter combinations that support viable and persistent populations.

Parameters being explored include:

- ATP yield multiplier.
- Replication cost multiplier.
- Division threshold.
- Daughter initial energy.

The optimizer evaluates outcomes across multiple environments and replicated simulations.

### Optimization objectives

- Successful reproduction.
- Population persistence.
- Population growth.
- Energy stability.

Environmental success can be configured using different criteria:

- All configured environments must succeed.
- At least one environment must succeed.
- A specified majority of environments must succeed.

The optimization framework is exploratory. A parameter combination that performs well in the current model is not automatically biologically realistic.

The underlying energy budget, biological assumptions and model limitations must still be evaluated independently.

---

# 🏗️ 12. Project Architecture

The project is organized into independent engines with distinct responsibilities.

```text
Engine/
│
├── OrganismEngine/
│   ├── Organism.py
│   ├── OrganismEngine.py
│   ├── GeneticEngine.py
│   ├── ExpressionEngine.py
│   ├── MutationEngine.py
│   ├── CostEngine.py
│   ├── create_codon_table.py
│   ├── create_genome.py
│   ├── create_genome_config.py
│   ├── trait_generator.py
│   └── config/
│
├── BioModel/
│   ├── MetabolismEngine.py
│   ├── ReferenceOrganismEngine.py
│   ├── ReplicationEngine.py
│   └── config/
│
├── EnvironmentEngine/
│   ├── Environment.py
│   └── config/
│
├── MapEngine/
│   ├── Board.py
│   ├── MapEngine.py
│   ├── MapGenerator.py
│   ├── Tile.py
│   └── config/
│
├── MovementEngine/
│   ├── MovementEngine.py
│   └── config/
│
├── InteractionEngine/
│   ├── InteractionEngine.py
│   └── config/
│
├── PopulationEngine/
│   └── PopulationEngine.py
│
├── SimulationEngine/
│   ├── SimulationEngine.py
│   ├── SimulationMetrics.py
│   ├── SimulationRunner.py
│   ├── SimulationExperiment.py
│   ├── SimulationOptimizer.py
│   └── config/
│
└── GameEngine/
    ├── GameController.py
    ├── GameSetup.py
    └── config/
```

The architecture separates organism construction, biological processes, environmental conditions, population dynamics and simulation coordination.

This makes it possible to develop and test individual biological components without tying them directly to the game interface.

---

# 🚧 13. Future Development

The project is still evolving. The following are areas being explored rather than claims of completed functionality.

### 🌱 Resource-dependent metabolism

Move beyond abstract environmental fitness values towards explicit environmental resource pools.

Potential resources include:

- Light.
- Organic carbon.
- Inorganic carbon.
- Electron donors.
- Oxygen.
- Alternative electron acceptors.

Resource availability would constrain metabolic activity and introduce competition between organisms.

### 🧬 Gene regulation and interactions

Develop the relationship between genomic information, gene expression and phenotype.

Potential extensions include regulatory sequences, gene interactions, expression costs and changes in expression under different environmental conditions.

### 🧫 Ecological interactions

Introduce competition, predation, cross-feeding, biofilm formation and horizontal gene transfer.

### 🌍 Spatial ecology

Allow resource availability and environmental conditions to vary across the map, creating spatially structured selection.

### 📈 Evolutionary analysis

Expand the analysis framework with:

- Phylogenetic trees.
- Genetic diversity.
- Phenotypic diversity.
- Lineage survival.
- Ecological niche occupancy.
- Trait transitions.
- Population-level evolutionary trajectories.

### 🎮 Visual simulation

Move beyond terminal-only interaction towards a 2D visual environment.

The biological simulation should remain independent of rendering so that it can run at different speeds, execute large batches of experiments and be visualized interactively.

---

# 🛠️ 14. Running the Project

Clone the repository:

```bash
git clone https://github.com/IRSINGH27/bacterial_evolution_game.git
cd bacterial_evolution_game
```

Install the project dependencies:

```bash
pip install -r requirements.txt
```

The project is under active development. Run modules from the project root using Python's module execution convention where applicable.

For example, the reference organism module can be tested with:

```bash
python -m Engine.BioModel.ReferenceOrganismEngine
```

The simulation and optimization entry points are located under:

```text
Engine/SimulationEngine/
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

---

# 👥 15. Credits and Acknowledgements

## Original Concept — Lab Bugbears (2023–2024)

The original physical board game, *Bacteria: Evolution*, was developed collaboratively by the Lab Bugbears.

The original contributors included Prerna Sudarshan, Ashitha BA, Madhumita and Ganesh Muthu.

The physical game provided the conceptual foundation for this project, introducing the idea of exploring bacterial survival and evolution through gameplay.

## Digital Development and Further Expansion

The present implementation began as a digital adaptation of the original board game but has since developed into a substantially expanded computational project.

The digital implementation, architecture, biological abstractions, organism and genome framework, simulation framework and subsequent development are by **Inder Raj Singh**, with AI-assisted coding and development.

The project acknowledges its collaborative origins while distinguishing the original physical game from the independent digital implementation and its subsequent expansion.

---

*An ongoing personal project. Expect bugs, experiments and evolutionary chaos.* 😄