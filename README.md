# 🦠 Bacterial Evolution Game

### A little world of bacteria, evolution, survival and chaos.

A Python-based, turn-based ASCII bacterial evolution game with an accompanying computational simulation and parameter optimization framework.

The idea is to generate a world, introduce bacteria with different metabolic strategies, and let them explore, adapt, mutate and survive.

Originally conceived as a lab game, this project has gradually evolved into a computational playground for exploring evolutionary dynamics through configurable biological traits, environmental selection, automated simulations and statistical analysis.

**Currently a personal side project. Nothing too serious (for now).** 😄

🔗 **Repository:** https://github.com/IRSINGH27/bacterial_evolution_GAME_BNB

---

# 🎮 The Game

## 🌍 1. Procedurally Generated World

Every game takes place in a randomly generated world consisting of different environments.

### Available environments

- 🌊 Deep Sea
- 🌊 Open Ocean
- 🪸 Shallow Ocean
- 🏝️ Island / Terrain

### Map generation features

- Configurable map dimensions.
- Random environmental distribution.
- Connected world generation.
- Eight-direction movement (N, NE, E, SE, S, SW, W, NW).
- Explicit neighbour relationships between tiles.
- Independent world-generation seeds.

Each generated world provides a different combination of environmental conditions for bacterial exploration and survival.

## 🧬 2. Bacterial Biology

Each bacterium has its own biological state and collection of traits.

### Nutritional strategies

Nutritional strategies are represented through three independently inherited trait categories:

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

### Respiration

- Aerobic
- Anaerobic

### Movement

- Flagella
- Non-motile
- Shape Advantage

Combining all five trait categories gives:

$$
2 \times 2 \times 2 \times 2 \times 3 = 48
$$

possible complete phenotypes.

Initial bacterial traits are randomly generated.

Each bacterium also maintains:

- ATP reserves.
- Current location.
- Generation and parent information.
- Survival status.
- Mutation history.
- Individual simulation statistics.

## 🎲 3. Movement Mechanics

Movement depends on the bacterium's movement strategy.

### Flagella

| Option | Behaviour | ATP cost |
|---|---|---:|
| 1 | Direct movement control | 2 |
| 2 | Random move/pass, selected direction | 1 |
| 3 | Random move/pass and direction | 0 |

### Non-motile

- Randomly determines whether to move.
- Direction is selected randomly.

### Shape Advantage

- Can attempt two independent movement steps per turn.
- Each step is evaluated separately.
- A blocked first step does not prevent the second attempt.

Movement is restricted to valid neighbouring tiles.

Environmental transitions are recorded whenever a bacterium enters a different environment.

## 🔀 4. Mutation and Evolution

Bacteria can change their traits through a mutation system.

### Mutation deck

Mutation magnitude follows a Poisson-based distribution:

$$
P(K=k)=\frac{e^{-\lambda}\lambda^k}{k!}
$$

where:

- $K$ is the number of selected trait categories.
- $\lambda$ is the mutation parameter.

The current configurable parameters are:

| Parameter | Default |
|---|---:|
| Lambda | 1.0 |
| Deck size | 100 |
| Maximum mutation magnitude | 3 |

The mutation deck contains cards representing zero, one, two or three selected trait categories. Cards are shuffled and drawn without replacement.

### Mutable categories

- Energy source
- Carbon source
- Electron donor
- Movement strategy

A mutation event does not necessarily result in a changed phenotype. A randomly selected replacement may be identical to the existing trait.

The simulation distinguishes between:

- Mutation events.
- Mutation categories selected.
- Actual trait changes.
- Nutritional strategy changes.
- Complete phenotype changes.

This distinction allows mutation activity to be analysed separately from its observable evolutionary consequences.

## ⚡ 5. Environmental Fitness and ATP

The environment influences bacterial energy dynamics through four fitness categories:

- Energy source
- Carbon source
- Electron donor
- Respiration

Environmental fitness values are represented as:

| Value | Interpretation |
|---|---|
| +1 | Advantage |
| 0 | Neutral |
| -1 | Disadvantage |

The fitness contributions are combined to calculate the environmental fitness score:

$$
F_{\mathrm{env}} =
F_{\mathrm{energy}}+
F_{\mathrm{carbon}}+
F_{\mathrm{donor}}+
F_{\mathrm{respiration}}
$$

The ATP adjustment is:

$$
\Delta ATP_{\mathrm{env}} =
F_{\mathrm{env}}\times M_{\mathrm{ATP}}
$$

where $M_{\mathrm{ATP}}$ is the configurable ATP fitness multiplier.

The current default multiplier is 2.0.

These environmental fitness values are model assumptions used to represent selective advantages and disadvantages. They are not intended as universal biological classifications.

## ☠️ 6. Survival and Necrosis

ATP determines bacterial survival.

| ATP condition | Outcome |
|---|---|
| $ATP \leq 0$ | Death by ATP depletion |
| $0 < ATP \leq 1000$ | Survives |
| $ATP > 1000$ | Death by ATP overload |

Death events retain their causes for subsequent analysis.

## 🤝 7. Cooperation

Bacteria can interact through a configurable cooperation system.

Cooperation is controlled by parameters including:

- Interaction probability.
- Cooperation probability.
- Maximum contribution fraction.
- Benefit-cost ratio.
- Maximum interactions per bacterium per round.

These parameters allow experiments into the effects of resource sharing and cooperative behaviour on bacterial survival.

The cooperation mechanics are separated from gameplay coordination so that they can also be used by headless simulations.

## 🤖 8. Human and Bot Players

The game supports 2–4 players sharing a common world.

Players can be human-controlled or bot-controlled.

### Available bot strategies

| Bot | Behaviour |
|---|---|
| Random | Randomized movement decisions |
| Survival | Prioritizes environmental ATP potential and energy conservation |
| Explorer | Prefers unexplored locations |
| Adaptive | Evaluates environmental ATP potential and movement costs |

Bot decision-making is separated from movement execution, allowing new strategies to be introduced independently.

Human and bot players can participate in the same game.

## 💾 9. Save and Load

Games can be saved and restored.

The save system preserves:

- Game configuration.
- World-generation seed.
- Board layout and environment assignments.
- Neighbour connections.
- Player information.
- Bacterial states and lineage information.
- Mutation and movement engine states.
- Current round and player index.
- Controller type and bot strategy.

The current multiplayer save format uses schema version 2.

---

# 🔬 Simulation and Computational Experiments

Beyond the interactive game, the project includes a separate simulation framework for running batches of games without requiring human input.

The simulation architecture separates biological mechanics from terminal interaction, allowing the same underlying mechanics to be used in both interactive gameplay and automated experiments.

## 📊 10. Batch Simulation

Multiple independent games can be executed automatically using configurable random seeds.

The framework collects statistics across games and individual bacteria.

### Current measurements

**Survival and energy**

- Survival rates.
- Initial and final ATP.
- ATP gained and consumed.
- Turns survived.
- Death causes.

**Movement and exploration**

- Movement attempts.
- Successful moves.
- Movement success rates.
- Environmental transitions.

**Mutation and phenotype evolution**

- Mutation frequency.
- Mutation categories selected.
- Actual trait changes.
- Initial and final nutritional strategies.
- Initial and final complete phenotypes.
- Nutritional strategy transitions.
- Complete phenotype transitions.

**Population-level behaviour**

- Population history.
- Survivor frequencies.
- Strategy diversity.
- Phenotype diversity.
- Cooperation activity.

The framework also records individual game results, bacterial histories and random seeds to support reproducibility.

## 🧬 11. Phenotype and Evolutionary Analysis

The simulation tracks bacterial phenotypes at multiple stages:

1. Initial phenotype.
2. Phenotype changes during simulation.
3. Final phenotype at survival or death.

Nutritional strategies are analysed independently from respiration and movement.

This allows the analysis to distinguish between changes in metabolic strategy and changes in the complete bacterial phenotype.

### Nutritional strategy diversity

The framework tracks eight possible nutritional strategies.

### Complete phenotype diversity

The framework tracks 48 possible complete phenotypes.

### Diversity measurements

The framework calculates strategy richness and Shannon diversity.

For a collection of strategies with frequencies $p_i$:

$$
H=-\sum_{i=1}^{S}p_i\ln(p_i)
$$

where:

- $S$ is the number of observed strategies.
- $p_i$ is the relative frequency of strategy $i$.

Normalized Shannon diversity is:

$$
H_{\mathrm{norm}}=\frac{H}{\ln(S)}
$$

for $S>1$.

These measurements allow comparisons of nutritional and complete phenotype diversity across simulations.

Survival can also be compared against initial nutritional strategies to investigate whether particular starting phenotypes are associated with better survival under the configured environmental conditions.

## 📈 12. Statistical Analysis and Visualization

Simulation results can be exported as JSON and CSV files.

The analysis pipeline generates visualizations including:

- Population survival curves.
- Individual ATP trajectories.
- Energy dynamics.
- Mutation activity.
- Movement and environmental exploration.
- Death-turn distributions.
- Death-cause distributions.
- Optimization convergence.
- Parameter-performance relationships.
- Phenotypic diversity and strategy frequencies.

The exported statistics can be used to compare different simulation configurations and inspect the behaviour of individual bacteria.

## 🧠 13. Bayesian Parameter Optimization

The project includes a Bayesian optimization framework using Optuna's Tree-structured Parzen Estimator (TPE).

The optimizer explores **27 configurable parameters**.

### General simulation parameters

Seven parameters control the overall simulation:

- ATP fitness multiplier.
- Mutation lambda.
- Interaction probability.
- Cooperation probability.
- Maximum contribution fraction.
- Benefit-cost ratio.
- Maximum interactions per bacterium per round.

### Environmental fitness parameters

The remaining 20 parameters represent individual non-zero environmental fitness values across four categories:

- Energy source.
- Carbon source.
- Electron donor.
- Respiration.

The environmental fitness signs are conserved during optimization. The optimizer changes their magnitudes rather than converting advantages into disadvantages or vice versa.

This preserves the qualitative assumptions of the fitness model while exploring different strengths of environmental selection.

### Optimization objective

The objective is to identify parameter combinations that produce a balanced and interesting ecosystem.

The current objective combines four components:

$$
Score =
0.35S+
0.25A+
0.20E+
0.20M
$$

where:

- $S$ represents survival performance.
- $A$ represents ATP performance relative to a target.
- $E$ represents environmental transition performance relative to a target.
- $M$ represents actual trait-change activity relative to selected mutation categories.

The component scores are calculated and normalized by the experiment framework.

### Correlation analysis

Optimization results can be analysed to investigate relationships between environmental fitness parameters and biological outcomes.

Examples include:

- Fitness magnitudes versus survival.
- Fitness magnitudes versus ATP dynamics.
- Fitness magnitudes versus nutritional strategy frequencies.
- Fitness magnitudes versus strategy survival rates.
- Fitness magnitudes versus nutritional diversity.
- Fitness magnitudes versus complete phenotype diversity.
- Mutation and cooperation parameters versus evolutionary activity.

Pearson correlation is calculated as:

$$
r_{XY}=
\frac{\mathrm{Cov}(X,Y)}
{\sigma_X\sigma_Y}
$$

These correlations are exploratory. Because the optimizer adaptively selects parameter configurations, correlations should not be interpreted as independent causal effects.

Controlled experiments and replicated simulations are needed to investigate causal relationships.

---

# 🏗️ Architecture and Documentation

The project is organized into separate modules for biological modelling, world generation, gameplay, presentation, and computational experiments.

```text
bacterial_evolution_GAME_BNB/
│
├── config/             # Configuration definitions
├── data/               # JSON configuration files
├── docs/               # Project documentation
├── game/               # Gameplay orchestration
├── interface/          # Terminal interface and rendering
├── mechanics/          # Shared biological mechanics
├── organisms/          # Bacteria, traits, mutation and lineage
├── players/            # Human and bot players
├── simulation/         # Headless simulations and optimization
│   └── analysis/       # Statistical analysis and plotting
├── tests/              # Automated tests
├── utils/              # Shared utilities and persistence
├── world/              # Board, tiles and environments
│
├── game_replay.py
├── game_replay_map.py
├── inspect_saves.py
├── lineage_visulizer.py
├── main.py
├── README.md
└── LICENSE.md
```

### Documentation

The `docs/` directory contains detailed project documentation:

| Document | Description |
|---|---|
| `01_PROJECT_OVERVIEW.md` | Project introduction and objectives. |
| `02_PROJECT_STRUCTURE.md` | Directory and file organization. |
| `03_MODULE_REFERENCE.md` | Individual module responsibilities. |
| `04_ARCHITECTURE.md` | System architecture. |
| `05_DEPENDENCY_FLOWCHARTS.md` | Module dependencies and execution flow. |
| `06_BIOLOGICAL_MECHANICS.md` | Biological model and game mechanics. |
| `07_SIMULATION_AND_OPTIMIZATION.md` | Simulation and optimization framework. |
| `AI_HANDOFF.md` | Technical handoff for AI-assisted development. |

The documentation is maintained alongside the source code to make the project easier to understand, extend and maintain.

---

# 🚧 What's Next?

This is still a work in progress. Some of the ideas I'm interested in exploring next:

### 🌱 Resource-dependent metabolism

Move from abstract environmental fitness values towards actual environmental resource pools.

Bacteria will require compatible resources to sustain their metabolic strategies.

### 🧫 Resource competition

Introduce resource consumption and competition between bacteria.

### 🧬 Reproduction and lineage evolution

Allow bacteria to reproduce after reaching an ATP threshold, creating descendants with inherited traits.

### 🎮 Lineage-based gameplay

Allow control to pass to a surviving descendant when the original human-controlled bacterium dies.

### 📍 Game replay and visualization

Build tools to reconstruct:

- World maps.
- Player positions and movement paths.
- Bacterial lineages.
- Trait changes across generations.
- ATP trajectories.

### 🌍 More complex ecosystems

Explore environmental selection, metabolic diversity, resource availability and long-term evolutionary dynamics.

---

# 🛠️ Running the Game

Clone the repository:

```bash
git clone https://github.com/IRSINGH27/bacterial_evolution_GAME_BNB.git
cd bacterial_evolution_GAME_BNB
```

Run the interactive game:

```bash
python main.py
```

Run tests:

```bash
python -m unittest discover -s tests -v
```

### Optional simulation dependencies

The interactive game primarily uses Python's standard library.

For simulation analysis, visualization and Bayesian optimization, install:

```bash
pip install -r requirements.txt
```

## 👥 Credits and Acknowledgements

### Original Concept — Lab Bugbears (2023–2024)

The original concept of *Bacteria: Evolution* emerged through a collaborative effort by the Lab Bugbears, who designed and developed the initial physical board game.

The original game provided the conceptual foundation for this project, introducing the idea of exploring bacterial survival and evolution through gameplay.

### Digital Development and Further Expansion

The present digital version builds upon that foundation but has since evolved considerably beyond the scope of the original board game.

What began as a digital adaptation has developed into an independent computational framework, incorporating procedural world generation, configurable bacterial traits and metabolic strategies, environmental fitness, mutation mechanics, multiple player and bot strategies, automated simulation experiments, statistical analysis and Bayesian parameter optimization.

These additions represent a substantial expansion of the original gameplay concept, with new computational and biological abstractions developed specifically for the digital implementation.

**Digital implementation, architecture and subsequent development:** Inder Raj Singh, with AI-assisted coding and development.

The project acknowledges its collaborative origins while recognizing the independent development and substantial scope of the current implementation.

*This is an ongoing personal project. Expect bugs, experiments and evolutionary chaos.*