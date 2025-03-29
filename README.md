# Magnetized Prebiotic Cosmic Simulation

This project simulates cosmic ray interactions with a prebiotic atmosphere under the influence of a magnetic field, followed by modeling of the resulting atmospheric chemistry to investigate the production of prebiotic molecules.

## Overview

The project aims to investigate how early Earth's magnetic field may have affected the production of prebiotic molecules by cosmic rays. It combines physics-based Monte Carlo simulation (GEANT4) with atmospheric chemistry modeling (AtChem2) to quantify the effects of magnetic fields on prebiotic molecule production.

Key research questions:

- How does a planetary magnetic field affect the spatial distribution of cosmic ray energy deposition?
- Does this altered energy distribution affect the production rates of key prebiotic molecules like HCN and N₂O?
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
├── atchem2/              # AtChem2 chemical simulations
│   ├── nofield/          # No-field case configuration and results
│   └── withfield/        # With-field case configuration and results
├── results/              # Raw simulation output
├── analysis/             # Analysis results and figures
├── docs/                 # Comprehensive documentation
│   ├── GEANT4_INSTALL.md # GEANT4 installation guide
│   ├── GEANT4_QUICKSTART.md # Quick guide for GEANT4
│   └── USAGE.md          # Detailed usage instructions
├── logs/                 # Simulation logs directory
└── archive/              # Original planning documents and reference materials
```

## Requirements

- GEANT4 (v11.0 or higher)
- Python 3.7+
- AtChem2
- Python packages: numpy, pandas, matplotlib, scipy, uproot (for reading ROOT files)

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
4. Run the AtChem2 chemistry simulations
5. Analyze the results and generate comparison plots

### 4. View Results

After running the simulation, view the analysis results in the `analysis/` directory:

- Summary data: `analysis/summary.csv` and `analysis/summary.txt`
- Evolution plots: `analysis/*.png` showing time evolution of key species
- Energy deposition visualization: `ionization_analysis.png`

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
- `--no-deps-check`: Skip dependency checking and installation

## Detailed Documentation

For more detailed instructions, see:

- [USAGE.md](docs/USAGE.md): Comprehensive instructions for running the simulation
- [GEANT4_QUICKSTART.md](docs/GEANT4_QUICKSTART.md): Brief guide for GEANT4 simulation
- Original simulation plans in the [archive/](archive/) directory

## Methodology

1. **GEANT4 Simulation**: Models cosmic ray protons interacting with a prebiotic atmosphere (N₂-CO₂-CH₄) with and without a magnetic field, tracking energy deposition and ionization events.
2. **Chemical Processing**: Converts ionization rates into AtChem2 photolysis rates to model radical production.
3. **AtChem2 Simulation**: Models the atmospheric chemistry using a chemical mechanism focused on prebiotic molecule production pathways.
4. **Analysis**: Compares the two cases (with and without magnetic field) to quantify differences in prebiotic molecule production.

## Script Descriptions

- `run_simulation.sh`: Main script that runs the entire simulation pipeline
- `install_geant4.sh`: Script to install GEANT4 and its dependencies
- `configure_geant4_project.sh`: Configures the GEANT4 project settings
- `setup_geant4.sh`: Sets up the GEANT4 environment variables
- `check_geant4.sh`: Checks if GEANT4 is properly installed and configured

## License

This project is released under the terms of the Unlicense. See LICENSE file for details.

## References

- Airapetian et al., 2016 - Cosmic ray driven prebiotic chemistry
- GEANT4 Documentation - https://geant4.web.cern.ch/
- AtChem2 - https://github.com/AtChem/AtChem2
