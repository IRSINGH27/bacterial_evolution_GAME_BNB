# Project Structure

## 1. Repository Layout

```text
bacterial_evolution/
│
├── config/
│   ├── __init__.py
│   ├── game_config.py
│   └── settings.py
│
├── data/
│   ├── cooperation.json
│   ├── enviroments.json
│   ├── map_generation.json
│   ├── mutation.json
│   ├── settings.json
│   └── traits.json
│
├── docs/
│
├── game/
│   ├── cooperation_handler.py
│   ├── game_display.py
│   ├── game_runner.py
│   ├── game_serialization.py
│   ├── game_setup.py
│   ├── game_turn.py
│   ├── history_recorder.py
│   ├── player_factory.py
│   ├── player_restoration.py
│   └── turn_manager.py
│
├── interface/
│   ├── __init__.py
│   ├── board_renderer.py
│   ├── game_menu.py
│   └── startup_menu.py
│
├── mechanics/
│   ├── cooperation.py
│   ├── environmental_effect.py
│   ├── movement.py
│   └── necrosis.py
│
├── organisms/
│   ├── __init__.py
│   ├── bacterium.py
│   ├── environmental_fitness.py
│   ├── lineage.py
│   ├── mutation.py
│   ├── trait_factory.py
│   └── traits.py
│
├── players/
│   ├── bot_strategies.py
│   ├── bot.py
│   └── human.py
│
├── simulation/
│   ├── analysis/
│   │   ├── plot_generator.py
│   │   └── statistical_analysis.py
│   ├── __init__.py
│   ├── check_mutation_decks.py
│   ├── simulation_analysis.py
│   ├── simulation_experiment.py
│   ├── simulation_game.py
│   ├── simulation_metrics.py
│   ├── simulation_optimizer.py
│   └── simulation_runner.py
│
├── tests/
│   ├── __init__.py
│   └── test_organisms.py
│
├── utils/
│   ├── dice.py
│   ├── game_history.py
│   └── save_manager.py
│
├── world/
│   ├── __init__.py
│   ├── board.py
│   ├── environment.py
│   ├── map_generator.py
│   └── tile.py
│
├── game_replay_map.py
├── game_replay.py
├── inspect_saves.py
├── LICENSE.md
├── lineage_visulizer.py
├── main.py
└── README.md
```

## 2. Directory Responsibilities

### `config/` — Configuration Management

Python modules responsible for loading, validating, and exposing game configuration.

| File | Responsibility |
|---|---|
| `__init__.py` | Package initialization. |
| `game_config.py` | Game configuration definitions and validation. |
| `settings.py` | General settings management. |

### `data/` — Configuration Data

JSON files containing configurable game parameters.

| File | Responsibility |
|---|---|
| `cooperation.json` | Cooperation parameters. |
| `enviroments.json` | Environmental definitions and fitness data. |
| `map_generation.json` | Map-generation parameters. |
| `mutation.json` | Mutation parameters. |
| `settings.json` | General game settings. |
| `traits.json` | Trait definitions and configuration. |

### `game/` — Gameplay Orchestration

Coordinates the playable game, including setup, turns, players, cooperation, history, and serialization.

| File | Responsibility |
|---|---|
| `cooperation_handler.py` | Gameplay-level cooperation coordination. |
| `game_display.py` | Coordinates game display operations. |
| `game_runner.py` | Main gameplay execution controller. |
| `game_serialization.py` | Game-state serialization. |
| `game_setup.py` | Game initialization. |
| `game_turn.py` | Individual turn processing. |
| `history_recorder.py` | Records game history. |
| `player_factory.py` | Creates player instances. |
| `player_restoration.py` | Restores players from saved state. |
| `turn_manager.py` | Manages turn progression. |

### `interface/` — Terminal Interface

Contains user-facing menus and board rendering.

| File | Responsibility |
|---|---|
| `__init__.py` | Package initialization. |
| `board_renderer.py` | Renders the game board. |
| `game_menu.py` | In-game menu. |
| `startup_menu.py` | Startup menu. |

### `mechanics/` — Shared Game Mechanics

Contains reusable mechanics that govern bacterial interactions and survival.

| File | Responsibility |
|---|---|
| `cooperation.py` | Cooperation mechanics. |
| `environmental_effect.py` | Environmental effects on organisms. |
| `movement.py` | Movement mechanics. |
| `necrosis.py` | Death and necrosis mechanics. |

### `organisms/` — Biological Model

Defines bacterial organisms and their biological characteristics.

| File | Responsibility |
|---|---|
| `__init__.py` | Package initialization. |
| `bacterium.py` | Bacterial organism representation. |
| `environmental_fitness.py` | Environmental fitness definitions and calculations. |
| `lineage.py` | Evolutionary lineage tracking. |
| `mutation.py` | Mutation functionality. |
| `trait_factory.py` | Trait initialization and construction. |
| `traits.py` | Trait definitions and structures. |

### `players/` — Player Implementations

Contains human and automated player implementations.

| File | Responsibility |
|---|---|
| `bot_strategies.py` | Automated decision-making strategies. |
| `bot.py` | Bot-controlled player. |
| `human.py` | Human-controlled player. |

### `simulation/` — Simulation and Optimization

Contains the headless simulation framework, experiment execution, metrics, and parameter optimization.

| File | Responsibility |
|---|---|
| `__init__.py` | Package initialization. |
| `check_mutation_decks.py` | Mutation deck inspection utility. |
| `simulation_analysis.py` | Simulation result analysis. |
| `simulation_experiment.py` | Defines and evaluates parameterized experiments. |
| `simulation_game.py` | Executes an individual simulation game. |
| `simulation_metrics.py` | Collects organism and game metrics. |
| `simulation_optimizer.py` | Optimizes simulation parameters. |
| `simulation_runner.py` | Executes simulation batches and aggregates results. |

#### `simulation/analysis/` — Statistical Analysis

| File | Responsibility |
|---|---|
| `plot_generator.py` | Generates simulation visualizations. |
| `statistical_analysis.py` | Performs statistical analysis. |

### `tests/` — Automated Testing

| File | Responsibility |
|---|---|
| `__init__.py` | Package initialization. |
| `test_organisms.py` | Organism-related tests. |

### `utils/` — Shared Utilities

| File | Responsibility |
|---|---|
| `dice.py` | Random dice functionality. |
| `game_history.py` | Game-history data structures and utilities. |
| `save_manager.py` | Save-file management. |

### `world/` — World Representation

Defines the spatial environment in which bacteria interact.

| File | Responsibility |
|---|---|
| `__init__.py` | Package initialization. |
| `board.py` | Board representation. |
| `environment.py` | Environmental definitions. |
| `map_generator.py` | Generates the game map. |
| `tile.py` | Individual tile representation. |

## 3. Root-Level Files

| File | Responsibility |
|---|---|
| `main.py` | Main application entry point. |
| `game_replay.py` | Replays saved games. |
| `game_replay_map.py` | Map-oriented game replay. |
| `inspect_saves.py` | Inspects saved game files. |
| `lineage_visulizer.py` | Lineage visualization utility. |
| `README.md` | Project introduction, instructions, and overview. |
| `LICENSE.md` | Project license. |

## 4. Architectural Grouping

The project can be understood as six broad functional layers:

| Layer | Directories | Purpose |
|---|---|---|
| Configuration | `config/`, `data/` | Defines game parameters. |
| Biological and environmental model | `organisms/`, `world/` | Defines bacteria and their environment. |
| Mechanics | `mechanics/` | Implements biological interactions and survival. |
| Player and gameplay | `players/`, `game/` | Implements decisions and game execution. |
| Presentation | `interface/` | Handles terminal interaction and rendering. |
| Experimentation | `simulation/` | Runs automated experiments and analyzes results. |

`utils/` provides shared functionality across these layers.

## 5. Documentation Scope

This document describes the repository layout and the intended responsibilities indicated by the module organization and filenames.

Exact function-level responsibilities, import dependencies, execution order, and data flow are documented separately in:

- `03_MODULE_REFERENCE.md`
- `04_ARCHITECTURE.md`
- `05_DEPENDENCY_FLOWCHARTS.md`

Those documents should be based on the actual source code rather than inferred solely from filenames.