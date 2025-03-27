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
│   ├── nofield/          # No-field case
│   └── withfield/        # With-field case
├── results/              # Raw simulation output
├── analysis/             # Analysis results and figures
└── docs/                 # Documentation
```

## Requirements

- GEANT4 (v11.0 or higher)
- Python 3.7+
- AtChem2
- Python packages: numpy, pandas, matplotlib, scipy, uproot (for reading ROOT files)

## Building and Running

### Building GEANT4 Simulation

```bash
mkdir -p geant4/build
cd geant4/build
cmake ..
make -j4
```

### Running the Full Pipeline

The entire simulation pipeline can be run using the provided shell script:

```bash
chmod +x run_simulation.sh
./run_simulation.sh
```

Options:

- `--no-geant4`: Skip GEANT4 simulation and use existing data
- `--no-atchem2`: Skip AtChem2 simulation and use existing data
- `--proton-flux N`: Set incident proton flux to N protons/cm²/s (default: 1e6)
- `--events N`: Set number of GEANT4 events (default: 10000)

### Running Components Individually

#### GEANT4 Simulation

```bash
cd geant4/build
./prebioticCosmic -e 100 run_simulation.mac        # No magnetic field
./prebioticCosmic -e 100 -m run_simulation.mac     # With magnetic field
```

#### Processing GEANT4 Output

```bash
python scripts/process_geant4_output.py --input results/prebioticCosmic_nofield.root --output atchem2/nofield/photolysis.config --flux 1e6 --plot
```

#### Generating AtChem2 Input

```bash
python scripts/generate_atchem2_input.py --output-dir atchem2/nofield
```

#### Analyzing Results

```bash
python scripts/analyze_results.py --nofield atchem2/nofield/output.csv --withfield atchem2/withfield/output.csv --output-dir analysis
```

## Methodology

1. **GEANT4 Simulation**: Models cosmic ray protons interacting with a prebiotic atmosphere (N₂-CO₂-CH₄) with and without a magnetic field, tracking energy deposition and ionization events.

2. **Chemical Processing**: Converts ionization rates into AtChem2 photolysis rates to model radical production.

3. **AtChem2 Simulation**: Models the atmospheric chemistry using a chemical mechanism focused on prebiotic molecule production pathways.

4. **Analysis**: Compares the two cases (with and without magnetic field) to quantify differences in prebiotic molecule production.

## License

This project is released under the terms of the Unlicense. See LICENSE file for details.

## References

- Airapetian et al., 2016 - Cosmic ray driven prebiotic chemistry
- GEANT4 Documentation - https://geant4.web.cern.ch/
- AtChem2 - https://github.com/AtChem/AtChem2
