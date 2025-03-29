# Simulation Workflow

This document provides a detailed overview of the simulation workflow in this project.

## Complete Pipeline Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │     │                 │
│  GEANT4         │     │  Process        │     │  AtChem2        │     │  Analysis &     │
│  Simulation     │────►│  GEANT4 Output  │────►│  Chemistry      │────►│  Visualization  │
│  (Cosmic Rays)  │     │  (Python)       │     │  Simulation     │     │  (Python)       │
│                 │     │                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘     └─────────────────┘
```

## Detailed Workflow Steps

### 1. GEANT4 Particle Physics Simulation

**Input:** Configuration files in `geant4/run_simulation.mac`
**Process:** Simulates cosmic ray interactions in the atmosphere
**Output:** ROOT files with particle tracks and energy deposition
**Files:**

- `geant4/build/prebioticCosmic_field.root` - Simulation with magnetic field
- `geant4/build/prebioticCosmic_nofield.root` - Simulation without magnetic field

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  Cosmic Ray     │────►│  Earth's        │────►│  Energy         │
│  Particles      │     │  Atmosphere     │     │  Deposition     │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

### 2. Data Processing

**Input:** GEANT4 ROOT output files
**Process:** Extracts relevant ionization data and prepares input for chemical simulation
**Output:** Processed CSV files and AtChem2 input configurations
**Script:** `scripts/process_geant4_output.py`

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  ROOT Files     │────►│  Extract        │────►│  AtChem2        │
│  from GEANT4    │     │  Ionization     │     │  Input Files    │
│                 │     │  Data           │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

### 3. AtChem2 Atmospheric Chemistry Simulation

**Input:** Configuration files in `atchem2/nofield/input/` and `atchem2/withfield/input/`
**Process:** Simulates chemical reactions in the early Earth atmosphere
**Output:** Time-series concentration data for chemical species
**Files:**

- `results/nofield_output.csv` - Chemical evolution without magnetic field
- `results/withfield_output.csv` - Chemical evolution with magnetic field

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  Ionization     │────►│  Chemical       │────►│  Species        │
│  Patterns       │     │  Reactions      │     │  Concentrations │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

### 4. Results Analysis and Visualization

**Input:** AtChem2 output CSV files
**Process:** Analyzes the differences between field/no-field scenarios and generates plots
**Output:** PNG plots and summary statistics
**Script:** `scripts/analyze_results.py`
**Files:** Various plots in the `analysis/` directory

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  Concentration  │────►│  Comparative    │────►│  Plots &        │
│  Data (CSV)     │     │  Analysis       │     │  Statistics     │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## Automation

The entire workflow is automated using:

- **Linux/MacOS**: `run_simulation.sh` script
- **Windows**: `run_simulation.ps1` PowerShell script

These scripts handle the entire pipeline from GEANT4 simulation to final analysis.

## Data Flow Diagram

```
                        ┌───────────────────┐
                        │                   │
                        │  Magnetic Field   │
                        │  Configuration    │
                        │                   │
                        └─────────┬─────────┘
                                  │
                                  ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  Cosmic Ray     │────►│   GEANT4        │────►│  Ionization     │
│  Parameters     │     │   Simulation    │     │  Data           │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                        │
                                                        ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  Chemical       │────►│   AtChem2       │◄────┤  Initial        │
│  Mechanism      │     │   Simulation    │     │  Concentrations │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                  │
                                  ▼
                        ┌─────────────────┐
                        │                 │
                        │  Visualization  │
                        │  & Analysis     │
                        │                 │
                        └─────────────────┘
```

## Key Files and Their Roles

### GEANT4 Configuration

- `geant4/run_simulation.mac`: Primary configuration for particle simulation
- `geant4/src/DetectorConstruction.cc`: Defines atmosphere and magnetic field

### Data Processing

- `scripts/process_geant4_output.py`: Converts GEANT4 output to chemistry input
- `scripts/generate_atchem2_input.py`: Creates configuration for AtChem2

### Chemistry Simulation

- `atchem2/*/input/mechanism.fac`: Chemical reaction network
- `atchem2/*/input/initConcs.config`: Initial species concentrations

### Analysis

- `scripts/analyze_results.py`: Creates plots and statistical analysis
- `analysis/summary.csv`: Final comparison of field vs. no-field results
