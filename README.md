
# Bacterial Evolution — Prototype

A Python prototype for a turn-based bacterial evolution and survival game.
The current prototype runs in the terminal, with game mechanics separated
from the display layer so a graphical interface can be added later.

## Stage 1: World Generation

- Generates a randomly shaped, connected board of environment tiles.
- Three environments:
  - Deep Sea
  - Open Ocean
  - Island / Terrain
- Eight-direction movement:
  - N, NE, E, SE, S, SW, W, NW
- Environment distribution can be configured.
- The terminal renderer displays the bacterium's current position using `X`.

The board uses a coordinate-grid representation with eight-direction
neighbour connections.

## Stage 2: Bacteria and Traits

Each bacterium has:

- ATP (energy resource).
- Board location.
- Survival state (alive/dead).
- Nutritional strategy.
- Movement strategy.

### Nutritional Strategy

Consists of three independent components:

- Energy source:
  - Phototrophy
  - Chemotrophy
- Carbon source:
  - Autotrophy
  - Heterotrophy
- Electron donor:
  - Lithotrophy
  - Organotrophy

The exact allowed nutritional combinations have not yet been finalized.

### Movement Strategy

Each bacterium receives one randomly assigned movement strategy:

- Flagella
- Non-motile
- Shape advantage

Initial nutritional and movement traits are randomized independently.

## Stage 3: Movement System

The movement engine supports three strategies.

### Flagella

Three movement options:

1. Player chooses move/pass and direction.
2. Binary die determines move/pass; player chooses direction if moving.
3. Binary die and direction die determine movement.

Flagella ATP costs are configurable and currently set to zero for testing.

### Non-motile

- Rolls a binary die to determine move/pass.
- If moving, direction is randomly selected.

### Shape Advantage

- Attempts two independent random movement steps.
- Each step uses a randomly selected direction.

### Movement Rules

- Movement is restricted to existing neighbouring tiles.
- Movement outside the generated map is blocked.
- Successful movement updates the bacterium's location.
- Movement events record start/end positions and movement details.

### Environment Transition Detection

Every successful movement step checks whether the bacterium entered
a different environment.

- Same environment: no transition.
- Different environment: transition is recorded.
- Each step is checked independently.

A Shape Advantage move can therefore produce multiple environment
transitions during one turn.

## Stage 4: Mutation System

Entering a different environment triggers a compulsory mutation event.

### Mutation Magnitude

Mutation magnitude is determined by drawing one card from a finite,
Poisson-based mutation deck.

Current configuration in `organisms/mutation.py`:

| Parameter | Default | Description |
|---|---:|---|
| LAMBDA | 1.0 | Poisson distribution parameter |
| DECK_SIZE | 100 | Total number of mutation cards |
| MAX_MUTATION_MAGNITUDE | 3 | Maximum number of trait changes |

The deck contains cards representing:

- 0 trait changes
- 1 trait change
- 2 trait changes
- 3 trait changes

Card counts are calculated from the Poisson probabilities, normalized
over the configured magnitude range, and rounded to integer counts.

The deck is shuffled and cards are drawn without replacement.

When the deck is exhausted, the mutation engine currently raises an error.
Deck replenishment or reshuffling has not yet been implemented.

### Mutable Trait Categories

Four independently mutable categories:

1. Energy source
2. Carbon source
3. Electron donor
4. Movement strategy

The mutation engine randomly selects the affected categories according
to the drawn mutation magnitude.

A replacement trait is selected uniformly from its available options.

A mutation can produce the same trait as before. It still counts as
a mutation event.

### Current Mutation Limitations

- Trait replacement currently uses uniform random selection.
- Environmental fitness weighting is not implemented yet.
- Neutral, beneficial and unfavourable mutation probabilities are
  planned for a later stage.

## Running the Prototype

From the project root:

```bash
python main.py
```

The current `main.py` is a single-turn test harness.

It:

1. Generates a random world.
2. Creates one bacterium.
3. Randomizes its initial traits.
4. Displays the world and bacterium position.
5. Accepts a human movement decision.
6. Executes movement.
7. Detects environment transitions.
8. Triggers mutations when entering a different environment.
9. Displays updated traits and position.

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
│   └── mutation.py
│
├── mechanics/
│   └── movement.py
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

The following systems are not implemented yet:

- Environment-dependent mutation probabilities.
- Environmental exposure thresholds.
- ATP gain and loss based on environmental conditions.
- Necrosis and boundary-crossing penalties.
- Death and corpse generation.
- Corpse consumption and ATP recovery.
- DNA acquisition through corpse consumption.
- Bot-controlled bacteria.
- Multiple players.
- Repeated turn-based game loop.
- Rich terminal interface and later graphical interface.

## Development Approach

The prototype is being developed incrementally.

Game mechanics are implemented and tested independently before
being connected to the main game loop.

Undecided game parameters remain configurable rather than being
assigned arbitrary values.

## Acknowledge
**Game design:** Originated with the Bugbears of our lab.  
**Code development:** A collaboration between Inder Raj Singh and AI.