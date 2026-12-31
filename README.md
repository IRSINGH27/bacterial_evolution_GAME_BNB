# 🦠 Bacterial Evolution Game

### A little world of bacteria, evolution, survival and chaos.

A Python-based, turn-based ASCII bacterial evolution game.

The idea is to generate a world, introduce bacteria with different metabolic strategies, and let them explore, adapt, mutate and survive.

Originally conceived as a lab game, this project is gradually becoming a playground for exploring evolutionary dynamics through computational simulations.

**Currently a fun side project. Nothing too serious (for now).** 😄

🔗 **Repository:** https://github.com/IRSINGH27/bacterial_evolution_GAME_BNB

---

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

The result is a different world to explore in each game.

## 🧬 2. Bacterial Biology

Each bacterium has its own biological state and collection of traits.

### Nutritional strategies

Three independently represented metabolic dimensions:

| Category | Strategies |
|---|---|
| Energy source | Phototrophy / Chemotrophy |
| Carbon source | Autotrophy / Heterotrophy |
| Electron donor | Lithotrophy / Organotrophy |

### Respiration
- Aerobic
- Anaerobic

### Movement
- Flagella
- Non-motile
- Shape Advantage

Initial bacterial traits are randomly generated.

Each bacterium also maintains:
- ATP reserves.
- Current location.
- Generation and parent information.
- Survival status.
- Mutation history.

## 🎲 3. Movement Mechanics

Movement depends on the bacterium's movement strategy.

### Flagella
Three movement options:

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

Environmental transitions are detected whenever a bacterium enters a different environment.

## 🔀 4. Mutation and Evolution

Bacteria can change their traits through a mutation system.

### Mutation deck

Mutation magnitude follows a Poisson-based distribution.

Current configurable parameters:

| Parameter | Default |
|---|---:|
| Lambda | 1.0 |
| Deck size | 100 |
| Maximum mutation magnitude | 3 |

The deck contains cards representing zero, one, two or three selected trait categories.

Cards are shuffled and drawn without replacement.

### Mutable categories
- Energy source
- Carbon source
- Electron donor
- Movement strategy

A mutation event does not necessarily mean that a trait changes: a randomly selected replacement can be identical to the existing trait.

This distinction is tracked in the simulation statistics.

## ⚡ 5. Environmental Fitness and ATP

The environment influences bacterial energy dynamics.

Each bacterium is evaluated using four fitness categories:

- Energy source
- Carbon source
- Electron donor
- Respiration

Fitness contributions are represented as:

| Value | Interpretation |
|---|---|
| +1 | Advantage |
| 0 | Neutral |
| -1 | Disadvantage |

The contributions are summed and multiplied by the configured ATP fitness multiplier.

**ATP adjustment = Total fitness × ATP fitness multiplier**

The current default multiplier is 2.0.

These environmental fitness values are game-model assumptions rather than universal biological classifications.

## ☠️ 6. Survival and Necrosis

ATP determines bacterial survival.

| ATP condition | Outcome |
|---|---|
| ATP ≤ 0 | Death by ATP depletion |
| 0 < ATP ≤ 1,000 | Survives |
| ATP > 1,000 | Death by ATP overload |

Death events retain their causes for subsequent analysis.

## 🤖 7. Human and Bot Players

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

## 💾 8. Save and Load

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

## 📊 9. Batch Simulation

Run multiple games automatically and collect statistics across players and games.

Currently supported measurements include:

- Survival rates.
- Initial and final ATP.
- ATP gained and consumed.
- Movement attempts and successful moves.
- Environmental transitions.
- Mutation frequency.
- Mutation categories selected.
- Actual trait changes.
- Death causes.
- Per-turn population and bacterial histories.

The framework also records individual game results and random seeds.

## 📈 10. Statistical Analysis and Visualization

Simulation results can be exported as JSON and CSV files.

The analysis pipeline generates plots including:

- Population survival curves.
- Individual ATP trajectories.
- Energy dynamics.
- Mutation activity.
- Movement and environmental exploration.
- Death-turn distributions.
- Death-cause distributions.

These visualizations help inspect how the simulated ecosystem behaves across repeated games.

## 🧠 11. Bayesian Parameter Optimization

The project also includes Bayesian optimization using Optuna's Tree-structured Parzen Estimator (TPE).

The current optimization framework explores parameters such as:

- ATP fitness multiplier.
- Energy-source fitness scaling.
- Carbon-source fitness scaling.
- Electron-donor fitness scaling.
- Respiration fitness scaling.
- Mutation lambda.

The objective is to explore parameter combinations that produce a more balanced ecosystem.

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

Run the game:

```bash
python main.py
```

Run tests:

```bash
python -m unittest discover -s tests -v
```

For simulation analysis and optimization, install the relevant optional dependencies:

```bash
pip install matplotlib optuna
```

---

# 📁 Project Structure

```text
bacterial_evolution_GAME_BNB/
│
├── config/
├── data/
├── interface/
├── mechanics/
├── organisms/
├── players/
├── saves/
├── simulation/
├── tests/
├── utils/
├── world/
│
├── main.py
├── test_simulation.py
└── README.md
```

The architecture separates world generation, bacterial biology, game mechanics, player controllers, interface rendering and automated simulations.

---

## 👥 Credits and Acknowledgements

### Original Concept - Lab Bugbears (2023–2024)

The original concept of *Bacteria: Evolution* emerged through a collaborative effort by the Lab Bugbears, who designed and developed the initial physical board game.

The original game provided the conceptual foundation for this project, introducing the idea of exploring bacterial survival and evolution through gameplay.

### Digital Development and Further Expansion

The present digital version builds upon that foundation but has since evolved considerably beyond the scope of the original board game.

What began as a digital adaptation has developed into an independent computational framework, incorporating procedural world generation, configurable bacterial traits and metabolic strategies, environmental fitness, mutation mechanics, multiple player and bot strategies, automated simulation experiments, statistical analysis and Bayesian parameter optimization.

These additions represent a substantial expansion of the original gameplay concept, with new computational and biological abstractions developed specifically for the digital implementation.

**Digital implementation, architecture and subsequent development:** Inder Raj Singh, with AI-assisted coding and development.

The project acknowledges its collaborative origins while recognizing the independent development and substantial scope of the current implementation.

*This is an ongoing personal project. Expect bugs, experiments and evolutionary chaos.*