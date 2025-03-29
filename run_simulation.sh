#!/bin/bash
# Script to run the full cosmic ray - prebiotic chemistry simulation pipeline

# Define color codes
RED="\033[0;31m"
GREEN="\033[0;32m"
YELLOW="\033[0;33m"
BLUE="\033[0;34m"
NC="\033[0m" # No Color

# Define directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GEANT4_DIR="${SCRIPT_DIR}/geant4"
SCRIPTS_DIR="${SCRIPT_DIR}/scripts"
ATCHEM2_DIR="${SCRIPT_DIR}/atchem2"
RESULTS_DIR="${SCRIPT_DIR}/results"
ANALYSIS_DIR="${SCRIPT_DIR}/analysis"
LOGS_DIR="${SCRIPT_DIR}/logs"
ELECTRON_ANALYSIS_DIR="${SCRIPT_DIR}/analysis/electron_trajectories"

# Create logs directory if it doesn't exist
mkdir -p "${LOGS_DIR}"
mkdir -p "${RESULTS_DIR}"
mkdir -p "${ANALYSIS_DIR}"
mkdir -p "${ELECTRON_ANALYSIS_DIR}"

# Define timestamp for log files
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
MAIN_LOG="${LOGS_DIR}/run_simulation_${TIMESTAMP}.log"
GEANT4_LOG="${LOGS_DIR}/geant4_${TIMESTAMP}.log"
ATCHEM2_NOFIELD_LOG="${LOGS_DIR}/atchem2_nofield_${TIMESTAMP}.log"
ATCHEM2_WITHFIELD_LOG="${LOGS_DIR}/atchem2_withfield_${TIMESTAMP}.log"
ANALYSIS_LOG="${LOGS_DIR}/analysis_${TIMESTAMP}.log"
ELECTRON_ANALYSIS_LOG="${LOGS_DIR}/electron_analysis_${TIMESTAMP}.log"

# Logging function
log() {
    local log_level=$1
    local message=$2
    local timestamp=$(date +"%Y-%m-%dT%H:%M:%S%z")
    echo -e "[$timestamp] [$log_level] $message" | tee -a "${MAIN_LOG}"
}

# Function to show help message
show_help() {
    echo "Usage: $0 [options]"
    echo "Options:"
    echo "  --no-geant4           Skip GEANT4 simulation"
    echo "  --no-atchem2          Skip AtChem2 simulation"
    echo "  --proton-flux VALUE   Set proton flux (default: 1e6 protons/cm²/s)"
    echo "  --events VALUE        Set number of events (default: 10000)"
    echo "  --no-deps-check       Skip dependency checking"
    echo "  --simulation-days VALUE  Set number of days to simulate in AtChem2 (default: 20)"
    echo "  --force-simulated     Force the use of simulated AtChem2 output"
    echo "  --skip-electron-analysis Skip the electron trajectory analysis"
    echo "  --help                Show this help message"
    exit 0
}

# Setup Python dependencies
setup_python_deps() {
    log "INFO" "Setting up Python dependencies..."
    if ! command -v python3 &>/dev/null; then
        log "ERROR" "Python 3 is required but not installed."
        exit 1
    fi

    # Check if required packages are installed
    python3 -c "import sys; packages = ['numpy', 'matplotlib', 'pandas', 'seaborn', 'uproot', 'awkward']; missing = [p for p in packages if p not in sys.modules and __import__(p, fromlist=['']) is None]; sys.exit(1 if missing else 0)" 2>/dev/null

    if [ $? -ne 0 ]; then
        log "INFO" "Installing required Python packages..."
        pip install numpy matplotlib pandas seaborn uproot awkward | tee -a "${MAIN_LOG}"
    else
        log "INFO" "Required Python packages already installed."
    fi

    log "INFO" "Python dependencies setup complete."
    return 0
}

# Function to check GEANT4 setup
check_geant4() {
    log "INFO" "Checking GEANT4 setup..."
    # Create build directory if it doesn't exist
    mkdir -p "${GEANT4_DIR}/build"

    # Check if binary exists
    if [ ! -f "${GEANT4_DIR}/build/prebioticCosmic" ]; then
        log "INFO" "GEANT4 simulation binary not found. Building..."
        # Navigate to build directory and run cmake
        cd "${GEANT4_DIR}/build"
        cmake .. | tee -a "${GEANT4_LOG}"
        make -j$(nproc) | tee -a "${GEANT4_LOG}"

        if [ ! -f "${GEANT4_DIR}/build/prebioticCosmic" ]; then
            log "ERROR" "Failed to build GEANT4 simulation."
            return 1
        fi
        log "INFO" "GEANT4 simulation built successfully."
    else
        log "INFO" "GEANT4 simulation binary found."
    fi

    return 0
}

# Function to check AtChem2 setup
check_atchem2() {
    log "INFO" "Checking AtChem2 setup..."
    # Create AtChem2 directories
    mkdir -p $ATCHEM2_DIR/nofield/input
    mkdir -p $ATCHEM2_DIR/withfield/input
    log "INFO" "AtChem2 directories ready."
    return 0
}

# Parse arguments
RUN_GEANT4=true
RUN_ATCHEM2=true
CHECK_DEPS=true
PROTON_FLUX=1000000 # 1e6 protons/cm²/s
NUM_EVENTS=10000
SIMULATION_DAYS=20
FORCE_SIMULATED=false
SKIP_ELECTRON_ANALYSIS=false

while [[ $# -gt 0 ]]; do
    case $1 in
    --no-geant4)
        RUN_GEANT4=false
        shift
        ;;
    --no-atchem2)
        RUN_ATCHEM2=false
        shift
        ;;
    --proton-flux)
        PROTON_FLUX=$2
        shift 2
        ;;
    --events)
        NUM_EVENTS=$2
        shift 2
        ;;
    --simulation-days)
        SIMULATION_DAYS=$2
        shift 2
        ;;
    --no-deps-check)
        CHECK_DEPS=false
        shift
        ;;
    --force-simulated)
        FORCE_SIMULATED=true
        shift
        ;;
    --skip-electron-analysis)
        SKIP_ELECTRON_ANALYSIS=true
        shift
        ;;
    --help)
        show_help
        ;;
    *)
        log "ERROR" "Unknown option: $1"
        show_help
        ;;
    esac
done

# Check and setup dependencies if needed
if [ "$CHECK_DEPS" = true ]; then
    setup_python_deps

    if [ "$RUN_GEANT4" = true ]; then
        check_geant4 || {
            log "ERROR" "Failed to set up GEANT4. Try using --no-geant4 to skip GEANT4 simulation."
            exit 1
        }
    fi

    if [ "$RUN_ATCHEM2" = true ]; then
        check_atchem2 || {
            log "ERROR" "Failed to set up AtChem2 directories."
            exit 1
        }
    fi
fi

# Start actual simulation
log "INFO" "Starting simulation with proton flux: ${PROTON_FLUX}, events: ${NUM_EVENTS}, simulation days: ${SIMULATION_DAYS}"

# Step 1: Run GEANT4 simulations if enabled
if [ "$RUN_GEANT4" = true ]; then
    log "INFO" "Running GEANT4 simulations..."

    # No-field simulation
    log "INFO" "Running no-field simulation..."
    cd "${GEANT4_DIR}/build"
    ./prebioticCosmic --no-field --events ${NUM_EVENTS} | tee -a "${GEANT4_LOG}"

    # With-field simulation
    log "INFO" "Running with-field simulation..."
    ./prebioticCosmic --with-field --events ${NUM_EVENTS} | tee -a "${GEANT4_LOG}"

    # Copy results if they exist
    if [ -f "prebioticCosmic_nofield.root" ]; then
        cp prebioticCosmic_nofield.root "${RESULTS_DIR}/"
    fi

    if [ -f "prebioticCosmic_field.root" ]; then
        cp prebioticCosmic_field.root "${RESULTS_DIR}/"
    fi

    cd "${SCRIPT_DIR}"
    log "INFO" "GEANT4 simulations completed."
else
    log "INFO" "Skipping GEANT4 simulations."
fi

# Step 2: Process GEANT4 output if AtChem2 is enabled
if [ "$RUN_ATCHEM2" = true ]; then
    log "INFO" "Processing GEANT4 output for AtChem2..."

    # Process no-field output
    log "INFO" "Processing no-field simulation output..."
    python ${SCRIPTS_DIR}/process_geant4_output.py \
        --input ${RESULTS_DIR}/prebioticCosmic_nofield.root \
        --output ${ATCHEM2_DIR}/nofield/input/photolysis.config \
        --flux ${PROTON_FLUX} \
        --plot \
        --output-dir ${RESULTS_DIR} | tee -a "${GEANT4_LOG}"

    # Make sure there's also a copy in the main directory
    cp ${ATCHEM2_DIR}/nofield/input/photolysis.config ${ATCHEM2_DIR}/nofield/ 2>/dev/null

    # Process with-field output
    log "INFO" "Processing with-field simulation output..."
    python ${SCRIPTS_DIR}/process_geant4_output.py \
        --input ${RESULTS_DIR}/prebioticCosmic_field.root \
        --output ${ATCHEM2_DIR}/withfield/input/photolysis.config \
        --flux ${PROTON_FLUX} \
        --plot \
        --output-dir ${RESULTS_DIR} | tee -a "${GEANT4_LOG}"

    # Make sure there's also a copy in the main directory
    cp ${ATCHEM2_DIR}/withfield/input/photolysis.config ${ATCHEM2_DIR}/withfield/ 2>/dev/null

    # Step 3: Generate AtChem2 input files
    log "INFO" "Generating AtChem2 input files..."

    # Generate input files for no-field case
    python ${SCRIPTS_DIR}/generate_atchem2_input.py \
        --output-dir ${ATCHEM2_DIR}/nofield | tee -a "${ATCHEM2_NOFIELD_LOG}"

    # Generate input files for with-field case
    python ${SCRIPTS_DIR}/generate_atchem2_input.py \
        --output-dir ${ATCHEM2_DIR}/withfield | tee -a "${ATCHEM2_WITHFIELD_LOG}"

    log "INFO" "AtChem2 input files generated."

    # Step 4: Run AtChem2 simulations or generate simulated outputs
    log "INFO" "Running AtChem2 simulations..."

    # Check if we should use real AtChem2 or simulated outputs
    USE_SIMULATED=false

    if [ "$FORCE_SIMULATED" = true ]; then
        USE_SIMULATED=true
        log "INFO" "Forced use of simulated AtChem2 output."
    else
        # Check if AtChem2 executable exists
        if command -v atchem2 &>/dev/null || [ -f "${ATCHEM2_DIR}/bin/atchem2" ] || [ -f "${ATCHEM2_DIR}/atchem2" ]; then
            USE_SIMULATED=false
            log "INFO" "AtChem2 executable found. Using real AtChem2."
        else
            USE_SIMULATED=true
            log "INFO" "AtChem2 executable not found. Using simulated output."
        fi
    fi

    if [ "$USE_SIMULATED" = true ]; then
        # Generate simulated AtChem2 outputs
        log "INFO" "Generating simulated AtChem2 outputs for demonstration..."
        python ${SCRIPTS_DIR}/generate_simulated_output.py \
            --nofield ${ATCHEM2_DIR}/nofield \
            --withfield ${ATCHEM2_DIR}/withfield \
            --output-dir ${RESULTS_DIR} \
            --days ${SIMULATION_DAYS} | tee -a "${ATCHEM2_NOFIELD_LOG}" "${ATCHEM2_WITHFIELD_LOG}"

        # Copy the simulated outputs to the AtChem2 directories
        cp ${RESULTS_DIR}/nofield_output.csv ${ATCHEM2_DIR}/nofield/output.csv
        cp ${RESULTS_DIR}/withfield_output.csv ${ATCHEM2_DIR}/withfield/output.csv

        log "INFO" "Simulated AtChem2 output generated."
    else
        # Run real AtChem2 simulations
        # Run no-field case
        log "INFO" "Running no-field AtChem2 simulation..."
        cd ${ATCHEM2_DIR}/nofield

        if [ -f "${ATCHEM2_DIR}/bin/atchem2" ]; then
            ${ATCHEM2_DIR}/bin/atchem2 | tee -a "${ATCHEM2_NOFIELD_LOG}"
        elif [ -f "${ATCHEM2_DIR}/atchem2" ]; then
            ${ATCHEM2_DIR}/atchem2 | tee -a "${ATCHEM2_NOFIELD_LOG}"
        else
            atchem2 | tee -a "${ATCHEM2_NOFIELD_LOG}"
        fi

        cd ${SCRIPT_DIR}

        # Run with-field case
        log "INFO" "Running with-field AtChem2 simulation..."
        cd ${ATCHEM2_DIR}/withfield

        if [ -f "${ATCHEM2_DIR}/bin/atchem2" ]; then
            ${ATCHEM2_DIR}/bin/atchem2 | tee -a "${ATCHEM2_WITHFIELD_LOG}"
        elif [ -f "${ATCHEM2_DIR}/atchem2" ]; then
            ${ATCHEM2_DIR}/atchem2 | tee -a "${ATCHEM2_WITHFIELD_LOG}"
        else
            atchem2 | tee -a "${ATCHEM2_WITHFIELD_LOG}"
        fi

        cd ${SCRIPT_DIR}

        # If real outputs weren't generated, use simulated ones
        if [ ! -f "${ATCHEM2_DIR}/nofield/output.csv" ] || [ ! -f "${ATCHEM2_DIR}/withfield/output.csv" ]; then
            log "WARNING" "Real AtChem2 output files not generated. Falling back to simulated outputs."
            python ${SCRIPTS_DIR}/generate_simulated_output.py \
                --nofield ${ATCHEM2_DIR}/nofield \
                --withfield ${ATCHEM2_DIR}/withfield \
                --output-dir ${RESULTS_DIR} \
                --days ${SIMULATION_DAYS} | tee -a "${ATCHEM2_NOFIELD_LOG}" "${ATCHEM2_WITHFIELD_LOG}"

            # Copy the simulated outputs to the AtChem2 directories
            cp ${RESULTS_DIR}/nofield_output.csv ${ATCHEM2_DIR}/nofield/output.csv
            cp ${RESULTS_DIR}/withfield_output.csv ${ATCHEM2_DIR}/withfield/output.csv

            log "INFO" "Simulated AtChem2 output generated."
        else
            # Copy real outputs to results directory
            cp ${ATCHEM2_DIR}/nofield/output.csv ${RESULTS_DIR}/nofield_output.csv
            cp ${ATCHEM2_DIR}/withfield/output.csv ${RESULTS_DIR}/withfield_output.csv
        fi
    fi

    log "INFO" "AtChem2 simulations completed."

    # Step 5: Run electron trajectory analysis if not skipped
    if [ "$SKIP_ELECTRON_ANALYSIS" = false ] && [ -f "${RESULTS_DIR}/prebioticCosmic_nofield.root" ] && [ -f "${RESULTS_DIR}/prebioticCosmic_field.root" ]; then
        log "INFO" "Running electron trajectory analysis..."

        python ${SCRIPTS_DIR}/analyze_electron_trajectories.py \
            --nofield-electron ${RESULTS_DIR}/prebioticCosmic_nofield.root \
            --withfield-electron ${RESULTS_DIR}/prebioticCosmic_field.root \
            --nofield-ion ${RESULTS_DIR}/prebioticCosmic_nofield.root \
            --withfield-ion ${RESULTS_DIR}/prebioticCosmic_field.root \
            --output-dir ${ELECTRON_ANALYSIS_DIR} | tee -a "${ELECTRON_ANALYSIS_LOG}"

        log "INFO" "Electron trajectory analysis completed."
    elif [ "$SKIP_ELECTRON_ANALYSIS" = true ]; then
        log "INFO" "Skipping electron trajectory analysis."
    else
        log "WARNING" "Skipping electron trajectory analysis because GEANT4 output files not found."
    fi

    # Step 6: Analyze chemical results
    log "INFO" "Analyzing AtChem2 results..."

    # Check if output files exist
    if [ -f "${ATCHEM2_DIR}/nofield/output.csv" ] && [ -f "${ATCHEM2_DIR}/withfield/output.csv" ]; then
        python ${SCRIPTS_DIR}/analyze_results.py \
            --nofield ${ATCHEM2_DIR}/nofield/output.csv \
            --withfield ${ATCHEM2_DIR}/withfield/output.csv \
            --output-dir ${ANALYSIS_DIR} | tee -a "${ANALYSIS_LOG}"

        log "INFO" "AtChem2 results analysis completed."
    else
        log "ERROR" "AtChem2 output files not found. Analysis failed."
        exit 1
    fi
else
    log "INFO" "Skipping AtChem2 simulations and analysis."
fi

log "INFO" "Simulation completed! Logs are available in ${LOGS_DIR}"
log "INFO" "Results are available in ${RESULTS_DIR} and ${ANALYSIS_DIR}"
if [ "$SKIP_ELECTRON_ANALYSIS" = false ]; then
    log "INFO" "Electron trajectory analysis results are available in ${ELECTRON_ANALYSIS_DIR}"
fi

exit 0
