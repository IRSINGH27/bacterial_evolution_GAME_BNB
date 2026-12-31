# Bacterial Evolution Game — Project Overview

## 1. Introduction

The Bacterial Evolution Game is a turn-based game that simulates bacterial survival, adaptation, and evolution within a changing environment.

The project digitizes and expands the original *Lab Bugbears* board-game concept into a Python-based game. Players control bacterial populations with different biological characteristics and compete to survive environmental challenges.

The game combines biological concepts with game mechanics, including:

- Nutritional strategies.
- Environmental adaptation.
- Random mutation.
- Movement and exploration.
- Cooperation between organisms.
- Survival and necrosis.
- Evolutionary lineage tracking.

The project also includes a headless simulation framework for conducting experiments, collecting biological metrics, and optimizing game parameters.

## 2. Project Objectives

The project has two main objectives.

### 2.1 Playable Game

Provide an interactive, turn-based bacterial evolution game in which players can:

- Initialize bacterial organisms with different traits.
- Explore a generated environment.
- Adapt through mutations.
- Interact with environmental conditions.
- Cooperate with other organisms.
- Survive and develop evolutionary lineages.

### 2.2 Computational Simulation

Provide a framework for running automated experiments without requiring human interaction or terminal rendering.

The simulation framework is designed to:

- Run multiple independent games.
- Evaluate different bacterial strategies.
- Measure survival and population dynamics.
- Track phenotypic changes and evolutionary transitions.
- Evaluate environmental fitness parameters.
- Optimize game parameters through repeated experiments.
- Generate statistical summaries and visualizations.

## 3. Biological Model

### 3.1 Nutritional Strategies

Each bacterium has three nutritional characteristics:

| Characteristic | Possible values |
|---|---|
| Energy source | Phototrophy, Chemotrophy |
| Carbon source | Autotrophy, Heterotrophy |
| Electron donor | Lithotrophy, Organotrophy |

These characteristics produce:

$$
2 \times 2 \times 2 = 8
$$

possible nutritional strategies.

### 3.2 Additional Phenotypic Characteristics

Bacteria also have:

| Characteristic | Possible values |
|---|---|
| Respiration strategy | Aerobic, Anaerobic |
| Movement strategy | Flagella, Non-motile, Shape advantage |

Combining all five characteristics produces:

$$
2 \times 2 \times 2 \times 2 \times 3 = 48
$$

possible complete phenotypes.

### 3.3 Environmental Adaptation

Bacteria interact with different environmental conditions. Their traits influence how well they obtain energy and survive in those environments.

Environmental fitness is evaluated across:

- Energy source.
- Carbon source.
- Electron donor.
- Respiration strategy.

Environmental fitness values can represent beneficial, neutral, or detrimental interactions.

### 3.4 Mutation and Evolution

Mutation introduces variation into bacterial populations.

Mutations can change organism characteristics, potentially producing phenotypes better or worse suited to their environments.

The simulation framework tracks these changes to evaluate phenotypic diversity, strategy transitions, and survival.

### 3.5 Survival and Necrosis

Bacteria must maintain viable ATP levels to survive.

The game includes ATP depletion and overload as possible causes of death. Environmental conditions, movement, mutation, and cooperation can influence organism survival.

## 4. Game Architecture

The project is organized into modules with distinct responsibilities.

| Module | Responsibility |
|---|---|
| `config/` | Configuration definitions and validation. |
| `data/` | JSON configuration and biological parameters. |
| `world/` | Board, tiles, environments, and map generation. |
| `organisms/` | Bacterial organisms, traits, mutation, and lineage. |
| `mechanics/` | Environmental effects, movement, cooperation, and necrosis. |
| `players/` | Human and bot-controlled players. |
| `game/` | Gameplay execution and state management. |
| `interface/` | Terminal menus and board rendering. |
| `simulation/` | Automated experiments, metrics, and optimization. |
| `utils/` | Shared utilities and persistence. |
| `tests/` | Automated tests. |

The architecture separates biological mechanics from gameplay orchestration and terminal presentation, allowing shared mechanics to be used by both the playable game and the simulation framework.

## 5. Simulation and Optimization

The simulation framework allows the game to be evaluated under different parameter configurations.

It supports:

- Batch simulation execution.
- Automated player strategies.
- Biological and population-level metric collection.
- Environmental fitness experiments.
- Parameter optimization.
- Statistical analysis and plotting.

The optimization framework evaluates seven general game parameters and twenty non-zero environmental fitness parameters, giving a total of:

$$
7 + 20 = 27
$$

optimization parameters.

The objective is to identify parameter configurations that produce balanced and biologically interesting game dynamics.

## 6. Technology

The project is primarily implemented in:

- **Python** — Game mechanics, gameplay, simulation, and analysis.
- **JSON** — Configuration and parameter storage.
- **CSV** — Simulation and optimization result exports.
- **Matplotlib** — Data visualization.
- **Optuna** — Parameter optimization.
- **Git** — Version control.

## 7. Project Structure

The repository is organized into the following major areas:

- `config/` and `data/` — Configuration.
- `world/` — Spatial environment.
- `organisms/` and `mechanics/` — Biological model.
- `players/` — Player behaviour.
- `game/` and `interface/` — Playable game.
- `simulation/` — Computational experiments and optimization.
- `utils/` — Shared utilities.
- `tests/` — Testing.
- `docs/` — Project documentation.

For detailed descriptions of individual files, see `03_MODULE_REFERENCE.md`.

## 8. Documentation Guide

| Document | Description |
|---|---|
| `01_PROJECT_OVERVIEW.md` | Project purpose, biological model, and high-level architecture. |
| `02_PROJECT_STRUCTURE.md` | Directory and file organization. |
| `03_MODULE_REFERENCE.md` | Responsibilities of individual Python modules. |
| `04_ARCHITECTURE.md` | Architectural design and separation of responsibilities. |
| `05_DEPENDENCY_FLOWCHARTS.md` | Module dependencies and execution flow using Mermaid diagrams. |
| `06_BIOLOGICAL_MECHANICS.md` | Biological traits, mutation, environmental fitness, and survival mechanics. |
| `07_SIMULATION_AND_OPTIMIZATION.md` | Simulation framework, metrics, experiments, and optimization. |
| `AI_HANDOFF.md` | Instructions and technical context for AI assistants working on the project. |

## 9. Development Philosophy

The project aims to maintain a modular architecture in which:

1. Biological mechanics remain reusable and independent of terminal presentation.
2. The playable game and headless simulations share the same underlying mechanics.
3. Configuration values remain separate from implementation wherever practical.
4. Simulation results are reproducible through controlled random seeds.
5. Biological behaviour and game balance can be evaluated quantitatively.
6. New features should preserve existing gameplay and simulation functionality.

The long-term goal is to develop the game into a flexible platform for exploring bacterial evolution through interactive gameplay and computational experiments.