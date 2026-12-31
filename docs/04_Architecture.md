# Architecture

## 1. Overview

The Bacterial Evolution Game is organized as a modular Python application.

Its architecture separates the biological model, world representation, game mechanics, player behaviour, gameplay orchestration, terminal interface, and computational simulation.

The central design principle is to keep the underlying game mechanics reusable across two execution modes:

1. **Playable mode** — Human interaction through the terminal interface.
2. **Simulation mode** — Automated, headless execution for experiments and optimization.

Both modes represent the same bacterial evolution system but have different execution and presentation requirements.

## 2. Architectural Layers

### 2.1 Configuration Layer

**Directories:** `config/`, `data/`

Responsible for defining game parameters and providing configuration data.

Includes:
- Game settings.
- Environmental parameters.
- Mutation parameters.
- Cooperation parameters.
- Map-generation parameters.
- Trait definitions.

Configuration should remain separate from biological and gameplay implementation wherever practical.

### 2.2 World Layer

**Directory:** `world/`

Represents the spatial environment.

Responsibilities include:
- Board representation.
- Individual tile representation.
- Environmental definitions.
- Map generation.

The world layer provides the spatial context in which organisms move and interact.

### 2.3 Organism Layer

**Directory:** `organisms/`

Defines the bacterial model.

Responsibilities include:
- Bacterial state.
- Biological traits.
- Trait initialization.
- Environmental fitness.
- Mutation.
- Lineage information.

This layer represents the organisms independently of how a game is presented to a human player.

### 2.4 Mechanics Layer

**Directory:** `mechanics/`

Implements the rules governing organism behaviour and interactions.

Responsibilities include:
- Environmental effects.
- Movement.
- Cooperation.
- Necrosis.

These mechanics form the biological and behavioural foundation shared by gameplay and simulation.

### 2.5 Player Layer

**Directory:** `players/`

Defines how decisions are made by different player types.

Includes:
- Human-controlled players.
- Bot-controlled players.
- Automated bot strategies.

Player decision-making should remain conceptually separate from the biological mechanics applied after a decision.

### 2.6 Gameplay Layer

**Directory:** `game/`

Coordinates the playable game.

Responsibilities include:
- Game initialization.
- Player creation and restoration.
- Turn progression.
- Cooperation coordination.
- Game-state serialization.
- History recording.
- Gameplay display coordination.

This layer connects the world, organisms, players, and mechanics into a playable experience.

### 2.7 Interface Layer

**Directory:** `interface/`

Handles terminal-facing presentation.

Responsibilities include:
- Startup menus.
- In-game menus.
- Board rendering.

The interface should present game state and collect human input without becoming the owner of biological rules.

### 2.8 Simulation Layer

**Directory:** `simulation/`

Provides automated execution and experimental analysis.

Responsibilities include:
- Running individual simulation games.
- Executing batches of games.
- Collecting biological and population metrics.
- Aggregating results.
- Evaluating parameter configurations.
- Optimizing parameters.
- Statistical analysis and visualization.

The simulation layer should not depend on interactive terminal input or rendering.

## 3. Two Execution Modes

The application has two distinct execution paths.

### 3.1 Playable Game

The playable game begins at the application entry point and uses the gameplay and interface layers.

Conceptually:

```mermaid
flowchart TD
    A["main.py"] --> B["Startup Interface"]
    B --> C["Game Setup"]
    C --> D["Game Runner"]
    D --> E["Turn Management"]
    E --> F["Player Decisions"]
    F --> G["Game Mechanics"]
    G --> H["Update Game State"]
    H --> I["Render Board"]
    I --> E
    H --> J["Save / Record History"]
```

This is a conceptual execution path. Exact call relationships should be verified against the source code.

### 3.2 Headless Simulation

The simulation framework executes games without requiring a human player or terminal interface.

Conceptually:

```mermaid
flowchart TD
    A["Simulation Experiment"] --> B["Simulation Runner"]
    B --> C["Simulation Game"]
    C --> D["Bot Decisions"]
    D --> E["Shared Game Mechanics"]
    E --> F["Update Organism State"]
    F --> G["Collect Metrics"]
    G --> H["Aggregate Results"]
    H --> I["Export Results"]
    I --> J["Statistical Analysis"]
```

The simulation path supports repeated experiments and systematic parameter evaluation.

## 4. Shared Mechanics

The playable game and simulation should use the same underlying biological rules.

The intended relationship is:

```mermaid
flowchart TD
    A["Playable Game"] --> C["Shared Mechanics"]
    B["Headless Simulation"] --> C

    C --> D["Environmental Effects"]
    C --> E["Movement"]
    C --> F["Cooperation"]
    C --> G["Necrosis"]

    D --> H["Organism State"]
    E --> H
    F --> H
    G --> H
```

This separation is important because maintaining separate implementations of the same biological rules could produce inconsistent gameplay and simulation results.

## 5. State Management

The game revolves around changing organism and world state.

Important state categories include:

- Organism traits.
- ATP and survival state.
- Position on the board.
- Environmental conditions.
- Player state.
- Lineage information.
- Turn and game progression.
- Simulation metrics.

The gameplay layer coordinates state changes, while the biological and mechanics layers define how individual state transitions occur.

Serialization and save management provide persistence for playable games.

Simulation metrics provide a separate record of organism behaviour and experimental outcomes.

## 6. Simulation and Optimization Architecture

The simulation framework provides a progression from individual game execution to parameter optimization.

Conceptually:

```mermaid
flowchart TD
    A["Parameter Configuration"] --> B["Simulation Experiment"]
    B --> C["Simulation Runner"]
    C --> D["Multiple Simulation Games"]
    D --> E["Metrics Collection"]
    E --> F["Metric Aggregation"]
    F --> G["Experiment Evaluation"]
    G --> H["Optimization Algorithm"]
    H --> A
    F --> I["Result Export"]
    I --> J["Statistical Analysis"]
    J --> K["Plots and Reports"]
```

The optimization process repeatedly evaluates parameter configurations using simulation outcomes.

This allows game balance to be investigated quantitatively rather than relying exclusively on individual gameplay sessions.

## 7. Architectural Design Principles

The project should follow these principles as it develops:

1. **Separation of concerns:** Biological rules, player decisions, presentation, and experiment management should have distinct responsibilities.
2. **Mechanics reuse:** Playable games and simulations should share the same underlying biological mechanics.
3. **Headless execution:** Simulation execution should not require terminal rendering or human input.
4. **Configuration-driven behaviour:** Adjustable parameters should be defined outside implementation code where practical.
5. **Reproducibility:** Simulation experiments should support controlled random seeds.
6. **Traceability:** Organism state changes and simulation outcomes should be measurable.
7. **Modularity:** New mechanics should be integrated without unnecessarily coupling unrelated modules.

## 8. Implementation Verification

This document describes the intended high-level architecture based on the repository structure and established project design.

The following details require source-level verification before being treated as exact implementation contracts:

- Exact import dependencies.
- Actual function-call relationships.
- Ownership of organism and game-state updates.
- Shared mechanics used by each execution mode.
- Serialization and restoration pathways.
- Exact simulation metric collection sequence.

These details will be documented in `03_MODULE_REFERENCE.md` and `05_DEPENDENCY_FLOWCHARTS.md` after source inspection.