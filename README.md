# Magnetized Prebiotic Cosmic Simulation

This project simulates cosmic ray interactions with a prebiotic atmosphere under the influence of a magnetic field, followed by modeling of the resulting atmospheric chemistry to investigate the production of prebiotic molecules.

## Overview

The project aims to investigate how early Earth's magnetic field may have affected the production of prebiotic molecules by cosmic rays. It combines physics-based Monte Carlo simulation (GEANT4) with atmospheric chemistry modeling (AtChem2) to quantify the effects of magnetic fields on prebiotic molecule production.

Key research questions:

- How does a planetary magnetic field affect the spatial distribution of cosmic ray energy deposition?
- Does this altered energy distribution affect the production rates of key prebiotic molecules like HCN and N₂O?
- How do electron trajectories differ under magnetic field conditions, and what implications does this have?
- Could magnetic fields have played a significant role in the chemistry of early Earth's atmosphere?

## Project Structure

```
magnetized-prebiotic-cosmic-sim/
├── geant4/               # GEANT4 simulation of cosmic rays in atmosphere
│   ├── include/          # Header files
│   ├── src/              # Source files
│   ├── CMakeLists.txt    # Build system
│   └── *.mac             # Macro files for GEANT4
├── scripts/              # Processing and analysis scripts
│   ├── analyze_electron_trajectories.py  # Analysis of electron paths
│   ├── analyze_results.py                # Chemical analysis
│   ├── generate_atchem2_input.py         # AtChem2 config generator
│   ├── generate_simulated_output.py      # Fallback data generator
│   └── process_geant4_output.py          # GEANT4 data processor
├── atchem2/              # AtChem2 chemical simulations
│   ├── nofield/          # No-field case configuration and results
│   └── withfield/        # With-field case configuration and results
├── results/              # Raw simulation output
├── analysis/             # Analysis results and figures
│   └── electron_trajectories/ # Electron motion analysis
├── docs/                 # Comprehensive documentation
├── logs/                 # Simulation logs directory
└── archive/              # Original planning documents and reference materials
```

## Requirements

- GEANT4 (v11.0 or higher)
- Python 3.7+
- AtChem2 (optional - the system can generate simulated outputs if not available)
- Python packages: numpy, pandas, matplotlib, scipy, uproot, awkward, seaborn

## Quick Start Guide

### 1. Install GEANT4

If GEANT4 is not already installed, use the provided installation script:

```bash
./install_geant4.sh
```

Alternatively, follow the manual installation instructions in [docs/GEANT4_INSTALL.md](docs/GEANT4_INSTALL.md).

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Complete Simulation Pipeline

The entire simulation pipeline can be run using the provided shell script:

```bash
chmod +x run_simulation.sh
./run_simulation.sh
```

This will:

1. Build and run the GEANT4 simulations (with and without magnetic field)
2. Process the GEANT4 output to generate ionization rates
3. Generate AtChem2 input files based on the ionization data
4. Run the AtChem2 chemistry simulations (or generate simulated outputs if AtChem2 is not available)
5. Analyze electron trajectories to understand magnetic field effects
6. Analyze the chemical results and generate comparison plots

### 4. Windows Users

For Windows users, a PowerShell script is provided with the same functionality:

```powershell
.\run_simulation.ps1
```

### 5. View Results

After running the simulation, view the analysis results in the `analysis/` directory:

- Summary data: `analysis/summary.csv` and `analysis/summary.txt`
- Evolution plots: `analysis/*.png` showing time evolution of key species
- Energy deposition visualization: `results/ionization_analysis.png`
- Electron trajectory analysis: `analysis/electron_trajectories/*.png`

## Configuration Options

The simulation can be customized using command-line options:

```bash
./run_simulation.sh --proton-flux 1e7 --events 50000
```

Available options:

- `--no-geant4`: Skip GEANT4 simulation and use existing data
- `--no-atchem2`: Skip AtChem2 simulation and use existing data
- `--proton-flux VALUE`: Set incident proton flux to VALUE protons/cm²/s (default: 1e6)
- `--events VALUE`: Set number of GEANT4 events (default: 10000)
- `--simulation-days VALUE`: Set number of days to simulate in AtChem2 (default: 20)
- `--force-simulated`: Force the use of simulated AtChem2 output
- `--skip-electron-analysis`: Skip the electron trajectory analysis
- `--no-deps-check`: Skip dependency checking and installation

## Electron Trajectory Analysis

A unique feature of this project is detailed analysis of how magnetic fields affect electron trajectories:

- Compares electron end positions with and without magnetic fields
- Analyzes radial distribution differences
- Correlates electron distributions with ionization patterns
- Generates statistical reports on confinement effects
- Produces visualizations of trajectory differences

Example output can be found in the `analysis/electron_trajectories/` directory after running the simulation.

## Methodology

1. **GEANT4 Simulation**: Models cosmic ray protons interacting with a prebiotic atmosphere (N₂-CO₂-CH₄) with and without a magnetic field, tracking energy deposition and ionization events.
2. **Electron Trajectory Analysis**: Analyzes how the magnetic field affects electron motion patterns and energy deposition.
3. **Chemical Processing**: Converts ionization rates into AtChem2 photolysis rates to model radical production.
4. **AtChem2 Simulation**: Models the atmospheric chemistry using a chemical mechanism focused on prebiotic molecule production pathways.
5. **Analysis**: Compares the two cases (with and without magnetic field) to quantify differences in prebiotic molecule production.

## Simulation Robustness

This project is designed to be robust and user-friendly:

- Automatically detects if AtChem2 is installed and generates simulated outputs if not
- All scripts in the `scripts/` directory are integrated into the workflow
- Comprehensive logging system for troubleshooting
- Provides visualizations at every step of the analysis

## Script Descriptions

- `run_simulation.sh` / `run_simulation.ps1`: Main scripts that run the entire simulation pipeline
- `process_geant4_output.py`: Processes GEANT4 output into AtChem2 inputs
- `generate_atchem2_input.py`: Creates chemical mechanism files for AtChem2
- `analyze_electron_trajectories.py`: Analyzes how magnetic fields affect electron motion
- `analyze_results.py`: Compares chemical evolution with/without magnetic fields
- `generate_simulated_output.py`: Creates realistic simulated outputs when AtChem2 is unavailable

## License

This project is released under the terms of the Unlicense. See LICENSE file for details.

## References

- Airapetian et al., 2016 - Cosmic ray driven prebiotic chemistry
- GEANT4 Documentation - https://geant4.web.cern.ch/
- AtChem2 - https://github.com/AtChem/AtChem2
