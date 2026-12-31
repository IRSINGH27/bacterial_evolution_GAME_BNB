# Simulation and Optimization

## 1. Overview

The simulation framework provides a headless execution environment for running automated bacterial evolution games.

Unlike the playable game, simulations do not require human input or terminal rendering. They execute games using automated players and collect quantitative measurements of organism behaviour and population dynamics.

The framework supports:

- Individual simulation execution.
- Batch simulation experiments.
- Automated bot strategies.
- Biological metric collection.
- Population-level analysis.
- Environmental fitness experiments.
- Parameter optimization.
- Statistical analysis and visualization.

The simulation framework is primarily implemented in the `simulation/` directory.

## 2. Simulation Architecture

The simulation system is divided into five main components:

| Component | Module | Responsibility |
|---|---|---|
| Simulation execution | `simulation_game.py` | Runs an individual game. |
| Batch execution | `simulation_runner.py` | Executes multiple games and aggregates results. |
| Metric collection | `simulation_metrics.py` | Records organism-level observations. |
| Experiment evaluation | `simulation_experiment.py` | Evaluates parameter configurations. |
| Optimization | `simulation_optimizer.py` | Searches for effective parameter configurations. |

The general execution flow is:

```mermaid
flowchart TD
    A["Experiment Configuration"] --> B["Simulation Runner"]
    B --> C["Simulation Game"]
    C --> D["Initialize World and Organisms"]
    D --> E["Execute Simulation Turns"]
    E --> F["Collect Organism Metrics"]
    F --> G{"Game Finished?"}
    G -->|No| E
    G -->|Yes| H["Aggregate Results"]
    H --> I["Export Simulation Results"]
```

## 3. Individual Simulation

`simulation_game.py` implements an individual headless game.

An individual simulation is responsible for:

- Initializing the game world.
- Creating automated players.
- Initializing bacterial organisms.
- Executing player turns.
- Applying biological mechanics.
- Processing cooperation.
- Tracking population changes.
- Recording organism-level metrics.
- Determining game termination.

The simulation uses the shared biological mechanics rather than requiring the interactive terminal interface.

## 4. Batch Simulation

`simulation_runner.py` manages repeated simulation execution.

A batch contains multiple independent games evaluated under a specified configuration.

The runner collects results from individual games and aggregates them into batch-level statistics.

Typical outputs include:

- Game-level results.
- Player-level metrics.
- Population statistics.
- Strategy frequencies.
- Survival statistics.
- Phenotypic diversity.
- Cooperation statistics.

Random seeds can be controlled to support reproducibility.

## 5. Simulation Metrics

`simulation_metrics.py` records observations about individual bacteria.

The metrics distinguish between initial, intermediate, and final organism states.

### 5.1 Phenotype Measurements

The simulation records:

- Initial phenotype.
- Final phenotype.
- Nutritional strategy.
- Complete phenotype.
- Individual trait categories.

The nutritional strategy consists of:

\[
\text{Energy} + \text{Carbon} + \text{Electron Donor}
\]

The complete phenotype additionally includes respiration and movement.

### 5.2 Mutation Measurements

Mutation-related measurements include:

- Number of mutation events.
- Selected mutation categories.
- Actual trait changes.
- Nutritional strategy changes.
- Complete phenotype changes.

Mutation events and actual phenotype changes are recorded separately because a mutation event does not necessarily result in a different phenotype.

### 5.3 Survival Measurements

The simulation records organism survival and death information.

This allows comparisons between:

- Initial and final populations.
- Survivors and dead organisms.
- Survival rates across initial nutritional strategies.
- Different complete phenotypes.

### 5.4 Diversity Measurements

Phenotypic diversity is evaluated using richness and Shannon entropy.

Richness:

\[
S = \text{Number of distinct observed categories}
\]

Shannon entropy:

\[
H = -\sum_{i=1}^{S}p_i\ln(p_i)
\]

Normalized Shannon entropy:

\[
H_{\text{norm}} = \frac{H}{\ln(S)}
\]

These measurements can be calculated for nutritional strategies and complete phenotypes.

## 6. Experiment Framework

`simulation_experiment.py` defines how candidate parameter configurations are evaluated.

An experiment:

1. Receives a candidate parameter configuration.
2. Constructs the corresponding game configuration.
3. Builds the environmental fitness table.
4. Executes simulation batches.
5. Collects aggregated results.
6. Calculates an objective score.
7. Returns the evaluation results.

The experiment framework separates parameter evaluation from the optimization algorithm.

This allows the same experiment evaluation logic to be used independently of the optimizer.

## 7. Optimization Framework

`simulation_optimizer.py` manages automated parameter optimization.

The optimizer searches for parameter configurations that produce desirable simulation outcomes.

### 7.1 Optimization Parameters

The documented optimization configuration contains 27 parameters.

| Parameter category | Number |
|---|---:|
| General game parameters | 7 |
| Environmental fitness parameters | 20 |
| **Total** | **27** |

The seven general parameters include:

1. ATP multiplier.
2. Mutation lambda.
3. Interaction probability.
4. Cooperation probability.
5. Maximum contribution fraction.
6. Benefit-cost ratio.
7. Maximum interactions per bacterium per round.

The remaining twenty parameters represent non-zero environmental fitness magnitudes across four biological trait categories.

### 7.2 Optimization Algorithm

The optimizer uses Optuna with the Tree-structured Parzen Estimator (TPE) sampler.

Each trial evaluates one candidate parameter configuration through the experiment framework.

Conceptually:

```mermaid
flowchart TD
    A["Optuna TPE Sampler"] --> B["Generate Candidate Parameters"]
    B --> C["Evaluate Experiment"]
    C --> D["Run Simulation Batch"]
    D --> E["Aggregate Biological Metrics"]
    E --> F["Calculate Objective Score"]
    F --> G["Record Trial"]
    G --> H{"More Trials?"}
    H -->|Yes| A
    H -->|No| I["Best Trial"]
    G --> J["Save Trial Results"]
```

## 8. Objective Function

The documented objective function combines four components:

\[
Score =
0.35S +
0.25A +
0.20E +
0.20M
\]

Where:

| Symbol | Component | Weight |
|---|---|---:|
| \(S\) | Survival | 0.35 |
| \(A\) | ATP performance | 0.25 |
| \(E\) | Environmental transitions | 0.20 |
| \(M\) | Mutation and trait-change activity | 0.20 |

The objective function is designed to balance survival, energy availability, environmental adaptation, and evolutionary activity.

The individual component calculations and target values are defined in `simulation_experiment.py`.

## 9. Result Storage

The simulation and optimization frameworks export results for subsequent analysis.

### 9.1 Simulation Results

Simulation outputs include:

- Batch summaries.
- Individual game results.
- Player-level metrics.

### 9.2 Optimization Results

Optimization outputs include:

- `best_result.json` — Best result from an optimization run.
- `trials.csv` — Tabular trial records.
- `trials.json` — Detailed trial records.

Aggregated analysis outputs may include:

- `best_trial_per_run.csv`
- `descriptive_statistics.csv`
- `parameter_correlations.csv`
- `run_statistics.csv`

Generated result directories are runtime outputs and should not be treated as source-code modules.

## 10. Statistical Analysis

The analysis modules are located in `simulation/analysis/`.

### `statistical_analysis.py`

Provides statistical analysis of simulation and optimization results.

### `plot_generator.py`

Generates visualizations from simulation data.

The analysis framework can be used to investigate:

- Optimization convergence.
- Parameter distributions.
- Parameter-performance relationships.
- Survival patterns.
- Nutritional strategy frequencies.
- Phenotypic diversity.
- Relationships between environmental fitness and biological outcomes.

## 11. Experimental Interpretation

Simulation outcomes should be interpreted across multiple biological dimensions.

A high survival rate alone does not necessarily indicate a desirable evolutionary system.

Other important considerations include:

- Whether multiple nutritional strategies persist.
- Whether environmental fitness influences strategy distributions.
- Whether mutation produces meaningful phenotypic variation.
- Whether cooperation contributes to survival.
- Whether phenotypic diversity is maintained.
- Whether different initial strategies have different survival outcomes.

Parameter optimization should therefore be evaluated using both the objective score and the underlying biological metrics.

## 12. Development Considerations

When modifying the simulation framework:

1. Preserve consistency between playable and headless game mechanics.
2. Keep simulation execution independent of terminal input and rendering.
3. Distinguish mutation events from actual trait changes.
4. Preserve initial, intermediate, and final phenotype information.
5. Maintain reproducible experiment configurations and random seeds.
6. Ensure newly introduced metrics are propagated through aggregation and result export.
7. Validate optimization results before interpreting biological relationships.

## 13. Related Documentation

- `03_MODULE_REFERENCE.md` — Individual module responsibilities.
- `04_ARCHITECTURE.md` — Overall system architecture.
- `05_DEPENDENCY_FLOWCHARTS.md` — Module and execution relationships.
- `06_BIOLOGICAL_MECHANICS.md` — Biological rules and phenotype definitions.
- `AI_HANDOFF.md` — Instructions for AI-assisted development.