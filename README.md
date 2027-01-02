# 🦠 Bacterial Evolution Game

### A little world of bacteria, evolution, survival and chaos.

A Python-based bacterial evolution game and artificial-life simulation framework.

The project began as a digital adaptation of a physical laboratory board game. It has gradually grown into a computational playground for exploring how biological traits, metabolism, environmental selection, mutation, reproduction and ecological interactions can shape evolving populations.

The idea is simple: generate a world, introduce organisms with different biological capabilities, and let them attempt to survive, reproduce and evolve.

What happens next should emerge from the rules of the system rather than from a predetermined outcome.

**Currently a personal side project. Nothing too serious (for now).** 😄

🔗 **Repository:** https://github.com/IRSINGH27/bacterial_evolution_game

---

# 🎮 The Game

## 1. Procedurally Generated World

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

The world provides the spatial and environmental context in which organisms move, interact and experience selection.

## 2. Organism Biology

The project represents organisms as individual biological entities with their own genomes, expressed traits and physiological state.

### Nutritional strategies

The current trait model distinguishes three nutritional dimensions:

| Category | Strategies |
|---|---|
| Energy source | Phototrophy / Chemotrophy |
| Carbon source | Autotrophy / Heterotrophy |
| Electron donor | Lithotrophy / Organotrophy |

These dimensions produce:

$$
2 \times 2 \times 2 = 8
$$

possible nutritional strategy combinations.

### Additional traits

| Category | Strategies |
|---|---|
| Respiration | Aerobic / Anaerobic |
| Movement | Flagella / Non-motile / Shape Advantage |

Combining all five categories gives:

$$
2 \times 2 \times 2 \times 2 \times 3 = 48
$$

possible complete phenotypes.

These categories represent the current simplified phenotype model. The long-term goal is to derive phenotype from genomic information rather than assign traits independently.

### Individual organism state

An organism maintains information such as:

- Unique organism identifier.
- Parent identifier.
- Genome and expressed genes.
- Expressed traits.
- Energy reserves.
- Generation.
- Survival status.
- Mutation and lineage history.

This individual-level representation is important because population-level behaviour should emerge from the behaviour of individual organisms.

## 3. Genome and Gene Expression

The OrganismEngine provides the foundations for representing organisms through binary genomes.

The current architecture separates several biological processes:

- Genome generation.
- Codon-table construction.
- Genetic information processing.
- Gene expression.
- Trait generation.
- Mutation.
- Biological costs.

The intention is to maintain a distinction between genotype and phenotype.

An organism's genome provides the inherited information, while expression determines which biological characteristics are available to the organism.

This also provides room for future developments such as regulatory mechanisms, gene interactions, expression costs and more complex genome organization.

## 4. Metabolism and Energy Dynamics

The BioModel contains the metabolism framework responsible for determining energy acquisition and expenditure.

Environmental fitness is currently represented through configurable fitness values associated with metabolic traits.

The four environmental fitness categories are:

- Energy source.
- Carbon source.
- Electron donor.
- Respiration.

Fitness contributions are represented using qualitative signs:

| Value | Interpretation |
|---|---|
| +1 | Advantage |
| 0 | Neutral |
| -1 | Disadvantage |

The environmental contribution is calculated from expressed traits and their compatibility with the environment.

A simplified representation is:

$$
F_{\mathrm{env}} =
F_{\mathrm{energy}}+
F_{\mathrm{carbon}}+
F_{\mathrm{donor}}+
F_{\mathrm{respiration}}
$$

The resulting environmental contribution is converted into an energy yield using configurable parameters.

Energy expenditure is calculated separately and includes components such as:

- Genome-associated costs.
- Translation costs.
- Maintenance costs.
- Replication costs.

The purpose is to establish an explicit energy budget in which organisms must balance resource acquisition, maintenance and reproduction.

The model is configurable, and its numerical parameters are assumptions to be explored and validated rather than universal biological constants.

## 5. Mutation and Inheritance

Mutation and inheritance are central to the evolutionary framework.

The current architecture separates mutation from organism construction and reproduction.

The intended inheritance process is:

1. An organism reproduces.
2. Its genomic information is passed to its offspring.
3. Mutations can introduce genomic variation.
4. The offspring expresses its inherited genomic information.
5. Its phenotype influences subsequent biological processes.

The mutation framework supports configurable mutation processes, including substitution, insertion and deletion.

Mutation rates, inheritance fidelity and mutation outcomes can be explored through simulation experiments.

An important distinction is maintained between a mutation event and an observable phenotypic change. A genomic change does not necessarily produce a change in expressed traits.

## 6. Replication and Lineage Evolution

The ReplicationEngine handles organism reproduction and the creation of descendants.

The LineageTrackEngine maintains relationships between organisms across generations.

Each organism can be associated with its parent, allowing the simulation to reconstruct ancestry and follow evolutionary histories.

The long-term objective is to make reproduction a consequence of biological energy availability and replication costs.

Rather than treating an individual organism as the ultimate unit of success, the project aims to explore lineage persistence and population-level evolutionary outcomes.

## 7. Movement and Environmental Exploration

Movement is handled separately from organism biology.

Organisms can move between neighbouring tiles according to their movement capabilities and configurable movement costs.

Movement affects the environments organisms experience, creating opportunities for environmental selection and spatial exploration.

The architecture keeps movement execution separate from decision-making, making it possible to introduce different player and bot strategies without changing the underlying movement mechanics.

## 8. Biological Interactions

The InteractionEngine provides a separate framework for interactions between organisms.

The current direction includes configurable cooperation and resource contributions.

Interaction parameters include:

- Interaction probability.
- Cooperation probability.
- Maximum contribution fraction.
- Benefit-cost ratio.
- Maximum interactions per organism per round.

The framework is intended to support more complex ecological relationships in the future, including competition, predation, cross-feeding and horizontal gene transfer.

---

# 🤖 Players and Game Interface

The interactive game supports human and bot-controlled organisms.

The bot framework separates decision-making from biological execution.

### Bot strategies

| Strategy | General behaviour |
|---|---|
| Random | Makes randomized decisions. |
| Survival | Prioritizes survival and energy conservation. |
| Explorer | Favours exploration. |
| Adaptive | Evaluates environmental opportunities and movement costs. |

The intention is to make bot behaviour configurable and extensible without embedding artificial biological advantages into the organisms themselves.

The terminal interface provides a way to interact with the world and inspect organism states.

---

# 🔬 Simulation Framework

The project includes a headless simulation framework that allows biological experiments to run independently of the interactive interface.

This separation is important: the same biological processes should be usable in both gameplay and automated experiments.

## 9. Population Simulation

The PopulationEngine maintains the population of organisms.

It distinguishes between the complete organism registry and the currently living population.

This allows the simulation to retain information about dead organisms, ancestry and historical events while continuing to update active organisms.

The SimulationEngine coordinates the biological processes across simulation turns.

A simplified simulation cycle includes:

1. Movement.
2. Metabolism.
3. Mutation.
4. Replication.
5. Population and event updates.

The precise sequence and timing of processes remain part of the evolving model.

## 10. Simulation Metrics

The simulation framework records individual and population-level measurements.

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

These measurements allow population-level outcomes to be traced back to the biological processes operating at the individual level.

## 11. Controlled Experiments

The simulation framework supports repeated experiments across different environments and random seeds.

Paired environmental experiments allow the same ancestral genomic starting point to be evaluated under different environmental conditions.

This makes it possible to compare environmental outcomes while reducing variation introduced by different initial genomes.

Simulation results can be exported in structured JSON and CSV formats for subsequent statistical analysis.

## 12. Parameter Optimization

The project includes a parameter optimization framework using Optuna and its Tree-structured Parzen Estimator (TPE).

The optimizer explores configurable biological and simulation parameters.

The current optimization direction focuses on:

- ATP yield.
- Replication costs.
- Division thresholds.
- Daughter energy.
- Population persistence.
- Successful reproduction.
- Population growth.
- Energy stability.

Environmental optimization modes allow experiments to require success across all environments, at least one environment, or a specified majority of environments.

The objective is to identify parameter combinations that produce viable and persistent populations under different environmental conditions.

Optimization is treated as an exploratory tool. A high-performing parameter combination is not automatically a biologically realistic one.

The model assumptions and energy budget still need to be evaluated independently.

---

# 🏗️ Architecture

The project is organized around separate engines, each responsible for a specific part of the simulation.

The current architecture is moving toward four broad layers:

| Layer | Responsibility |
|---|---|
| OrganismEngine | Genome, genes, expression, traits, mutation and organism construction. |
| BioModel | Metabolism, energy budgets, replication and lineage tracking. |
| Environment and World Engines | Environments, maps, tiles and spatial structure. |
| Population and Simulation Engines | Population dynamics, simulation execution and experiment coordination. |

Additional components handle interactions, movement, gameplay and presentation.

A simplified view of the architecture:

```mermaid
flowchart TD
    A[OrganismEngine] --> B[Organism]
    A --> C[Genome and Expression]
    A --> D[Mutation]

    B --> E[BioModel]
    E --> F[Metabolism]
    E --> G[Replication]
    E --> H[Lineage Tracking]

    I[EnvironmentEngine] --> J[World and Map]
    J --> K[MovementEngine]

    E --> L[PopulationEngine]
    K --> L
    L --> M[SimulationEngine]

    N[InteractionEngine] --> L
    M --> O[SimulationMetrics]
    O --> P[SimulationExperiment]
    P --> Q[SimulationOptimizer]
```

The architecture is being developed to keep biological processes independent from game presentation and experimental analysis.

---

# 🚧 What's Next?

The project is still under active development. The following are areas being explored rather than claims of completed functionality.

### 🌱 1. Resource-dependent metabolism

Move beyond abstract environmental fitness scores towards explicit environmental resource pools.

Resources could include:

- Light.
- Organic carbon.
- Inorganic carbon.
- Electron donors.
- Oxygen.
- Alternative electron acceptors.

Organisms would acquire energy through compatible metabolic strategies, while resource availability would constrain their growth.

### 🧬 2. More complete evolutionary dynamics

Develop the relationship between genome, gene expression, phenotype, mutation, inheritance and reproduction.

The goal is to allow evolutionary outcomes to emerge from individual-level biological processes.

### 🧫 3. Ecological interactions

Introduce:

- Resource competition.
- Cross-feeding.
- Predation.
- Horizontal gene transfer.
- Biofilm formation.
- Cooperative metabolic interactions.

### 🌍 4. Spatial ecology

Make environmental conditions and resource availability vary across the map.

This could allow organisms to develop different ecological strategies depending on their location and the organisms around them.

### 📊 5. Evolutionary analysis

Expand the analysis framework to include:

- Phylogenetic trees.
- Genetic diversity.
- Phenotypic diversity.
- Lineage survival.
- Ecological niche occupancy.
- Trait transitions.
- Population-level evolutionary trajectories.

### 🎮 6. Visual simulation

Move beyond terminal-only interaction towards a 2D visual environment.

The biological simulation should remain independent of the rendering system so that it can run at different speeds, generate large batches of experiments and be visualized interactively.

---

# 🛠️ Running the Project

Clone the repository:

```bash
git clone https://github.com/IRSINGH27/bacterial_evolution_game.git
cd bacterial_evolution_game
```

The project is under active development. Entry points and module execution commands may change as the architecture evolves.

For the interactive game, use the current game entry point.

For headless experiments and optimization, use the corresponding modules under `Engine/SimulationEngine/`.

Install the dependencies listed in `requirements.txt`:

```bash
pip install -r requirements.txt
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

---

# 👥 Credits and Acknowledgements

## Original Concept — Lab Bugbears (2023–2024)

The original physical board game, *Bacteria: Evolution*, was developed collaboratively by the Lab Bugbears.

The original contributors included Prerna Sudarshan, Ashitha BA, Madhumita and Ganesh Muthu.

The physical game provided the conceptual foundation for this project, introducing the idea of exploring bacterial survival and evolution through gameplay.

## Digital Development and Further Expansion

The present implementation began as a digital adaptation of the original board game but has since developed into a substantially expanded computational project.

The digital implementation, architecture, biological abstractions, simulation framework and subsequent development are by **Inder Raj Singh**, with AI-assisted coding and development.

The project acknowledges its collaborative origins while distinguishing the original physical game from the independent digital implementation and its subsequent expansion.

---

*An ongoing personal project. Expect bugs, experiments and evolutionary chaos.* 😄