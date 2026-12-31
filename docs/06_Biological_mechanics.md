# Biological Mechanics

## 1. Overview

The Bacterial Evolution Game models bacterial survival and adaptation through a combination of nutritional strategies, environmental fitness, movement, mutation, cooperation, and necrosis.

Each bacterium has a phenotype that determines how it interacts with its environment.

The biological model is built around five characteristics:

1. Energy source.
2. Carbon source.
3. Electron donor.
4. Respiration strategy.
5. Movement strategy.

These characteristics influence bacterial behaviour, environmental adaptation, and survival.

---

## 2. Bacterial Phenotype

### 2.1 Energy Source

Defines how a bacterium obtains energy.

| Trait | Description |
|---|---|
| Phototrophy | Uses light as an energy source. |
| Chemotrophy | Obtains energy through chemical processes. |

### 2.2 Carbon Source

Defines how a bacterium obtains carbon.

| Trait | Description |
|---|---|
| Autotrophy | Uses inorganic carbon sources. |
| Heterotrophy | Uses organic carbon sources. |

### 2.3 Electron Donor

Defines the source of electrons used in metabolic processes.

| Trait | Description |
|---|---|
| Lithotrophy | Uses inorganic electron donors. |
| Organotrophy | Uses organic electron donors. |

### 2.4 Respiration Strategy

Defines the organism's respiration strategy.

| Trait | Description |
|---|---|
| Aerobic | Uses oxygen-dependent respiration. |
| Anaerobic | Uses respiration without oxygen. |

### 2.5 Movement Strategy

Defines how an organism moves through the environment.

| Trait | Description |
|---|---|
| Flagella | Uses flagella-based movement. |
| Non-motile | Does not actively move using flagella. |
| Shape advantage | Uses organism shape to gain movement advantages. |

---

## 3. Nutritional Strategy Combinations

The three nutritional characteristics each have two possible states.

Therefore:

\[
N = 2^3 = 8
\]

The eight possible nutritional combinations are:

| Energy | Carbon | Electron donor |
|---|---|---|
| Phototrophy | Autotrophy | Lithotrophy |
| Phototrophy | Autotrophy | Organotrophy |
| Phototrophy | Heterotrophy | Lithotrophy |
| Phototrophy | Heterotrophy | Organotrophy |
| Chemotrophy | Autotrophy | Lithotrophy |
| Chemotrophy | Autotrophy | Organotrophy |
| Chemotrophy | Heterotrophy | Lithotrophy |
| Chemotrophy | Heterotrophy | Organotrophy |

These combinations represent the nutritional strategies tracked by the simulation.

## 4. Complete Phenotype Combinations

The complete phenotype includes all five characteristics.

\[
N_{\text{phenotypes}}
= 2 \times 2 \times 2 \times 2 \times 3
= 48
\]

The simulation can therefore distinguish eight nutritional strategies and 48 complete phenotypes.

This distinction is important:

- Nutritional strategy describes energy, carbon, and electron-donor acquisition.
- Complete phenotype additionally includes respiration and movement.

---

## 5. Environmental Fitness

Bacteria interact with environmental conditions through their biological traits.

Environmental fitness is evaluated across four categories:

- Energy source.
- Carbon source.
- Electron donor.
- Respiration strategy.

Fitness values represent whether a particular trait is beneficial, neutral, or detrimental in a given environment.

The sign convention is:

| Value | Meaning |
|---|---|
| Positive | Beneficial interaction. |
| Zero | Neutral interaction. |
| Negative | Detrimental interaction. |

A conceptual environmental fitness expression is:

\[
F_{\text{environment}}
=
F_E + F_C + F_D + F_R
\]

Where:

- \(F_E\): Energy-source fitness.
- \(F_C\): Carbon-source fitness.
- \(F_D\): Electron-donor fitness.
- \(F_R\): Respiration fitness.

The resulting fitness contribution is used in environmental ATP calculations.

### ATP Adjustment

The environmental contribution is scaled by an ATP multiplier:

\[
\Delta ATP_{\text{environment}}
=
F_{\text{environment}} \times M_{\text{ATP}}
\]

Where \(M_{\text{ATP}}\) is the configured ATP multiplier.

The exact implementation, including the order of ATP costs and gains, is defined by the environmental mechanics module.

---

## 6. Mutation

Mutation introduces variation into bacterial populations.

The mutation process uses a Poisson-distributed number of mutation events.

\[
P(K=k)
=
\frac{e^{-\lambda}\lambda^k}{k!}
\]

Where:

- \(K\) is the number of mutation events.
- \(\lambda\) is the mutation-rate parameter.
- \(k\) is a non-negative integer.

The mutation configuration controls the mutation process.

The current documented mutable categories are:

- Energy source.
- Carbon source.
- Electron donor.
- Movement strategy.

Respiration strategy is not currently included among the mutable categories in the documented model.

Mutation can change a bacterium's phenotype and nutritional strategy.

The simulation distinguishes between:

- Mutation events.
- Selected mutation categories.
- Actual trait changes.
- Nutritional strategy changes.
- Complete phenotype changes.

These are different measurements and should not be treated as equivalent.

---

## 7. Movement

Movement determines how bacteria navigate the board.

The available strategies are:

- Flagella.
- Non-motile.
- Shape advantage.

Movement can influence access to different environments and therefore indirectly affect environmental fitness and survival.

Movement may also involve ATP costs, which are part of the organism's energy balance.

Exact movement probabilities, costs, and rules are defined in the movement mechanics and configuration files.

---

## 8. Cooperation

Cooperation allows bacteria to interact and exchange resources or benefits.

The cooperation system is governed by configurable parameters.

The documented optimization parameters include:

- Interaction probability.
- Cooperation probability.
- Maximum contribution fraction.
- Benefit-cost ratio.
- Maximum interactions per bacterium per round.

Cooperation can influence ATP availability and survival.

The cooperation mechanics and gameplay-level cooperation coordination are separated into:

- `mechanics/cooperation.py`
- `game/cooperation_handler.py`

The simulation uses the cooperation mechanics without requiring terminal interaction.

---

## 9. Necrosis and Survival

Bacteria can die when their energy state becomes non-viable.

The documented ATP survival conditions are:

| ATP condition | Outcome |
|---|---|
| ATP ≤ 0 | Death due to depletion. |
| 0 < ATP ≤ 1000 | Survives. |
| ATP > 1000 | Death due to overload. |

These thresholds describe the current documented game rules and should be checked against the configuration and necrosis implementation before being changed.

The necrosis system handles death-related state changes.

---

## 10. Evolutionary Lineages

Lineage tracking records evolutionary relationships between bacterial organisms.

Lineage information can be used to study:

- Organism ancestry.
- Mutation history.
- Lineage development.
- Differences between surviving and extinct lineages.

The lineage system is implemented in `organisms/lineage.py`.

Lineage information provides a separate evolutionary perspective from phenotypic diversity: organisms can share a phenotype while belonging to different lineages.

---

## 11. Biological Metrics

The simulation framework tracks several biological measurements.

### 11.1 Nutritional Strategy Frequencies

Tracks the frequency of each of the eight nutritional strategies.

### 11.2 Complete Phenotype Frequencies

Tracks the frequency of each of the 48 complete phenotypes.

### 11.3 Trait Frequencies

Tracks individual trait-category frequencies, including:

- Energy source.
- Carbon source.
- Electron donor.
- Respiration.
- Movement.

### 11.4 Phenotypic Transitions

Tracks changes in nutritional strategies and complete phenotypes during simulation.

### 11.5 Survival by Initial Strategy

Compares survival outcomes according to the nutritional strategy an organism started with.

### 11.6 Phenotypic Diversity

The simulation uses richness and Shannon entropy to quantify diversity.

Richness:

\[
S = \text{Number of distinct observed phenotypes}
\]

Shannon entropy:

\[
H = -\sum_{i=1}^{S} p_i \ln(p_i)
\]

Where \(p_i\) is the relative frequency of phenotype \(i\).

Normalized Shannon entropy:

\[
H_{\text{normalized}}
=
\frac{H}{\ln(S)}
\]

For \(S > 1\), this normalizes entropy to a range between zero and one.

For a single observed category, normalized entropy requires a special-case definition in the implementation.

---

## 12. Biological Model and Simulation

The biological mechanics are used by the simulation framework to investigate how environmental conditions and game parameters influence:

- Survival.
- Nutritional strategy distribution.
- Complete phenotype distribution.
- Phenotypic diversity.
- Mutation-driven changes.
- Strategy transitions.
- Cooperation outcomes.
- Population dynamics.

The purpose of these measurements is to evaluate whether parameter configurations produce meaningful evolutionary dynamics rather than simply maximizing organism survival.