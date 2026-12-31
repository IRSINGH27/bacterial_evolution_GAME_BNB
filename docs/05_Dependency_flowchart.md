# Dependency Flowcharts

## 1. Purpose

This document describes how the modules of the Bacterial Evolution Game relate to one another.

Three types of relationships are documented separately:

1. **Import dependencies:** Which modules depend on other modules.
2. **Runtime execution:** The sequence in which major components operate.
3. **Data flow:** How game state and simulation results move through the system.

These relationships should not be treated as interchangeable. A module importing another module does not necessarily mean it directly calls it during every execution.

---

## 2. High-Level Module Relationships

The following diagram illustrates the major architectural layers.

```mermaid
flowchart TD
    CONFIG["config/"]
    DATA["data/"]
    WORLD["world/"]
    ORGANISMS["organisms/"]
    MECHANICS["mechanics/"]
    PLAYERS["players/"]
    GAME["game/"]
    INTERFACE["interface/"]
    SIMULATION["simulation/"]
    UTILS["utils/"]

    CONFIG --> DATA
    GAME --> CONFIG
    GAME --> WORLD
    GAME --> ORGANISMS
    GAME --> MECHANICS
    GAME --> PLAYERS
    GAME --> INTERFACE
    GAME --> UTILS

    SIMULATION --> CONFIG
    SIMULATION --> WORLD
    SIMULATION --> ORGANISMS
    SIMULATION --> MECHANICS
    SIMULATION --> PLAYERS
    SIMULATION --> UTILS
```

*Conceptual architecture only; arrows indicate intended relationships, not verified Python imports.*

---

## 3. Playable Game Execution Flow

The playable game is initiated through `main.py`.

The following diagram describes the intended high-level execution sequence.

```mermaid
flowchart TD
    A["main.py"] --> B["Startup Menu"]
    B --> C["Game Setup"]
    C --> D["Player Factory"]
    C --> E["World / Map Generation"]
    D --> F["Game Runner"]
    E --> F

    F --> G["Turn Manager"]
    G --> H["Player Turn"]
    H --> I["Human or Bot Decision"]
    I --> J["Game Mechanics"]
    J --> K["Update Organism and World State"]
    K --> L["Game Display"]
    L --> G

    K --> M["History Recorder"]
    K --> N["Game Serialization"]
    G --> O["Game Termination"]
```

### Main components

| Component | Role |
|---|---|
| `main.py` | Starts the application. |
| `startup_menu.py` | Provides startup interaction. |
| `game_setup.py` | Initializes a game. |
| `player_factory.py` | Creates players. |
| `game_runner.py` | Coordinates gameplay. |
| `turn_manager.py` | Controls turn progression. |
| `game_turn.py` | Handles turn processing. |
| `game_display.py` | Coordinates presentation. |
| `history_recorder.py` | Records gameplay history. |
| `game_serialization.py` | Handles game-state serialization. |

---

## 4. Shared Biological Mechanics

The biological mechanics are intended to be shared between the playable game and headless simulation.

```mermaid
flowchart TD
    A["Game or Simulation"] --> B["Organism State"]
    B --> C["Environmental Effects"]
    B --> D["Movement"]
    B --> E["Cooperation"]
    B --> F["Necrosis"]

    C --> G["Updated Organism State"]
    D --> G
    E --> G
    F --> G

    G --> H["Subsequent Game or Simulation Step"]
```

### Mechanics modules

| Module | Responsibility |
|---|---|
| `mechanics/environmental_effect.py` | Environmental interactions. |
| `mechanics/movement.py` | Movement behaviour. |
| `mechanics/cooperation.py` | Cooperation rules. |
| `mechanics/necrosis.py` | Death and necrosis rules. |

The exact calling sequence depends on the game-turn and simulation implementations.

---

## 5. Headless Simulation Execution Flow

The simulation framework runs games without interactive terminal input.

```mermaid
flowchart TD
    A["Simulation Experiment"] --> B["Simulation Runner"]
    B --> C["Simulation Game"]
    C --> D["Create Organisms and World"]
    D --> E["Bot Decisions"]
    E --> F["Execute Game Mechanics"]
    F --> G["Update Organism State"]
    G --> H["Record Simulation Metrics"]
    H --> I{"Simulation Finished?"}
    I -->|No| E
    I -->|Yes| J["Aggregate Results"]
    J --> K["Export Results"]
```

### Simulation modules

| Module | Responsibility |
|---|---|
| `simulation_experiment.py` | Defines experiment configurations and evaluation. |
| `simulation_runner.py` | Executes simulation batches. |
| `simulation_game.py` | Runs an individual simulation. |
| `simulation_metrics.py` | Tracks organism and game-level metrics. |
| `simulation_analysis.py` | Analyzes simulation outcomes. |

---

## 6. Optimization Flow

The optimization framework evaluates different parameter configurations using simulation outcomes.

```mermaid
flowchart TD
    A["Optimization Algorithm"] --> B["Candidate Parameters"]
    B --> C["Simulation Experiment"]
    C --> D["Simulation Runner"]
    D --> E["Batch of Simulation Games"]
    E --> F["Metric Aggregation"]
    F --> G["Calculate Objective Score"]
    G --> H["Record Trial Results"]
    H --> I{"More Trials?"}
    I -->|Yes| A
    I -->|No| J["Best Parameter Configuration"]
    H --> K["CSV / JSON Exports"]
```

### Optimization modules

| Module | Responsibility |
|---|---|
| `simulation_optimizer.py` | Manages parameter optimization. |
| `simulation_experiment.py` | Evaluates candidate configurations. |
| `simulation_runner.py` | Runs games and aggregates outcomes. |
| `simulation_metrics.py` | Collects individual organism metrics. |

---

## 7. Simulation Analysis Flow

Simulation and optimization outputs can be analyzed independently of game execution.

```mermaid
flowchart TD
    A["Simulation Results"] --> B["Simulation Analysis"]
    C["Optimization Results"] --> D["Statistical Analysis"]

    B --> E["Summary Statistics"]
    B --> F["Population and Organism Metrics"]

    D --> G["Parameter Correlations"]
    D --> H["Optimization Performance"]

    E --> I["Plots and Reports"]
    F --> I
    G --> I
    H --> I
```

### Analysis modules

| Module | Responsibility |
|---|---|
| `simulation_analysis.py` | Simulation-result analysis. |
| `analysis/statistical_analysis.py` | Statistical analysis. |
| `analysis/plot_generator.py` | Visualization generation. |

---

## 8. Data Flow

The project handles two major categories of data.

### 8.1 Gameplay Data

```mermaid
flowchart LR
    A["Configuration"] --> B["Game Initialization"]
    C["Map Generation"] --> B
    D["Player Initialization"] --> B

    B --> E["Game State"]
    E --> F["Turn Processing"]
    F --> G["Organism and World Updates"]
    G --> E

    E --> H["Game History"]
    E --> I["Save Data"]
```

### 8.2 Simulation Data

```mermaid
flowchart LR
    A["Parameter Configuration"] --> B["Simulation Execution"]
    B --> C["Organism Observations"]
    C --> D["Individual Metrics"]
    D --> E["Batch Aggregation"]
    E --> F["Simulation Results"]
    F --> G["Statistical Analysis"]
    G --> H["Visualizations"]
```

---

## 9. Dependency Verification Status

The diagrams in this document represent the intended architectural relationships, not a verified import graph.

Before treating them as exact technical documentation, inspect the source code to establish:

- Actual imports between Python modules.
- Which modules instantiate or call other modules.
- Which components own organism state changes.
- The exact order of turn processing.
- The exact simulation metric collection sequence.
- The data structures passed between modules.

Once verified, replace conceptual relationships with actual dependencies and runtime calls.

## 10. Maintenance Rule

Whenever a new module or major feature is introduced:

1. Identify its direct dependencies.
2. Identify which execution modes use it.
3. Update the relevant dependency diagram.
4. Document important data passed between modules.
5. Update `03_MODULE_REFERENCE.md` and `AI_HANDOFF.md` when necessary.