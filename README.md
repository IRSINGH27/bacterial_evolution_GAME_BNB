# Bacterial Evolution — Stage 1

A Python-based, turn-based bacterial evolution and survival game.

The game design originated with the Bugbears of our lab. The prototype simulates bacterial survival, environmental adaptation, movement, mutation, and competition across a randomly generated world.

The game currently runs in the terminal. Its architecture separates game mechanics, world generation, player controllers, and display systems to support future simulation experiments and graphical interfaces.

## Project Overview

The game supports:

- Randomly generated, connected environments.
- Multiple independently evolving bacteria.
- Nutritional and movement strategies.
- Environmental fitness and ATP dynamics.
- Environment-triggered mutations.
- Human-controlled and bot-controlled players.
- Turn-based multiplayer competition.
- Independent random seeds for game systems.
- Game saving and restoration.

---

# Implemented Systems

## Stage 1: World Generation

The world consists of a randomly generated, connected coordinate-grid board.

### Environments

- Deep Sea
- Open Ocean
- Shallow Ocean
- Island / Terrain

### Map Mechanics

- Configurable map size and environment distribution.
- Eight-direction movement: N, NE, E, SE, S, SW, W, NW.
- Neighbour relationships are explicitly stored for each tile.
- The generated board is connected.
- Each tile has an associated environment.
- Each game uses a configurable world-generation seed.

The terminal renderer displays bacteria and their positions on the board.

## Stage 2: Bacteria and Traits

Each bacterium maintains its own biological and evolutionary state.

### Bacterium Properties

- ATP (energy resource).
- Board location.
- Survival state.
- Death reason.
- Nutritional strategy.
- Respiration strategy.
- Movement strategy.
- Mutation history.

### Nutritional Strategy

Three independently represented components:

**Energy source**
- Phototrophy
- Chemotrophy

**Carbon source**
- Autotrophy
- Heterotrophy

**Electron donor**
- Lithotrophy
- Organotrophy

### Respiration Strategy

- Aerobic
- Anaerobic

### Movement Strategy

- Flagella
- Non-motile
- Shape Advantage

Initial traits are randomized independently when creating a new bacterium.

## Stage 3: Movement System

The movement engine supports three movement strategies.

### Flagella

Three movement options:

1. Player chooses move/pass and direction.
2. Binary die determines move/pass; player or bot chooses direction.
3. Binary die and direction die determine movement.

| Option | Movement decision | ATP cost |
|---|---|---:|
| 1 | Direct movement control | 2 |
| 2 | Random move/pass, selected direction | 1 |
| 3 | Random move/pass and direction | 0 |

The ATP costs are configurable through the movement engine.

### Non-motile

- Rolls a binary die to determine move/pass.
- If moving, direction is randomly selected.

### Shape Advantage

- Attempts two independent movement steps.
- Each step uses a randomly selected direction.
- A blocked first step does not prevent the second attempt.
- Each successful step is evaluated independently.

### Movement Rules

- Movement is restricted to existing neighbouring tiles.
- Movement outside the generated map is blocked.
- Successful movement updates the bacterium's location.
- Movement events record starting and ending positions, ATP expenditure, and movement details.

### Environment Transition Detection

Every successful movement step checks whether the bacterium entered a different environment.

- Same environment: no transition.
- Different environment: transition is recorded.
- Each transition can trigger a mutation event.

A Shape Advantage move can therefore produce multiple environment transitions in one turn.

## Stage 4: Mutation System

Entering a different environment triggers a compulsory mutation event.

### Mutation Magnitude

Mutation magnitude is determined by drawing one card from a finite, Poisson-based mutation deck.

| Parameter | Default | Description |
|---|---:|---|
| `LAMBDA` | 1.0 | Poisson distribution parameter |
| `DECK_SIZE` | 100 | Total mutation cards |
| `MAX_MUTATION_MAGNITUDE` | 3 | Maximum number of trait changes |

The deck contains cards representing:

- 0 trait changes
- 1 trait change
- 2 trait changes
- 3 trait changes

Card counts are calculated from Poisson probabilities, normalized over the configured magnitude range, and rounded to integer counts.

Cards are shuffled and drawn without replacement.

The mutation engine maintains its own random state.

### Mutable Trait Categories

Four independently mutable categories:

1. Energy source
2. Carbon source
3. Electron donor
4. Movement strategy

The mutation engine randomly selects affected categories according to the drawn mutation magnitude.

A replacement trait is selected uniformly from its available options.

A mutation can produce the same trait as before and still counts as a mutation event.

### Current Mutation Limitations

- Trait replacement uses uniform random selection.
- Mutation probabilities are not yet weighted by environmental fitness.
- Deck replenishment after exhaustion has not yet been implemented.

## Stage 5: Environmental Fitness and ATP

Environmental fitness determines the ATP adjustment received by a bacterium.

The current fitness model evaluates four categories:

- Energy source
- Carbon source
- Electron donor
- Respiration

Movement strategy is excluded from environmental fitness.

### Fitness Values

| Fitness | Meaning |
|---:|---|
| +1 | Advantage |
| 0 | Neutral |
| -1 | Disadvantage |

### Environmental Fitness Table

| Trait | Deep Sea | Open Ocean | Shallow Ocean | Island |
|---|---:|---:|---:|---:|
| Phototrophy | -1 | +1 | +1 | +1 |
| Chemotrophy | +1 | 0 | 0 | 0 |
| Autotrophy | 0 | +1 | +1 | +1 |
| Heterotrophy | +1 | 0 | 0 | 0 |
| Lithotrophy | +1 | 0 | 0 | 0 |
| Organotrophy | 0 | 0 | +1 | +1 |
| Aerobic | -1 | +1 | +1 | +1 |
| Anaerobic | +1 | -1 | -1 | -1 |

These values are game-balance assumptions, not universal biological classifications.

### ATP Adjustment

The fitness contributions are summed:

`Total fitness = Sum of individual trait fitness values`

The result is multiplied by the configured ATP fitness multiplier.

`ATP adjustment = Total fitness × ATP fitness multiplier`

Current default:

`ATP fitness multiplier = 2.0`

For example:

- Total fitness of +2 produces +4 ATP.
- Total fitness of -1 produces -2 ATP.
- Total fitness of 0 produces no ATP adjustment.

### Evaluation Timing

- Environmental fitness is evaluated at the beginning of each player's turn.
- The bacterium is evaluated against its current environment.
- Moving into another environment changes the environment used for the next turn's evaluation.
- Environmental effects and movement expenditure are recorded separately.

## Stage 6: ATP and Necrosis

ATP represents the bacterium's energy reserve.

The current survival boundaries are:

| ATP condition | Outcome |
|---|---|
| ATP ≤ 0 | Death by ATP depletion |
| 0 < ATP ≤ 1,000 | Survives |
| ATP > 1,000 | Death by ATP overload |

ATP is not intended to be silently capped before evaluating the upper survival boundary.

Death events retain their associated death reason for game statistics.

## Stage 7: Multiplayer System

The game supports 2–4 players sharing a common board.

Each player has an independent:

- Bacterium.
- Lineage.
- Mutation engine.
- Movement engine.
- Player controller.

### Player Types

**Human player**

Makes movement decisions interactively through the terminal.

**Bot player**

Uses an automated decision-making strategy through the same controller interface as a human player.

Human and bot players can participate in the same game.

### Available Bot Strategies

| Bot | Behaviour |
|---|---|
| Random | Makes randomized movement decisions |
| Survival | Prioritizes environmental ATP potential and energy conservation |
| Explorer | Prefers unexplored locations |
| Adaptive | Evaluates environmental ATP potential and movement costs |

Bot strategies are implemented separately from the movement engine. Bots select actions; the movement engine executes them.

This separation allows new decision-making algorithms to be introduced without changing the underlying game mechanics.

### Turn-Based Competition

Players take turns sequentially.

During each turn:

1. Evaluate environmental fitness.
2. Apply the ATP adjustment.
3. Check whether the bacterium remains alive.
4. Display the current game state.
5. Request a human or bot movement decision.
6. Execute movement.
7. Detect environmental transitions.
8. Trigger mutations.
9. Update lineage history and player status.
10. Advance to the next player.

Eliminated players are skipped.

### Game Ending

The game ends when:

- Only one bacterium remains alive.
- All bacteria have been eliminated.
- The configured maximum round limit is reached.

## Stage 8: Save and Load

The multiplayer game supports saving and restoring game state.

Saved information includes:

- Game configuration.
- World generation seed.
- Board layout.
- Environment assignments.
- Neighbour connections.
- Player information.
- Bacterium state.
- Lineage state.
- Mutation engine state.
- Movement engine state.
- Current round and player index.
- Player controller type and bot strategy.

The current multiplayer save format uses schema version 2.

Legacy schema-v2 saves without controller information restore their players as human-controlled.

Exact restoration of bot decision history and strategy-specific memory is still under development.

---

# Running the Game

From the project root:

```bash
python main.py
```

The startup menu allows the user to:

- Start a new game.
- Load a saved game.
- Exit.

During new-game setup, each player can be configured as a human or bot.

Bot players can use Random, Survival, Explorer, or Adaptive strategies.

## Running Tests

From the project root:

```bash
python -m unittest discover -s tests -v
```

---

# Project Structure

```text
bacterial_evolution/
│
├── main.py
│
├── config/
│   ├── settings.py
│   └── game_config.py
│
├── world/
│   ├── environment.py
│   ├── tile.py
│   ├── board.py
│   └── map_generator.py
│
├── organisms/
│   ├── bacterium.py
│   ├── lineage.py
│   ├── traits.py
│   ├── trait_factory.py
│   ├── mutation.py
│   └── environmental_fitness.py
│
├── mechanics/
│   ├── movement.py
│   ├── environmental_effect.py
│   └── necrosis.py
│
├── players/
│   ├── human.py
│   ├── bot.py
│   └── bot_strategies.py
│
├── interface/
│   ├── board_renderer.py
│   ├── startup_menu.py
│   └── game_menu.py
│
├── utils/
│   ├── dice.py
│   └── save_manager.py
│
├── simulation/
│
├── saves/
│
└── tests/
```

---

# Planned Development

## Stage 9: Automated Simulation Framework

Develop a headless simulation system for running repeated games without human input or terminal rendering.

Planned capabilities:

- Bot-versus-bot experiments.
- Configurable game counts.
- Reproducible simulation seeds.
- Automated game execution.
- Per-player performance metrics.
- CSV result export.
- Strategy comparison.

## Stage 10: Bot Optimization

Evaluate bot performance through repeated simulations.

Potential metrics:

- Survival duration.
- Final ATP.
- Total ATP gained and consumed.
- Number of mutations.
- Environmental occupancy.
- Movement frequency.
- Win rate.
- Death reason.

Explore optimization methods to identify effective bot decision parameters.

## Stage 11: Evolutionary and Environmental Experiments

Potential research directions:

- Environmental selection and adaptation.
- Nutritional strategy evolution.
- Mutation frequency and magnitude.
- Environmental transitions and survival.
- Competitive interactions between bacterial lineages.
- Long-term evolutionary dynamics.

## Stage 12: Extended Game Mechanics

Potential additions:

- Environment-dependent mutation probabilities.
- Environmental exposure thresholds.
- Boundary-crossing penalties.
- Death and corpse generation.
- Corpse consumption and ATP recovery.
- DNA acquisition through corpse consumption.
- More complex evolutionary interactions.

## Stage 13: Interface Development

Potential future additions:

- Rich terminal interface.
- Graphical board visualization.
- Interactive game dashboard.
- Simulation result visualization.

---

# Development Approach

The project is developed incrementally.

Core mechanics are implemented and tested independently before integration into the game loop.

The architecture separates:

- World generation.
- Organism state and traits.
- Evolutionary mechanics.
- Player decision-making.
- Game execution.
- User interface.
- Automated simulation.

This separation is intended to support reproducible computational experiments and future extensions.

Undecided game parameters remain configurable rather than being assigned arbitrary values.

# Acknowledgements

**Game design:** Originated with the Bugbears (our lab).

**Code development:** A collaboration between Inder Raj Singh and AI.