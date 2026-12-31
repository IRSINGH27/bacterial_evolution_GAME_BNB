# AI Handoff — Bacterial Evolution Game

## 1. Purpose

This document provides technical context and development guidelines for AI assistants working on the Bacterial Evolution Game repository.

An AI assistant should read this document before modifying code, introducing features, debugging issues, or restructuring modules.

The objective is to preserve architectural consistency, biological behaviour, and compatibility between the playable game and headless simulation framework.

Do not assume that filenames or previous documentation fully describe implementation details. Inspect the actual source code before making changes.

---

## 2. Project Overview

The Bacterial Evolution Game is a Python-based, turn-based bacterial evolution game.

The project has two primary execution modes:

1. **Playable game:** Interactive terminal-based gameplay.
2. **Headless simulation:** Automated game execution for experiments, biological analysis, and parameter optimization.

Both modes should use the same underlying biological rules and mechanics.

The project models:

- Bacterial nutritional strategies.
- Environmental fitness.
- ATP balance and survival.
- Mutation and phenotypic changes.
- Movement.
- Cooperation.
- Necrosis.
- Evolutionary lineages.

The simulation framework additionally supports:

- Batch experiments.
- Biological metric collection.
- Statistical analysis.
- Parameter optimization.

---

## 3. Before Making Changes

An AI assistant should follow this sequence:

1. Read `README.md`.
2. Read this `AI_HANDOFF.md`.
3. Read the relevant architecture documentation.
4. Inspect the actual source files involved.
5. Identify direct dependencies and callers.
6. Understand the existing data structures.
7. Make the smallest coherent change.
8. Check whether the change affects both playable and simulation execution.
9. Review related tests.
10. Explain which files changed and what was modified.

Never modify a file based only on its filename or an assumed implementation.

If a required source file has not been provided or cannot be inspected, request it instead of inventing its contents.

---

## 4. Repository Organization

| Directory | Responsibility |
|---|---|
| `config/` | Configuration definitions and validation. |
| `data/` | JSON configuration files. |
| `world/` | Board, tiles, environments, and map generation. |
| `organisms/` | Bacteria, traits, mutation, fitness, and lineage. |
| `mechanics/` | Environmental effects, movement, cooperation, and necrosis. |
| `players/` | Human and bot-controlled players. |
| `game/` | Gameplay orchestration and state management. |
| `interface/` | Terminal menus and board rendering. |
| `simulation/` | Headless execution, metrics, experiments, and optimization. |
| `utils/` | Shared utilities and persistence. |
| `tests/` | Automated tests. |
| `docs/` | Project documentation. |

For individual file descriptions, consult `02_PROJECT_STRUCTURE.md` and, once completed, `03_MODULE_REFERENCE.md`.

---

## 5. Architectural Rules

### 5.1 Separate Mechanics from Presentation

Biological mechanics should not depend on terminal rendering or user interaction.

Avoid placing biological calculations inside:

- Menu modules.
- Board-rendering modules.
- Input-handling code.
- Display-only functions.

### 5.2 Reuse Mechanics

The playable game and headless simulation should share the same underlying mechanics.

Do not implement a second version of a biological rule just to make it easier to use in simulations.

If a mechanic is currently coupled to presentation or history recording, identify the coupling before modifying it.

### 5.3 Keep Responsibilities Separate

Prefer clear module responsibilities.

For example:

- Organism modules define bacterial state and traits.
- Mechanics modules implement biological rules.
- Player modules make decisions.
- Gameplay modules coordinate turns.
- Interface modules display information.
- Simulation modules execute experiments and collect measurements.

### 5.4 Preserve Existing Interfaces

Before changing a function, inspect:

- Its arguments.
- Its return value.
- Its callers.
- Its side effects.
- Its use in both execution modes.

Avoid changing public interfaces unnecessarily.

If an interface must change, update all affected callers and tests.

---

## 6. Biological Model

### 6.1 Nutritional Characteristics

Each bacterium has three nutritional characteristics:

| Characteristic | Values |
|---|---|
| Energy source | Phototrophy, Chemotrophy |
| Carbon source | Autotrophy, Heterotrophy |
| Electron donor | Lithotrophy, Organotrophy |

There are eight possible nutritional strategies:

\[
2 \times 2 \times 2 = 8
\]

### 6.2 Additional Characteristics

| Characteristic | Values |
|---|---|
| Respiration | Aerobic, Anaerobic |
| Movement | Flagella, Non-motile, Shape advantage |

There are 48 possible complete phenotypes:

\[
2 \times 2 \times 2 \times 2 \times 3 = 48
\]

Do not confuse nutritional strategy with complete phenotype.

### 6.3 Environmental Fitness

Environmental fitness is evaluated across:

- Energy source.
- Carbon source.
- Electron donor.
- Respiration.

Fitness signs:

- Positive: beneficial.
- Zero: neutral.
- Negative: detrimental.

Environmental fitness parameters should preserve their intended signs and zero-valued combinations.

### 6.4 Mutation

The mutation model uses a Poisson-distributed number of mutation events.

\[
P(K=k)=\frac{e^{-\lambda}\lambda^k}{k!}
\]

The documented mutable categories are:

- Energy source.
- Carbon source.
- Electron donor.
- Movement strategy.

Respiration is not currently documented as a mutable category. Verify the implementation before changing this behaviour.

### 6.5 Survival

The documented ATP thresholds are:

| ATP | Outcome |
|---|---|
| ATP ≤ 0 | Death by depletion. |
| 0 < ATP ≤ 1000 | Survival. |
| ATP > 1000 | Death by overload. |

Check the actual implementation and configuration before changing these thresholds.

---

## 7. Playable Game vs Simulation

These are separate execution modes.

### Playable Game

The playable game involves:

- Human input.
- Bot decisions.
- Terminal rendering.
- Game history.
- Saving and restoration.
- Turn coordination.

### Headless Simulation

The simulation involves:

- Automated player decisions.
- Shared biological mechanics.
- Repeated game execution.
- Metric collection.
- Result aggregation.
- Experiment evaluation.

A simulation should not require:

- Terminal input.
- Interactive menus.
- Board rendering.
- Manual player decisions.

When modifying shared mechanics, test both execution modes where practical.

---

## 8. Simulation and Optimization

The simulation framework contains:

| Module | Responsibility |
|---|---|
| `simulation_game.py` | Executes one simulation game. |
| `simulation_runner.py` | Executes batches and aggregates results. |
| `simulation_metrics.py` | Records organism-level metrics. |
| `simulation_experiment.py` | Evaluates parameter configurations. |
| `simulation_optimizer.py` | Runs parameter optimization. |

The documented optimizer uses 27 parameters:

- Seven general game parameters.
- Twenty non-zero environmental fitness parameters.

The objective function is:

\[
Score=0.35S+0.25A+0.20E+0.20M
\]

Where:

- \(S\): Survival.
- \(A\): ATP performance.
- \(E\): Environmental transitions.
- \(M\): Mutation and trait-change activity.

Inspect `simulation_experiment.py` before changing the objective function or its component calculations.

### Metric Preservation

When introducing new biological metrics, verify the entire data path:

1. Individual organism observations.
2. Individual metric serialization.
3. Simulation game results.
4. Batch aggregation.
5. Experiment evaluation.
6. Optimizer trial records.
7. CSV and JSON exports.
8. Statistical analysis and plotting.

A metric existing in `simulation_metrics.py` does not guarantee that it is available in optimization results.

---

## 9. Coding Guidelines

### General

- Follow the existing project coding style.
- Use descriptive names.
- Keep functions focused.
- Avoid unnecessary abstractions.
- Avoid duplicated biological logic.
- Preserve type and data consistency.
- Prefer configuration-driven parameters where appropriate.

### Imports

- Use explicit imports.
- Avoid circular dependencies.
- Do not introduce imports from presentation modules into biological mechanics.
- Check existing import relationships before moving classes or functions.

### State Management

- Understand which module owns each state variable.
- Avoid modifying shared state unexpectedly.
- Preserve consistency between organism state and recorded metrics.
- Distinguish between current state and historical observations.

### Randomness

- Preserve random-seed behaviour.
- Avoid introducing uncontrolled random-number generators into reproducible simulations.
- Check how randomness is initialized and passed between components.

### Configuration

- Do not hardcode values that are already configurable.
- Preserve existing JSON configuration schemas.
- Update validation when introducing new configuration parameters.
- Check both default and user-supplied configurations.

---

## 10. Testing Requirements

After making changes, consider the relevant test categories:

| Change | Recommended checks |
|---|---|
| Organism or trait changes | `tests/test_organisms.py` |
| World changes | Board and map-generation behaviour. |
| Movement changes | Movement and ATP behaviour. |
| Mutation changes | Mutation distributions and phenotype transitions. |
| Cooperation changes | Resource transfers and cooperation outcomes. |
| Gameplay changes | Complete playable turn execution. |
| Simulation changes | Headless game and batch execution. |
| Metrics changes | Metric recording, aggregation, and export. |
| Optimization changes | Trial execution and result serialization. |

Do not claim tests passed unless they were actually executed.

If tests cannot be run, state which checks remain outstanding.

---

## 11. Documentation Maintenance

When changing project architecture or functionality, update the relevant documentation.

| Change | Documentation |
|---|---|
| New module or directory | `02_PROJECT_STRUCTURE.md` |
| New module functionality | `03_MODULE_REFERENCE.md` |
| Architectural changes | `04_ARCHITECTURE.md` |
| New dependencies or execution paths | `05_DEPENDENCY_FLOWCHARTS.md` |
| Biological rule changes | `06_BIOLOGICAL_MECHANICS.md` |
| Simulation or optimization changes | `07_SIMULATION_AND_OPTIMIZATION.md` |
| General development rules | `AI_HANDOFF.md` |

Do not leave documentation describing behaviour that no longer exists in the code.

---

## 12. Important Development Constraints

An AI assistant must not:

1. Assume a function exists without inspecting its module.
2. Invent imports, classes, attributes, or configuration keys.
3. Replace existing mechanics with simplified approximations.
4. Introduce terminal dependencies into headless simulation.
5. Duplicate biological calculations.
6. Remove metrics or result fields without checking downstream consumers.
7. Change configuration schemas without updating validation and callers.
8. Claim successful execution without running the relevant code.
9. Rewrite unrelated modules during a focused change.
10. Treat conceptual documentation diagrams as verified import graphs.

When uncertain, ask for the relevant source file.

---

## 13. Recommended Workflow for AI-Assisted Development

For every requested feature or bug fix:

### Step 1 — Understand

Identify the feature, expected behaviour, and affected execution modes.

### Step 2 — Inspect

Read the relevant source files and trace dependencies.

### Step 3 — Plan

Identify the smallest set of modules that need modification.

### Step 4 — Implement

Make changes while preserving existing interfaces and architecture.

### Step 5 — Validate

Run relevant tests or provide precise manual verification steps.

### Step 6 — Document

Update the documentation if behaviour or architecture changed.

### Step 7 — Report

Summarize:

- Files modified.
- Behaviour changed.
- Tests performed.
- Remaining limitations.

---

## 14. Final Instruction

The Bacterial Evolution Game is both a playable game and a computational model.

Code changes must preserve the consistency between these two purposes.

The most important development principle is:

**Understand the existing implementation before changing it. Preserve shared biological mechanics, keep execution modes appropriately separated, and maintain traceability from organism behaviour to simulation results.**