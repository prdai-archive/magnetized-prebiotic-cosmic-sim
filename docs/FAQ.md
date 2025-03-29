# Frequently Asked Questions (FAQ)

## General Questions

### Q: What is this simulation trying to model?

**A:** This simulation models the effect of Earth's magnetic field on cosmic ray-induced chemistry in the prebiotic atmosphere. It combines particle physics (GEANT4) and atmospheric chemistry (AtChem2) to investigate how magnetic fields might have influenced the formation of prebiotic molecules.

### Q: What scientific questions does this project address?

**A:** The primary questions include:

- How does Earth's magnetic field affect the spatial distribution of cosmic ray ionization?
- Does this redistribution of ionization enhance the production of prebiotic molecules?
- Which prebiotic molecules are most affected by the presence of a magnetic field?
- What magnetic field strengths are required for significant enhancement of prebiotic chemistry?

### Q: What are the key outputs of the simulation?

**A:** The simulation produces:

1. Energy deposition maps from cosmic rays (with and without magnetic field)
2. Time-evolution data for key atmospheric species concentrations
3. Production rates for prebiotic molecules
4. Comparative analysis showing the enhancement factor due to magnetic fields

## Technical Questions

### Q: The GEANT4 compilation is taking a very long time. Is this normal?

**A:** Yes, GEANT4 is a large and complex framework. Compilation typically takes 20-60 minutes depending on your system. You can speed it up using parallel compilation with `make -j$(nproc)`.

### Q: How much RAM do I need to run the simulation?

**A:** The minimum recommended RAM is 4GB, but 8GB or more is ideal for larger simulations. The GEANT4 simulation with 100,000+ events may require more memory.

### Q: Can I run this on Windows?

**A:** Yes, we provide a PowerShell script (`run_simulation.ps1`) for Windows users. However, you'll need to install GEANT4 and AtChem2 manually on Windows. The PowerShell script handles the rest of the workflow.

### Q: My simulation crashed with an "out of memory" error. What can I do?

**A:** Try reducing the number of events in the GEANT4 simulation using the `--events` parameter (e.g., `./run_simulation.sh --events 5000`).

### Q: How do I change the magnetic field strength?

**A:** You need to modify the magnetic field value in `geant4/src/DetectorConstruction.cc`. Find the line setting the magnetic field (usually includes something like `G4MagneticField`) and adjust the tesla value.

## Results Interpretation

### Q: How do I know if the magnetic field is having a significant effect?

**A:** Compare the final concentrations in the `results/nofield_output.csv` and `results/withfield_output.csv` files. You can also review the generated plots in the `analysis` directory which visually show the differences.

### Q: What should I look for in the output files?

**A:** Focus on:

1. Concentration differences between field/no-field simulations for HCN, NO, NO2, NH, and N2O
2. The time evolution plots showing how concentrations change over time
3. The summary.csv file which contains key metrics and enhancement factors

### Q: The magnetic field effect seems very small. Is this expected?

**A:** The magnitude of the effect depends on multiple factors including field strength, cosmic ray energy, and atmospheric composition. Typically, stronger effects are seen with stronger fields and at certain altitudes.

## Customization

### Q: How can I modify the atmospheric composition?

**A:** Edit the `geant4/src/DetectorConstruction.cc` file to change the gas mixture, and update the initial concentrations in the AtChem2 input files (`atchem2/*/input/initConcs.config`).

### Q: Can I change the primary particle energy?

**A:** Yes, use the `-e` flag when running the GEANT4 simulation directly, or modify the `run_simulation.mac` file. From the main script, you can pass the energy with `--proton-energy VALUE`.

### Q: How do I add new chemical species to track?

**A:** Add the species to the chemical mechanism in `atchem2/*/input/mechanism.fac` and then modify the `scripts/analyze_results.py` script to include your new species in the analysis.

## Troubleshooting

### Q: The simulation fails with "command not found" for cmake or make

**A:** Install the required build tools: `sudo apt install build-essential cmake` (Ubuntu/Debian) or similar for your distribution.

### Q: I'm getting "ROOT file not found" errors

**A:** Make sure the GEANT4 simulation completed successfully. Check the output in the terminal or check if the ROOT files exist in the `geant4/build` directory.

### Q: Python crashes with an "ImportError"

**A:** Install the missing Python packages using `pip install -r requirements.txt`.

### Q: AtChem2 fails to compile or run

**A:** Check that you have the correct version of Fortran installed (gfortran), and all dependencies specified in the AtChem2 documentation. Also verify that the input files are correctly formatted.
