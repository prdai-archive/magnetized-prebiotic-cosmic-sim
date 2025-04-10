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

#### On Linux/macOS:

```bash
chmod +x run_simulation.sh
./run_simulation.sh
```

#### On Windows:

```powershell
.\run_simulation.ps1
```

This will:

1. Build and run the GEANT4 simulations (with and without magnetic field)
2. Process the GEANT4 output
3. Generate AtChem2 input files
4. Run the AtChem2 simulations
5. Analyze the results

### 3. Configuration Options

The simulation can be customized using command-line options:

#### On Linux/macOS:

```bash
./run_simulation.sh --proton-flux 1e7 --events 50000
```

#### On Windows:

```powershell
.\run_simulation.ps1 -ProtonFlux 1e7 -Events 50000
```

Available options:

- `--no-geant4` / `-NoGeant4`: Skip GEANT4 simulation and use existing data
- `--no-atchem2` / `-NoAtChem2`: Skip AtChem2 simulation and use existing data
- `--proton-flux VALUE` / `-ProtonFlux VALUE`: Set incident proton flux to VALUE protons/cm²/s (default: 1e6)
- `--events VALUE` / `-Events VALUE`: Set number of GEANT4 events (default: 10000)
- `--no-deps-check` / `-NoDepsCheck`: Skip dependency checking and installation
- `--geant4-dir DIR`: Set path to GEANT4 installation directory (Linux/macOS only)
- `--help` / `-Help`: Display help information

### 4. Running Components Individually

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
  --output atchem2/nofield/input/photolysis.config \
  --flux 1e6 \
  --plot
```

Process the with-field simulation results:

```bash
python scripts/process_geant4_output.py \
  --input results/prebioticCosmic_field.root \
  --output atchem2/withfield/input/photolysis.config \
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

## Advanced Usage

### Batch Processing

For batch simulations with varying parameters, you can use a shell script:

```bash
#!/bin/bash
FLUXES=(1e4 1e5 1e6 1e7)
EVENTS=(1000 10000)

for flux in "${FLUXES[@]}"; do
  for events in "${EVENTS[@]}"; do
    echo "Running simulation with flux=$flux, events=$events"
    ./run_simulation.sh --proton-flux $flux --events $events
    # Rename output directories to avoid overwriting
    mv analysis analysis_flux${flux}_events${events}
  done
done
```

### Visualizing GEANT4 Geometry

To visualize the simulation geometry:

1. Edit the `geant4/init_vis.mac` file to adjust visualization parameters
2. Run GEANT4 in UI mode:
   ```bash
   cd geant4/build
   ./prebioticCosmic -ui
   ```
3. In the GEANT4 UI, enter:
   ```
   /control/execute ../init_vis.mac
   ```

### Using Custom ROOT Analysis

To perform custom analysis of the ROOT files:

```python
import uproot
import numpy as np
import matplotlib.pyplot as plt

# Open ROOT file
file = uproot.open("results/prebioticCosmic_field.root")

# Access event data
events = file["events"]
ionization = events["ionization"].array()

# Plot ionization distribution
plt.hist(ionization.flatten(), bins=100)
plt.xlabel("Energy Deposition (eV)")
plt.ylabel("Count")
plt.savefig("custom_ionization_analysis.png")
```

## Troubleshooting

### GEANT4 Build Issues

#### Missing GEANT4 Configuration

Error: `Could NOT find Geant4 (missing: Geant4_DIR)`

Solution: Source the GEANT4 environment:

```bash
source /path/to/geant4/bin/geant4.sh
```

#### Missing X11

Error: `CMake Error at path/to/UseGeant4.cmake:xxx: X11 not found`

Solution: Install X11 development packages:

```bash
# Ubuntu/Debian
sudo apt-get install libx11-dev

# Red Hat/Fedora
sudo dnf install libX11-devel
```

### AtChem2 Runtime Errors

#### Missing Photolysis Rates

Error: `Error reading photolysis.config file`

Solution: Ensure the GEANT4 processing step completed and check that the photolysis.config file exists:

```bash
ls -l atchem2/nofield/input/photolysis.config
ls -l atchem2/withfield/input/photolysis.config
```

#### Missing FORTRAN Compiler

Error: `No FORTRAN compiler found`

Solution: Install gfortran:

```bash
# Ubuntu/Debian
sudo apt-get install gfortran

# Red Hat/Fedora
sudo dnf install gcc-gfortran
```

### Python Script Issues

#### Missing Python Modules

Error: `ModuleNotFoundError: No module named 'uproot'`

Solution: Install missing packages:

```bash
pip install uproot numpy pandas matplotlib scipy
```

## Performance Tips

1. **Increase CPU cores**: Use `-j<N>` with `make` where N is the number of cores
2. **Reduce number of events**: For testing, use fewer events (e.g., 1000)
3. **Skip redundant simulations**: Use `--no-geant4` when testing AtChem2 changes
4. **Optimize GEANT4 physics processes**: Edit `PhysicsList.cc` to remove unnecessary processes
5. **Use binary output**: For large datasets, consider modifying the output to use binary formats

## References

1. GEANT4 User Documentation: [https://geant4-userdoc.web.cern.ch/](https://geant4-userdoc.web.cern.ch/)
2. AtChem2 Documentation: [https://github.com/AtChem/AtChem2/wiki](https://github.com/AtChem/AtChem2/wiki)
3. Original simulation methodology: Airapetian et al., 2016 - "Prebiotic chemistry and atmospheric warming of early Earth by an active young Sun"
4. ROOT Data Analysis Framework: [https://root.cern/](https://root.cern/)
