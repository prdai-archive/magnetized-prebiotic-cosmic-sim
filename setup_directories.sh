#!/bin/bash
# Setup script to ensure all required directories exist before running the simulation

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &>/dev/null && pwd)"
GEANT4_DIR="$SCRIPT_DIR/geant4"
GEANT4_BUILD_DIR="$SCRIPT_DIR/geant4/build"
GEANT4_SRC_DIR="$SCRIPT_DIR/geant4/src"
GEANT4_INCLUDE_DIR="$SCRIPT_DIR/geant4/include"
SCRIPTS_DIR="$SCRIPT_DIR/scripts"
ATCHEM2_DIR="$SCRIPT_DIR/atchem2"
ATCHEM2_NOFIELD_DIR="$SCRIPT_DIR/atchem2/nofield"
ATCHEM2_WITHFIELD_DIR="$SCRIPT_DIR/atchem2/withfield"
ATCHEM2_NOFIELD_INPUT_DIR="$SCRIPT_DIR/atchem2/nofield/input"
ATCHEM2_WITHFIELD_INPUT_DIR="$SCRIPT_DIR/atchem2/withfield/input"
RESULTS_DIR="$SCRIPT_DIR/results"
ANALYSIS_DIR="$SCRIPT_DIR/analysis"
LOGS_DIR="$SCRIPT_DIR/logs"
DATA_DIR="$SCRIPT_DIR/data"
ELECTRON_ANALYSIS_DIR="$ANALYSIS_DIR/electron_trajectories"
ELECTRON_TIME_ANALYSIS_DIR="$ANALYSIS_DIR/electron_time_effects"

echo "Creating required directories for simulation..."

# Create directories if they don't exist
mkdir -p "$RESULTS_DIR"
mkdir -p "$ANALYSIS_DIR"
mkdir -p "$LOGS_DIR"
mkdir -p "$DATA_DIR"
mkdir -p "$ELECTRON_ANALYSIS_DIR"
mkdir -p "$ELECTRON_TIME_ANALYSIS_DIR"
mkdir -p "$GEANT4_BUILD_DIR"
mkdir -p "$GEANT4_SRC_DIR"
mkdir -p "$GEANT4_INCLUDE_DIR"
mkdir -p "$SCRIPTS_DIR"
mkdir -p "$ATCHEM2_NOFIELD_INPUT_DIR"
mkdir -p "$ATCHEM2_WITHFIELD_INPUT_DIR"

echo "Directory structure created successfully:"
echo "GEANT4 directory: $GEANT4_DIR"
echo "GEANT4 build directory: $GEANT4_BUILD_DIR"
echo "Results directory: $RESULTS_DIR"
echo "Analysis directory: $ANALYSIS_DIR"
echo "Logs directory: $LOGS_DIR"
echo "Data directory: $DATA_DIR"

echo "You may now need to copy the run_simulation.mac file to the appropriate location:"
echo "cp $SCRIPT_DIR/geant4/run_simulation.mac $GEANT4_BUILD_DIR/"

echo "Next steps:"
echo "1. Make sure GEANT4 is properly installed and configured"
echo "2. Run the setup_geant4.sh script to configure the GEANT4 environment"
echo "3. Build the GEANT4 simulation in the build directory"
echo "4. Then run the simulation with ./run_simulation.sh"

chmod +x "$SCRIPT_DIR/setup_directories.sh"
