# Bacterial Evolution Engine

A modular Python framework for generating and modelling bacterial organisms using an abstract genetic system.

The engine represents genomes as binary sequences, translates them into abstract genetic symbols, identifies genes, evaluates trait expression, and constructs organisms. It is designed to support future evolutionary simulations in which biological processes and environmental interactions produce emergent population-level outcomes.

## Directory Structure

```text
Engine/
│
├── CostEngine.py
├── create_codon_table.py
├── create_genome.py
├── create_genome_config.py
├── ExpressionEngine.py
├── GeneticEngine.py
├── MutationEngine.py
├── Organism.py
├── OrganismEngine.py
├── trait_generator.py
│
└── config/
    ├── codon_table.json
    ├── cost.json
    ├── expression.json
    ├── genome.json
    ├── genome_generation.json
    ├── genome_size.json
    ├── mutation.json
    ├── traits.json
    └── trait_generation.json
```

---

## Core Modules

### 1. GeneticEngine.py

Responsible for genome representation and genetic sequence interpretation.

**Responsibilities:**
- Represent genomes as binary strings.
- Load and interpret the codon table.
- Validate binary genome sequences.
- Translate binary codons into abstract genetic symbols.
- Identify genes using START and STOP codons.
- Identify genes across different reading frames.
- Retain incomplete genes as pseudosequences (`pseudoSeq`).

The genetic system uses an abstract alphabet rather than real amino acids. Multiple binary codons can encode the same symbol, allowing synonymous mutations.

### 2. create_codon_table.py

Generates the binary codon table used by `GeneticEngine.py`.

**Responsibilities:**
- Read genome configuration.
- Generate binary codons of the specified length.
- Reserve codons for START and STOP markers.
- Distribute remaining codons among coding symbols.
- Validate codon degeneracy.
- Save the generated table to `config/codon_table.json`.

Every coding symbol must have at least two synonymous codons.

### 3. trait_generator.py

Generates ideal genetic forms associated with different biological traits.

**Responsibilities:**
- Read the coding alphabet from the codon table.
- Generate random ideal forms.
- Maintain a minimum sequence length.
- Control similarity between generated ideal forms.
- Save generated trait definitions to `config/traits.json`.

Current trait categories include:

| Category | Available traits |
|---|---|
| Energy source | Phototrophy, chemotrophy |
| Carbon source | Autotrophy, heterotrophy |
| Electron donor | Lithotrophy, organotrophy |
| Respiration | Aerobic, anaerobic |
| Movement | Motile, non-motile |
| Shape | Advantage |

### 4. create_genome_config.py

Calculates genome-size parameters using the generated ideal trait forms.

It estimates the genome length required to accommodate at least one gene for each trait category.

The resulting parameters are stored in `config/genome_size.json`.

### 5. create_genome.py

Generates binary genomes containing genes associated with the available trait categories.

**Responsibilities:**
- Load ideal trait forms and codon information.
- Select a trait for each category.
- Generate sequences with controlled similarity to the selected ideal forms.
- Encode sequences into binary codons.
- Add START and STOP markers.
- Assemble the genes into a binary genome.
- Validate the generated genome using the genetic and expression engines.

The generated genome can contain additional incidental or non-functional genes. These are retained rather than automatically removed.

### 6. ExpressionEngine.py

Evaluates gene sequences against the ideal forms defined in `traits.json`.

**Responsibilities:**
- Compare translated gene sequences with ideal trait forms.
- Calculate normalized sequence similarity.
- Determine whether a trait is expressed using the configured similarity threshold.
- Return gene-level expression results.

Pseudosequences are also evaluated. Their functional consequences can be handled by later biological processes.

### 7. CostEngine.py

Calculates the energetic cost associated with maintaining and expressing a genome.

Current cost components:

- **Genome cost:** Cost associated with genome replication.
- **Translation cost:** Cost associated with translating gene sequences.

The translation cost includes residues from pseudosequences.

### 8. MutationEngine.py

Introduces mutations into binary genome sequences.

Supported mutation types:

- Substitution
- Insertion
- Deletion

Mutations are applied probabilistically to the original genome positions. Inserted bases are not reconsidered during the same mutation cycle.

The mutation engine reports mutations but does not determine whether they survive or become established in a population. That is determined by subsequent biological and evolutionary processes.

### 9. Organism.py

Defines the organism data model.

An organism represents an individual bacterium and stores its state, including:

- Organism ID
- Parent ID
- Genome
- Detected genes
- Expressed traits
- Energy
- Generation
- Viability status

It also provides basic state operations, such as energy consumption, energy addition, and death.

### 10. OrganismEngine.py

Coordinates organism construction and organism-level operations.

It connects genome generation with the organism data model, using generated genome information to construct individual organisms.

The Organism Engine is responsible for creating organism instances, while `Organism.py` defines what an organism is.

---

## Configuration Files

All configuration files are stored in the `config/` directory.

| Configuration | Purpose |
|---|---|
| `genome.json` | Defines codon length and output alphabet size. |
| `codon_table.json` | Stores generated binary codon-to-symbol mappings and START/STOP definitions. |
| `trait_generation.json` | Controls ideal trait-form generation, including sequence lengths and similarity constraints. |
| `traits.json` | Stores generated ideal forms for each trait category. |
| `genome_size.json` | Stores estimated genome-size parameters. |
| `genome_generation.json` | Controls genome generation and sequence similarity constraints. |
| `expression.json` | Defines the minimum similarity required for trait expression. |
| `mutation.json` | Controls mutation probability and mutation-type distribution. |
| `cost.json` | Defines genome replication and translation costs. |

### Configuration workflow

The configuration files have dependencies. The general generation order is:

1. `genome.json` defines the genetic alphabet and codon length.
2. `create_codon_table.py` generates `codon_table.json`.
3. `trait_generation.json` controls `trait_generator.py`.
4. `trait_generator.py` generates `traits.json`.
5. `create_genome_config.py` calculates `genome_size.json`.
6. `genome_generation.json` controls `create_genome.py`.
7. `expression.json`, `mutation.json`, and `cost.json` configure their respective engines.

Generated configuration files should be regenerated when their upstream parameters change.

---

## Genetic System

The genetic system is an abstract binary encoding model.

### Genome representation

A genome is represented as a sequence of binary characters:

```text
010101101001...
```

The binary sequence is divided into codons of a configurable length. Each codon maps to a symbol in the abstract output alphabet.

### Codon structure

The first symbol of the output alphabet is reserved for START, and the last symbol is reserved for STOP.

The remaining symbols represent coding units.

Multiple binary codons can encode the same coding symbol. This creates degeneracy in the genetic code and allows some nucleotide-level mutations to leave the translated sequence unchanged.

### Gene identification

Genes are identified using START and STOP codons.

The genetic engine scans different reading frames and identifies complete and incomplete gene sequences. Nested START markers are retained as potential overlapping genes.

A gene without a terminating STOP marker, or with an incomplete coding sequence, is marked as a pseudosequence.

### Trait expression

Genes are translated into abstract sequences and compared against ideal forms.

Expression is determined using normalized Levenshtein similarity:

$$
Similarity = 1 - \frac{Distance(A,B)}{\max(|A|,|B|)}
$$

A gene is considered to express a trait when its similarity reaches or exceeds the configured minimum threshold.

---

## Architectural Design

The engine separates genetic representation