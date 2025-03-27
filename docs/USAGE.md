# Detailed Usage Guide

This document provides detailed instructions for running the magnetized prebiotic cosmic ray simulation.

## Prerequisites

Before running the simulation, ensure that you have the following software installed:

1. **GEANT4**: Version 11.0 or higher with the following components:

   - Data libraries
   - UI components
   - Visualization modules

   Installation guide: https://geant4.web.cern.ch/support/getting_started

2. **AtChem2**: Follow installation instructions at https://github.com/AtChem/AtChem2

3. **Python 3.7+** with the following packages:

   - numpy
   - pandas
   - matplotlib
   - scipy
   - uproot (for reading ROOT files)

   Install with: `pip install numpy pandas matplotlib scipy uproot`

## Step-by-Step Usage

### 1. Building the GEANT4 Simulation

```bash
mkdir -p geant4/build
cd geant4/build
cmake ..
make -j4
cd ../..
```

### 2. Running the Complete Pipeline

The easiest way to run the entire simulation is using the provided script:

```bash
chmod +x run_simulation.sh
./run_simulation.sh
```

This will:

1. Build and run the GEANT4 simulations (with and without magnetic field)
2. Process the GEANT4 output
3. Generate AtChem2 input files
4. Run the AtChem2 simulations
5. Analyze the results

### 3. Running Components Individually

#### GEANT4 Simulation

Run the cosmic ray simulation without a magnetic field:

```bash
cd geant4/build
./prebioticCosmic -e 100 run_simulation.mac
```

Run the simulation with a magnetic field:

```bash
cd geant4/build
./prebioticCosmic -e 100 -m run_simulation.mac
```

Additional options:

- `-e VALUE`: Set primary proton energy in MeV
- `-ui`: Start in interactive UI mode
- `-h`: Display help information

#### Processing GEANT4 Output

Process the no-field simulation results:

```bash
python scripts/process_geant4_output.py \
  --input results/prebioticCosmic_nofield.root \
  --output atchem2/nofield/photolysis.config \
  --flux 1e6 \
  --plot
```

Process the with-field simulation results:

```bash
python scripts/process_geant4_output.py \
  --input results/prebioticCosmic_field.root \
  --output atchem2/withfield/photolysis.config \
  --flux 1e6 \
  --plot
```

#### Generating AtChem2 Input Files

Generate input files for the no-field case:

```bash
python scripts/generate_atchem2_input.py --output-dir atchem2/nofield
```

Generate input files for the with-field case:

```bash
python scripts/generate_atchem2_input.py --output-dir atchem2/withfield
```

#### Running AtChem2

Run the no-field chemistry simulation:

```bash
cd atchem2/nofield
atchem2
cd ../..
```

Run the with-field chemistry simulation:

```bash
cd atchem2/withfield
atchem2
cd ../..
```

#### Analyzing Results

Compare the two simulations and generate plots:

```bash
python scripts/analyze_results.py \
  --nofield atchem2/nofield/output.csv \
  --withfield atchem2/withfield/output.csv \
  --output-dir analysis
```

## Output Files

The simulation generates the following output files:

### GEANT4 Output:

- `results/prebioticCosmic_nofield.root`: No-field simulation data
- `results/prebioticCosmic_field.root`: With-field simulation data
- `ionization_analysis.png`: Visualization of ionization events

### AtChem2 Output:

- `atchem2/nofield/output.csv`: Time series data from no-field chemistry
- `atchem2/withfield/output.csv`: Time series data from with-field chemistry

### Analysis Output:

- `analysis/summary.csv`: Tabular comparison of results
- `analysis/summary.txt`: Text summary of findings
- `analysis/HCN_evolution.png`: Time evolution of HCN concentration
- `analysis/N2O_evolution.png`: Time evolution of N2O concentration
- `analysis/final_concentrations.png`: Bar chart of final concentrations

## Customization

### Modifying the Atmospheric Composition

To change the atmospheric composition, edit the `DetectorConstruction.cc` file:

```cpp
// In DetectorConstruction::DefineMaterials()
fEarlyAtmo->AddMaterial(fN2, 0.80);  // 80% Nitrogen
fEarlyAtmo->AddMaterial(fCO2, 0.15); // 15% Carbon Dioxide
fEarlyAtmo->AddMaterial(fCH4, 0.05); // 5% Methane
```

### Changing the Magnetic Field Strength

To modify the magnetic field strength, edit the `DetectorConstruction.cc` file:

```cpp
// In DetectorConstruction constructor
fMagFieldStrength(10.0 * microtesla)
```

### Modifying the Chemical Mechanism

The chemical reaction mechanism can be customized by editing the `generate_atchem2_input.py` script, specifically the `generate_mechanism_file` function.

### Changing Simulation Parameters

Various simulation parameters can be adjusted:

- **Primary proton energy**: Use the `-e` command line option
- **Number of events**: Modify the `/run/beamOn` value in `run_simulation.mac`
- **Proton flux**: Use the `--proton-flux` option in `process_geant4_output.py`
- **Chemical simulation duration**: Edit the `TEND` parameter in `generate_atchem2_input.py`
