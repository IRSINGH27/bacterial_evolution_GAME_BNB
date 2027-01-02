# 🦠 Bacterial Evolution Game

### A little world of bacteria, evolution, survival and chaos.

A Python-based bacterial evolution game and artificial-life simulation framework.

The project began as a digital adaptation of a physical laboratory board game. It has gradually evolved into a computational playground for exploring how genomic information, gene expression, metabolism, mutation, inheritance, reproduction and environmental selection shape evolving populations.

The idea is to generate a world, introduce organisms with different biological capabilities, and let them attempt to survive, reproduce and evolve.

Rather than directly programming evolutionary outcomes, the project aims to construct the biological and environmental rules from which those outcomes emerge.

**Currently a personal side project. Nothing too serious (for now).** 😄

🔗 **Repository:** https://github.com/IRSINGH27/bacterial_evolution_game

---

# 🎮 1. The Game World

## 1.1 Procedurally Generated Environments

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

Instead of treating an organism as a collection of independently assigned traits, the engine provides a framework for generating and interpreting genomic information.

The architecture separates:

1. Genome generation.
2. Codon-table construction.
3. Gene identification.
4. Genetic translation.
5. Gene expression.
6. Trait generation.
7. Organism construction.

The conceptual information flow is:

```mermaid
flowchart TD
    A[Binary Genome] --> B[Codon Table]
    B --> C[Codon Translation]
    C --> D[Gene Identification]
    D --> E[Translated Gene Sequences]
    E --> F[Expression Engine]
    F --> G[Platonic Trait Matching]
    G --> H[Expressed Phenotype]
    H --> I[Organism]
```

## 2.1 Binary Genome Representation

Each organism possesses a binary genome.

The genome is the inherited information from which genes and their associated biological characteristics are derived.

Genome generation is configurable, allowing different genome sizes and genomic configurations to be explored.

The binary representation provides a common substrate for genetic translation, mutation and inheritance.

This means that biological characteristics are not necessarily encoded as direct labels inside the organism. Instead, they emerge through the processing of genomic information.

## 2.2 Codon Table Generation

The codon table provides the mapping between binary sequences and an abstract genetic alphabet.

A codon is a fixed-length binary sequence.

For a codon length of $n$ bits, the number of possible binary codons is:

$$
N_{\mathrm{codons}}=2^n
$$

For example, a hypothetical 4-bit codon system has:

$$
2^4=16
$$

possible binary combinations.

The codon-table generator enumerates the possible binary combinations and associates them with symbols from a configurable alphabet.

The alphabet contains:

- A designated start symbol.
- A designated stop symbol.
- Symbols representing translated residues.

The alphabet configuration can be expanded within the supported limits.

### Example: A degenerate codon table

A simplified illustrative mapping might look like this:

| Binary codon | Translated symbol |
|---|---|
| `0000` | B |
| `0001` | B |
| `0010` | C |
| `0011` | C |
| `0100` | D |
| `0101` | D |
| `0110` | E |
| `0111` | E |
| `1000` | F |
| `1001` | F |
| ... | ... |

In this example, multiple binary codons translate into the same symbol.

This property is called **codon degeneracy**.

### What is codon degeneracy?

Codon degeneracy occurs when more than one codon represents the same translated symbol.

For example:

$$
0000 \rightarrow B
$$

$$
0001 \rightarrow B
$$

Both binary sequences produce the same translated residue.

Consequently, a mutation that changes `0000` into `0001` changes the genome but does not change the translated sequence.

This is analogous to a synonymous mutation in a genetic coding system, although the project's abstract alphabet is not intended to reproduce the complete biological genetic code.

### Why introduce degeneracy?

Degeneracy creates an important distinction between genomic and functional variation.

A mutation can produce different outcomes:

1. **Synonymous change:** The binary genome changes, but the translated symbol remains identical.
2. **Non-synonymous change:** The binary genome changes and produces a different translated symbol.
3. **Gene-boundary change:** A mutation affects the recognition of a start or stop symbol.
4. **Gene-structure change:** Insertions or deletions alter the downstream codon reading structure.

This means that not every mutation needs to produce a phenotypic change.

It also allows multiple distinct genomes to encode equivalent translated sequences.

The codon table is generated from configuration rather than relying on manually assigned binary-to-symbol mappings.

## 2.3 Genetic Translation and Gene Identification

The GeneticEngine processes the binary genome using the generated codon table.

The genome is segmented into codons, which are translated into the configured symbolic alphabet.

The translated sequence is then processed to identify gene boundaries using the designated start and stop symbols.

A simplified representation:

```text
Binary genome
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
Start / Stop recognition
      |
      v
Identified genes
      |
      v
Translated gene sequences
```

For example:

```text
Illustrative translated sequence:

... START B C D E F STOP ...

                 |
                 v

Identified gene:

       START B C D E F STOP
```

The resulting gene sequences provide the input for the expression framework.

Mutations can therefore affect codon identities, translated sequences, gene boundaries and the availability of genes.

## 2.4 Gene Expression

The ExpressionEngine processes translated genetic information and evaluates its relationship to configured trait definitions.

The model uses sequence similarity to connect translated genes with biological traits.

Instead of requiring an exact sequence match, an organism can express a trait when its translated sequence is sufficiently similar to the corresponding ideal representation.

This allows genomic variation to influence phenotype gradually.

The expression framework is separate from genome generation and genetic translation, allowing each process to be modified independently.

---

# 🧩 3. Platonic Traits — Ideal Representations of Biological Functions

An important concept in the trait-generation framework is the use of **Platonic traits**.

A Platonic trait is an ideal sequence representation associated with a particular biological characteristic.

Rather than assigning a trait directly from a gene identifier, the ExpressionEngine compares translated genetic sequences against these ideal representations.

The current model uses six major trait categories.

| Category | Examples |
|---|---|
| Energy source | Phototrophy, Chemotrophy |
| Carbon source | Autotrophy, Heterotrophy |
| Electron donor | Lithotrophy, Organotrophy |
| Respiration | Aerobic, Anaerobic |
| Movement | Flagella, Non-motile |
| Shape | Configurable shape-related advantages |

Trait definitions and their ideal sequence representations are stored in configuration.

## 3.1 Example: An Ideal Platonic Trait

Consider a hypothetical ideal sequence representing a particular trait:

```text
Platonic trait:

START A B C D E F STOP
```

An organism might contain a translated gene sequence:

```text
Organism gene:

START A B C X E F STOP
```

The organism's sequence is not identical to the ideal sequence, but it may still be sufficiently similar to represent the same biological capability.

The ExpressionEngine evaluates sequence similarity and compares the result against a configurable threshold.

The current similarity threshold is:

$$
S_{\mathrm{threshold}}=0.30
$$

The conceptual expression condition is:

$$
S(G,T)\geq S_{\mathrm{threshold}}
$$

where:

- $G$ is the translated gene sequence.
- $T$ is the ideal Platonic trait sequence.
- $S$ is the sequence similarity score.

If the similarity reaches the configured threshold, the corresponding trait can be considered expressed.

The exact sequence-matching procedure is defined by the expression implementation.

## 3.2 Why use Platonic traits?

This representation provides several useful properties:

- Different genomic sequences can potentially express the same trait.
- Mutations can increase or decrease similarity to an ideal trait.
- A genomic mutation does not necessarily alter the phenotype.
- Multiple genetic representations can produce similar biological capabilities.
- Trait expression can be evaluated independently from the raw binary genome.

The ideal sequences are computational representations of biological characteristics. They are not literal genes, experimentally determined proteins or universal biological sequences.

## 3.3 Trait Generation and Randomization

The trait-generation framework creates ideal representations for the configured biological traits.

The current sequence alphabet uses a limited set of translated residues, initially A–F, with configurable sequence generation.

Ideal sequence lengths and generation parameters can be configured.

The use of randomized ideal representations avoids manually assigning a single arbitrary sequence to every trait.

This also provides a basis for exploring how sequence length, sequence similarity and genomic variation affect phenotype generation.

## 3.4 Cooperation and Combined Trait Contributions

The Platonic trait framework can also be extended to interactions between organisms.

Two organisms may possess partial matches to the same ideal trait.

During a cooperative interaction, their contributions can be combined to produce a stronger effective trait score.

The current cooperation design aims for a combined score that:

- Is greater than the individual average when cooperation is beneficial.
- Does not simply equal the sum of the individual scores.
- Is bounded by a maximum score of 1.

Conceptually:

$$
S_{\mathrm{combined}}\leq 1
$$

This allows organisms with incomplete individual capabilities to potentially benefit from cooperation.

An interaction-derived effective trait score is distinct from the organism's inherited genome and expressed phenotype. Cooperation does not automatically rewrite either.

---

# ⚡ 4. CostEngine — The Energetic Cost of Biological Information

Biological information and its expression have energetic costs.

The CostEngine estimates costs associated with genomic information and translated sequences.

The current cost model separates two components:

| Component | Cost allocation |
|---|---:|
| Genome-associated cost | 40% |
| Translation-associated cost | 60% |

These fractions are configurable.

### Genome cost

Genome cost is associated with the amount of genomic information maintained by an organism.

### Translation cost

Translation cost is associated with the translated sequence information produced from the genome.

The cost framework allows organisms with different genome lengths and translated sequence sizes to have different energetic requirements.

The intended distinction is between maintaining an organism and producing a new organism. Replication costs are handled separately by the replication framework.

---

# 🧫 5. Organism Representation

The Organism class represents an individual biological entity.

Each organism maintains:

- Unique organism identifier.
- Parent identifier.
- Binary genome.
- Detected genes.
- Expressed traits.
- Energy reserves.
- Generation.
- Survival status.

The organism is separated from the engines that generate and process it.

This allows the same organism representation to be used by metabolism, mutation, replication, lineage tracking, population simulation and gameplay.

---

# 🌱 6. BioModel — Biological Processes

The BioModel contains processes that operate on organisms and determine their biological performance.

The current architecture includes metabolism, reference organism calculations, replication and lineage tracking.

## 6.1 MetabolismEngine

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

The environmental contribution is converted into an energy yield using a configurable ATP multiplier.

Energy expenditure is evaluated separately and includes:

- Genome-associated costs.
- Translation costs.
- Maintenance costs.
- Replication costs.

The objective is to establish an explicit energy budget in which organisms balance energy acquisition, maintenance and reproduction.

The numerical values are configurable model assumptions, not universal biological constants.

## 6.2 ReferenceOrganismEngine

The ReferenceOrganismEngine constructs an idealized reference organism for a given environmental fitness configuration.

It uses the configured ideal trait representations to construct a reference genome and provides a baseline for comparing genomic and translation costs.

This provides a way to normalize organism costs relative to the reference model.

## 6.3 ReplicationEngine

The ReplicationEngine handles organism reproduction.

Replication is controlled through configurable parameters, including:

- Division threshold.
- Daughter initial energy.
- Replication cost multiplier.
- Inheritance fidelity.

The intended process is:

1. Evaluate whether an organism can reproduce.
2. Check energy and replication-cost requirements.
3. Pass inherited genomic information to offspring.
4. Introduce genomic variation through mutation.
5. Construct the offspring.
6. Register the offspring in population and lineage systems.

The framework is designed around explicit energy constraints rather than predetermined population growth.

## 6.4 LineageTrackEngine

The LineageTrackEngine maintains ancestry relationships between organisms.

Each organism can be connected to its parent and descendants, allowing evolutionary histories to be reconstructed.

This makes it possible to distinguish individual survival from long-term lineage persistence.

---

# 🔀 7. Mutation and Inheritance

Mutation is handled by a dedicated MutationEngine.

The current mutation framework supports:

- Substitution.
- Insertion.
- Deletion.

Mutation parameters are configurable, including point mutation rates and the relative probabilities of different mutation operations.

The mutation process changes the binary genome, which can subsequently affect codons, genes, translated sequences and expressed traits.

### Different levels of mutation consequences

| Level | Possible outcome |
|---|---|
| Genome | Binary sequence changes |
| Codon | Codon identity changes |
| Translation | Translated residue changes |
| Gene | Gene sequence or boundaries change |
| Expression | Trait similarity changes |
| Phenotype | Biological characteristic changes |
| Fitness | Metabolic or survival consequences change |

A mutation may be synonymous, may alter gene structure, or may affect trait expression.

This separation is important for studying how genomic variation propagates through biological processes.

---

# 🌍 8. Environment, Map and Movement

The EnvironmentEngine defines environmental conditions.

The MapEngine constructs the spatial world, including tiles, environmental assignments and neighbour relationships.

The MovementEngine determines how organisms move between locations.

Movement capabilities are associated with expressed organism traits, while movement execution is handled independently from decision-making.

This allows different player and bot strategies to use the same underlying movement mechanics.

---

# 🤝 9. InteractionEngine — Cooperation and Ecological Interactions

The InteractionEngine provides a separate framework for interactions between organisms.

The current development includes configurable cooperation and resource contributions.

Parameters include:

- Interaction probability.
- Cooperation probability.
- Maximum contribution fraction.
- Benefit-cost ratio.
- Maximum interactions per organism per round.

The framework is intended to support further ecological mechanisms, including:

- Competition.
- Predation.
- Cross-feeding.
- Horizontal gene transfer.
- Cooperative metabolic interactions.

These extensions will allow interactions between organisms to influence survival and evolutionary trajectories.

---

# 🤖 10. Population and Simulation Engines

The PopulationEngine maintains the population of organisms.

It distinguishes between:

- The complete organism registry, containing living and dead organisms.
- The active population, containing organisms that are currently alive.

This preserves historical information while allowing the simulation to update active organisms.

The SimulationEngine coordinates biological processes across simulation turns.

A simplified simulation cycle includes:

1. Movement.
2. Metabolism.
3. Mutation.
4. Replication.
5. Population updates.
6. Event and history recording.

The precise ordering of processes is part of the evolving simulation model.

---

# 📊 11. Simulation Metrics and Experiments

The project includes a headless simulation framework for executing experiments without requiring interactive gameplay.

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

Results are exported in structured JSON and CSV formats.

---

# 🧠 12. Bayesian Parameter Optimization

The project includes a parameter optimization framework using Optuna's Tree-structured Parzen Estimator (TPE).

The current optimization direction focuses on identifying parameter combinations that support viable and persistent populations.

Parameters being explored include:

- ATP yield multiplier.
- Replication cost multiplier.
- Division threshold.
- Daughter initial energy.

### Optimization objectives

- Successful reproduction.
- Population persistence.
- Population growth.
- Energy stability.

Environmental success can be configured using different criteria:

- All configured environments must succeed.
- At least one environment must succeed.
- A specified majority of environments must succeed.

The optimizer evaluates parameter combinations across replicated simulations.

Optimization is exploratory. A parameter combination that performs well in the current model is not automatically biologically realistic.

The underlying energy budget, biological assumptions and model limitations must still be evaluated independently.

---

# 🏗️ 13. Project Architecture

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

The architecture separates organism construction, genetic processing, biological processes, environmental conditions, population dynamics and simulation coordination.

This allows individual components to be developed and tested independently of the game interface.

---

# 🚧 14. Future Development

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

Resource availability would constrain metabolic activity and introduce competition.

### 🧬 Gene regulation and interactions

Develop the relationship between genomic information, gene expression and phenotype.

Potential extensions include:

- Regulatory sequences.
- Gene interactions.
- Expression levels.
- Environmental regulation.
- Expression-associated energetic costs.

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

# 🛠️ 15. Running the Project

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

Simulation and optimization entry points are located under:

```text
Engine/SimulationEngine/
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

---

# 👥 16. Credits and Acknowledgements

## Original Concept — Lab Bugbears (2023–2024)

The original physical board game, *Bacteria: Evolution*, was developed collaboratively by the Lab Bugbears.

The original contributors included Prerna Sudarshan, Ashitha BA, Madhumita and Ganesh Muthu.

The physical game provided the conceptual foundation for this project, introducing the idea of exploring bacterial survival and evolution through gameplay.

## Digital Development and Further Expansion

The present implementation began as a digital adaptation of the original board game but has since developed into a substantially expanded computational project.

The digital implementation, architecture, biological abstractions, genome and organism framework, simulation framework and subsequent development are by **Inder Raj Singh**, with AI-assisted coding and development.

The project acknowledges its collaborative origins while distinguishing the original physical game from the independent digital implementation and its subsequent expansion.

---

*An ongoing personal project. Expect bugs, experiments and evolutionary chaos.* 😄