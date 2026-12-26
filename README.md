# Bacterial Evolution — Prototype

A Python prototype for a turn-based bacterial evolution and survival game.

The game design originated with the Bugbears of our lab. The current prototype runs in the terminal, with game mechanics separated from the display layer so that a graphical interface can be added later.

## Stage 1: World Generation

- Generates a randomly shaped, connected board of environment tiles.
- Three environments:
  - Deep Sea
  - Open Ocean
  - Island / Terrain
- Eight-direction movement:
  - N, NE, E, SE, S, SW, W, NW
- Environment distribution can be configured.
- The board uses a coordinate-grid representation with eight-direction neighbour connections.
- The terminal renderer displays the bacterium's current position using `@`.
- The map is randomly generated for each game.

## Stage 2: Bacteria and Traits

Each bacterium has:

- ATP (energy resource).
- Board location.
- Survival state (alive/dead).
- Nutritional strategy.
- Movement strategy.

### Nutritional Strategy

Consists of three independent components:

**Energy source**
- Phototrophy
- Chemotrophy

**Carbon source**
- Autotrophy
- Heterotrophy

**Electron donor**
- Lithotrophy
- Organotrophy

The exact allowed nutritional combinations have not yet been finalized.

### Movement Strategy

Each bacterium receives one movement strategy:

- Flagella
- Non-motile
- Shape Advantage

Initial nutritional and movement traits are randomized independently in the normal game.

## Stage 3: Movement System

The movement engine supports three strategies.

### Flagella

The player has three movement options:

1. Manually chooses move/pass and direction.
2. Binary die determines move/pass; the player chooses direction if moving.
3. Binary die and direction die determine movement.

Flagella ATP costs:

| Option | Movement decision | ATP cost |
|---|---|---:|
| 1 | Player chooses movement and direction | 2 |
| 2 | Binary die; player chooses direction | 1 |
| 3 | Binary die and direction die | 0 |

### Non-motile

- Rolls a binary die to determine move/pass.
- If moving, direction is randomly selected.

### Shape Advantage

- Attempts two independent random movement steps.
- Each step uses a randomly selected direction.
- A blocked first step does not prevent the second attempt.

### Movement Rules

- Movement is restricted to existing neighbouring tiles.
- Movement outside the generated map is blocked.
- Successful movement updates the bacterium's location.
- Movement events record start/end positions and movement details.
- Each successful step is evaluated independently.

### Environment Transition Detection

Every successful movement step checks whether the bacterium entered a different environment.

- Same environment: no transition.
- Different environment: transition is recorded.
- Each step is checked independently.

A Shape Advantage move can therefore produce multiple environment transitions during one turn.

## Stage 4: Mutation System

Entering a different environment triggers a compulsory mutation event.

### Mutation Magnitude

Mutation magnitude is determined by drawing one card from a finite, Poisson-based mutation deck.

Current configuration in `organisms/mutation.py`:

| Parameter | Default | Description |
|---|---:|---|
| `LAMBDA` | 1.0 | Poisson distribution parameter |
| `DECK_SIZE` | 100 | Total number of mutation cards |
| `MAX_MUTATION_MAGNITUDE` | 3 | Maximum number of trait changes |

The deck contains cards representing:

- 0 trait changes
- 1 trait change
- 2 trait changes
- 3 trait changes

Card counts are calculated from Poisson probabilities, normalized over the configured magnitude range, and rounded to integer counts.

The deck is shuffled and cards are drawn without replacement.

When the deck is exhausted, the mutation engine currently raises an error. Deck replenishment or reshuffling has not yet been implemented.

### Mutable Trait Categories

Four independently mutable categories:

1. Energy source
2. Carbon source
3. Electron donor
4. Movement strategy

The mutation engine randomly selects the affected categories according to the drawn mutation magnitude.

A replacement trait is selected uniformly from its available options.

A mutation can produce the same trait as before. It still counts as a mutation event.

### Current Mutation Limitations

- Trait replacement currently uses uniform random selection.
- Mutation probabilities are not yet weighted by environmental fitness.
- Neutral, beneficial and unfavourable mutation probabilities remain a possible future addition.

## Stage 5: Environmental Fitness and ATP

The bacterium's nutritional strategy is evaluated against the environment it currently occupies.

Three nutritional traits contribute independently to environmental fitness:

- Energy source
- Carbon source
- Electron donor

Movement strategy is currently excluded from environmental fitness.

### Fitness Values

| Fitness | Meaning |
|---:|---|
| +1 | Advantage |
| 0 | Neutral |
| -1 | Disadvantage |

Current environmental fitness table:

| Trait | Deep Sea | Open Ocean | Island |
|---|---:|---:|---:|
| Phototrophy | -1 | +1 | +1 |
| Chemotrophy | +1 | 0 | 0 |
| Autotrophy | 0 | +1 | +1 |
| Heterotrophy | +1 | 0 | 0 |
| Lithotrophy | +1 | 0 | 0 |
| Organotrophy | 0 | 0 | +1 |

These values are game-balance assumptions, not universal biological classifications.

### ATP Adjustment

The fitness contributions of the three nutritional traits are summed:

`Total fitness = Energy source + Carbon source + Electron donor`

The total is multiplied by the configured ATP fitness multiplier.

Current default:

`ATP fitness multiplier = 2.0`

For example, a total fitness of +2 produces an ATP adjustment of +4, while a total fitness of -1 produces an adjustment of -2.

### Evaluation Timing

- Environmental fitness is evaluated once at the beginning of each turn.
- The bacterium is evaluated against the environment it occupies at that point.
- Moving into a different environment changes the environment used for the next turn's evaluation.
- ATP depletion causes the bacterium to die.

## Stage 6: Turn-Based Game Loop

The current prototype runs a repeated turn-based loop.

At the beginning of each turn:

1. Evaluate environmental fitness.
2. Apply the corresponding ATP adjustment.
3. Display the bacterium's current status.
4. Render the board.
5. Accept the player's movement decision.
6. Execute movement.
7. Detect environment transitions.
8. Trigger mutations when entering a different environment.
9. Display updated traits, ATP and position.

The terminal output is displayed progressively, rather than printing the entire game state at once.

The current game supports one human-controlled bacterium. Bot-controlled bacteria and multiplayer support are planned.

## Running the Prototype

From the project root:

```bash
python main.py
```

This starts a normal game with randomized initial traits.

### Flagella Test Mode

A separate test script can be used to force the starting movement strategy to Flagella:

```bash
python test.py
```

This is intended for testing Flagella movement options and ATP costs without changing the normal game's randomized starting traits.

## Running Tests

From the project root:

```bash
python -m unittest discover -s tests -v
```

## Current Project Structure

```text
bacterial_evolution/
│
├── main.py
├── test.py
│
├── config/
│   └── settings.py
│
├── world/
│   ├── environment.py
│   ├── tile.py
│   ├── board.py
│   └── map_generator.py
│
├── organisms/
│   ├── bacterium.py
│   ├── traits.py
│   ├── trait_factory.py
│   ├── mutation.py
│   └── environmental_fitness.py
│
├── mechanics/
│   ├── movement.py
│   └── environmental_effect.py
│
├── players/
│   └── human.py
│
├── interface/
│   └── board_renderer.py
│
├── utils/
│   └── dice.py
│
└── tests/
```

## Planned Mechanics

The following systems are not yet implemented:

- Environment-dependent mutation probabilities.
- Environmental exposure thresholds.
- Necrosis and boundary-crossing penalties.
- Death and corpse generation.
- Corpse consumption and ATP recovery.
- DNA acquisition through corpse consumption.
- Bot-controlled bacteria.
- Multiple players (2–8 bacteria).
- Game-ending conditions based on the last surviving bacterium.
- Rich terminal interface.
- Graphical interface.

## Development Approach

The prototype is being developed incrementally.

Game mechanics are implemented and tested independently before being connected to the main game loop.

Undecided game parameters remain configurable rather than being assigned arbitrary values.

## Acknowledgements

**Game design:** Originated with the Bugbears (our lab).  
**Code development:** A collaboration between Inder Raj Singh and AI.