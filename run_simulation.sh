#!/bin/bash
# Script to run the full cosmic ray - prebiotic chemistry simulation pipeline

# Configuration
GEANT4_DIR="geant4"
ATCHEM2_DIR="atchem2"
SCRIPTS_DIR="scripts"
RESULTS_DIR="results"
ANALYSIS_DIR="analysis"
REQUIREMENTS_FILE="requirements.txt"
VENV_DIR=".venv"

# ANSI color codes for better readability
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Make sure directories exist
mkdir -p $RESULTS_DIR
mkdir -p $ANALYSIS_DIR
mkdir -p $ATCHEM2_DIR

# Function to display help message
show_help() {
    echo "Usage: $0 [options]"
    echo
    echo "Options:"
    echo "  --no-geant4       Skip GEANT4 simulation and use existing data"
    echo "  --no-atchem2      Skip AtChem2 simulation and use existing data"
    echo "  --proton-flux N   Set incident proton flux to N protons/cm²/s (default: 1e6)"
    echo "  --events N        Set number of GEANT4 events to N (default: 10000)"
    echo "  --no-deps-check   Skip dependency checking and installation"
    echo "  --geant4-dir DIR  Set path to Geant4 installation directory"
    echo "                    (e.g., ~/Geant4/geant4-v11.2.1-install)"
    echo "  --help            Show this help message"
    exit 1
}

# Function to check and install Python dependencies
setup_python_deps() {
    echo -e "${BLUE}Setting up Python dependencies...${NC}"

    # Create requirements.txt if it doesn't exist
    if [ ! -f "$REQUIREMENTS_FILE" ]; then
        echo "# Python dependencies for magnetized-prebiotic-cosmic-sim" >$REQUIREMENTS_FILE
        echo "numpy>=1.20.0" >>$REQUIREMENTS_FILE
        echo "matplotlib>=3.4.0" >>$REQUIREMENTS_FILE
        echo "uproot>=4.0.0" >>$REQUIREMENTS_FILE
        echo "pandas>=1.3.0" >>$REQUIREMENTS_FILE
        echo "scipy>=1.7.0" >>$REQUIREMENTS_FILE
        echo -e "${YELLOW}Created $REQUIREMENTS_FILE with default dependencies${NC}"
    fi

    # Check if we should use a virtual environment
    if [ -z "$VIRTUAL_ENV" ]; then
        # No active virtual environment, let's create one
        if [ ! -d "$VENV_DIR" ]; then
            echo -e "${YELLOW}Creating Python virtual environment in $VENV_DIR...${NC}"
            python3 -m venv $VENV_DIR || {
                echo -e "${RED}Failed to create virtual environment. Installing python3-venv...${NC}"
                sudo apt-get update && sudo apt-get install -y python3-venv || {
                    echo -e "${RED}Failed to install python3-venv. Please install manually.${NC}"
                    exit 1
                }
                python3 -m venv $VENV_DIR || {
                    echo -e "${RED}Still failed to create virtual environment.${NC}"
                    exit 1
                }
            }
        fi

        # Activate the virtual environment
        echo -e "${BLUE}Activating virtual environment...${NC}"
        source $VENV_DIR/bin/activate || {
            echo -e "${RED}Failed to activate virtual environment.${NC}"
            exit 1
        }

        # Flag to deactivate when done
        SHOULD_DEACTIVATE=true
    else
        echo -e "${BLUE}Using active virtual environment: $VIRTUAL_ENV${NC}"
        SHOULD_DEACTIVATE=false
    fi

    # Install required packages
    echo -e "${BLUE}Installing Python dependencies from $REQUIREMENTS_FILE...${NC}"
    pip install --upgrade pip
    pip install -r $REQUIREMENTS_FILE || {
        echo -e "${RED}Failed to install Python dependencies.${NC}"
        if [ "$SHOULD_DEACTIVATE" = true ]; then
            deactivate
        fi
        exit 1
    }

    echo -e "${GREEN}Python dependencies setup complete.${NC}"
}

# Function to check GEANT4 installation
check_geant4() {
    echo -e "${BLUE}Checking GEANT4 installation...${NC}"

    # Check if user provided a GEANT4 installation directory
    if [ -n "$GEANT4_INSTALL_DIR" ]; then
        if [ -f "$GEANT4_INSTALL_DIR/bin/geant4.sh" ]; then
            echo -e "${GREEN}Using provided Geant4 installation at $GEANT4_INSTALL_DIR${NC}"
            source "$GEANT4_INSTALL_DIR/bin/geant4.sh"
            # Set Geant4_DIR to the most likely location of Geant4Config.cmake
            export Geant4_DIR=$(find "$GEANT4_INSTALL_DIR/lib" -name "Geant4*" -type d | sort -r | head -n 1)
            if [ -z "$Geant4_DIR" ]; then
                export Geant4_DIR="$GEANT4_INSTALL_DIR/lib"
            fi
            echo -e "${GREEN}Set Geant4_DIR to $Geant4_DIR${NC}"
        else
            echo -e "${RED}Invalid Geant4 installation directory: $GEANT4_INSTALL_DIR${NC}"
            echo -e "${RED}Could not find geant4.sh in $GEANT4_INSTALL_DIR/bin${NC}"
            return 1
        fi
    else
        # Try to find Geant4 in common locations
        for dir in ~/Geant4/geant4-*-install /usr/local/geant4 /opt/geant4; do
            if [ -f "$dir/bin/geant4.sh" ]; then
                echo -e "${GREEN}Found Geant4 installation at $dir${NC}"
                source "$dir/bin/geant4.sh"
                # Set Geant4_DIR to the most likely location of Geant4Config.cmake
                export Geant4_DIR=$(find "$dir/lib" -name "Geant4*" -type d | sort -r | head -n 1)
                if [ -z "$Geant4_DIR" ]; then
                    export Geant4_DIR="$dir/lib"
                fi
                echo -e "${GREEN}Set Geant4_DIR to $Geant4_DIR${NC}"
                break
            fi
        done

        # Check if geant4-config is in PATH
        if command -v geant4-config &>/dev/null; then
            echo -e "${GREEN}Found Geant4 in PATH${NC}"
        else
            echo -e "${YELLOW}Could not find Geant4 installation.${NC}"
            echo -e "${YELLOW}You may need to install Geant4 or specify its location using --geant4-dir.${NC}"
            echo -e "${YELLOW}Run ./install_geant4.sh for automated installation${NC}"
            echo -e "${YELLOW}or follow instructions in docs/GEANT4_INSTALL.md${NC}"
            return 1
        fi
    fi

    # Check if GEANT4 is built
    if [ ! -f "$GEANT4_DIR/build/prebioticCosmic" ]; then
        echo -e "${YELLOW}GEANT4 simulation binary not found. Building now...${NC}"
        mkdir -p $GEANT4_DIR/build
        cd $GEANT4_DIR/build || {
            echo -e "${RED}Failed to enter GEANT4 build directory.${NC}"
            return 1
        }

        # Try to build, passing Geant4_DIR if set
        if [ -n "$Geant4_DIR" ]; then
            cmake -DGeant4_DIR="$Geant4_DIR" .. && make -j$(nproc) || {
                echo -e "${RED}Failed to build GEANT4 simulation.${NC}"
                echo -e "${RED}Make sure Geant4 is installed on your system and properly configured.${NC}"
                echo -e "${YELLOW}If you have Geant4 installed, try sourcing the setup script:${NC}"
                echo -e "  source /path/to/geant4/bin/geant4.sh"
                cd - >/dev/null
                return 1
            }
        else
            cmake .. && make -j$(nproc) || {
                echo -e "${RED}Failed to build GEANT4 simulation.${NC}"
                echo -e "${RED}Make sure Geant4 is installed on your system and properly configured.${NC}"
                echo -e "${YELLOW}If you have Geant4 installed, try sourcing the setup script:${NC}"
                echo -e "  source /path/to/geant4/bin/geant4.sh"
                cd - >/dev/null
                return 1
            }
        fi

        cd - >/dev/null
        echo -e "${GREEN}GEANT4 simulation built successfully.${NC}"
    else
        echo -e "${GREEN}GEANT4 simulation binary found.${NC}"
    fi

    return 0
}

# Function to check AtChem2 setup
check_atchem2() {
    echo -e "${BLUE}Checking AtChem2 setup...${NC}"

    # Create AtChem2 directories
    mkdir -p $ATCHEM2_DIR/nofield
    mkdir -p $ATCHEM2_DIR/withfield

    echo -e "${GREEN}AtChem2 directories ready.${NC}"
    return 0
}

# Parse arguments
RUN_GEANT4=true
RUN_ATCHEM2=true
CHECK_DEPS=true
PROTON_FLUX=1000000 # 1e6 protons/cm²/s
NUM_EVENTS=10000
GEANT4_INSTALL_DIR=""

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
    --no-deps-check)
        CHECK_DEPS=false
        shift
        ;;
    --geant4-dir)
        GEANT4_INSTALL_DIR=$2
        shift 2
        ;;
    --help)
        show_help
        ;;
    *)
        echo -e "${RED}Unknown option: $1${NC}"
        show_help
        ;;
    esac
done

# Check and setup dependencies if needed
if [ "$CHECK_DEPS" = true ]; then
    setup_python_deps

    if [ "$RUN_GEANT4" = true ]; then
        check_geant4 || {
            echo -e "${RED}Failed to set up GEANT4. Try using --no-geant4 to skip GEANT4 simulation.${NC}"
            exit 1
        }
    fi

    if [ "$RUN_ATCHEM2" = true ]; then
        check_atchem2 || {
            echo -e "${RED}Failed to set up AtChem2 directories.${NC}"
            exit 1
        }
    fi

    # Test Python imports to make sure dependencies are working
    python -c "import numpy, matplotlib, pandas" 2>/dev/null || {
        echo -e "${RED}Failed to import required Python modules.${NC}"
        echo "Try reinstalling the dependencies with pip manually."
        exit 1
    }
fi

# Step 1: Run GEANT4 simulations (with and without magnetic field)
if [ "$RUN_GEANT4" = true ]; then
    echo -e "${BLUE}Running GEANT4 simulations...${NC}"

    # Update number of events in the macro file
    sed -i "s|/run/beamOn [0-9]\+|/run/beamOn $NUM_EVENTS|" $GEANT4_DIR/run_simulation.mac || {
        echo -e "${YELLOW}Warning: Could not update number of events in macro file. Using default value.${NC}"
    }

    # Run without magnetic field
    echo -e "${BLUE}Running simulation without magnetic field...${NC}"
    cd $GEANT4_DIR/build
    ./prebioticCosmic -e 100 run_simulation.mac || {
        echo -e "${RED}GEANT4 simulation without magnetic field failed.${NC}"
        cd - >/dev/null
        exit 1
    }

    cp prebioticCosmic_nofield.root ../../$RESULTS_DIR/ || {
        echo -e "${RED}Failed to copy simulation results (no field).${NC}"
        cd - >/dev/null
        exit 1
    }
    cd - >/dev/null

    # Run with magnetic field
    echo -e "${BLUE}Running simulation with magnetic field...${NC}"
    cd $GEANT4_DIR/build
    ./prebioticCosmic -e 100 -m run_simulation.mac || {
        echo -e "${RED}GEANT4 simulation with magnetic field failed.${NC}"
        cd - >/dev/null
        exit 1
    }

    cp prebioticCosmic_field.root ../../$RESULTS_DIR/ || {
        echo -e "${RED}Failed to copy simulation results (with field).${NC}"
        cd - >/dev/null
        exit 1
    }
    cd - >/dev/null

    echo -e "${GREEN}GEANT4 simulations completed.${NC}"
fi

# Step 2: Process GEANT4 output to generate AtChem2 inputs
if [ "$RUN_ATCHEM2" = true ]; then
    echo -e "${BLUE}Processing GEANT4 output...${NC}"

    # Process no-field case
    python $SCRIPTS_DIR/process_geant4_output.py \
        --input $RESULTS_DIR/prebioticCosmic_nofield.root \
        --output $ATCHEM2_DIR/nofield/photolysis.config \
        --flux $PROTON_FLUX \
        --plot || {
        echo -e "${RED}Processing GEANT4 no-field output failed.${NC}"
        exit 1
    }

    # Process with-field case
    python $SCRIPTS_DIR/process_geant4_output.py \
        --input $RESULTS_DIR/prebioticCosmic_field.root \
        --output $ATCHEM2_DIR/withfield/photolysis.config \
        --flux $PROTON_FLUX \
        --plot || {
        echo -e "${RED}Processing GEANT4 with-field output failed.${NC}"
        exit 1
    }

    echo -e "${GREEN}GEANT4 output processing completed.${NC}"

    # Step 3: Generate AtChem2 input files
    echo -e "${BLUE}Generating AtChem2 input files...${NC}"

    # Generate input files for no-field case
    python $SCRIPTS_DIR/generate_atchem2_input.py \
        --output-dir $ATCHEM2_DIR/nofield || {
        echo -e "${RED}Generating AtChem2 input for no-field case failed.${NC}"
        exit 1
    }

    # Generate input files for with-field case
    python $SCRIPTS_DIR/generate_atchem2_input.py \
        --output-dir $ATCHEM2_DIR/withfield || {
        echo -e "${RED}Generating AtChem2 input for with-field case failed.${NC}"
        exit 1
    }

    echo -e "${GREEN}AtChem2 input files generated.${NC}"

    # Step 4: Run AtChem2 simulations
    echo -e "${BLUE}Running AtChem2 simulations...${NC}"

    # Check if AtChem2 exists in expected locations
    if [ -f "$ATCHEM2_DIR/bin/atchem2" ]; then
        # Run no-field case
        cd $ATCHEM2_DIR/nofield
        ..//bin/atchem2 || {
            echo -e "${RED}AtChem2 simulation for no-field case failed.${NC}"
            cd - >/dev/null
        }
        cd - >/dev/null

        # Run with-field case
        cd $ATCHEM2_DIR/withfield
        ../bin/atchem2 || {
            echo -e "${RED}AtChem2 simulation for with-field case failed.${NC}"
            cd - >/dev/null
        }
        cd - >/dev/null
    elif [ -f "atchem2/atchem2" ]; then
        # Alternative location
        cp atchem2/atchem2 $ATCHEM2_DIR/nofield/
        cp atchem2/atchem2 $ATCHEM2_DIR/withfield/

        # Run simulations
        cd $ATCHEM2_DIR/nofield
        ./atchem2 || echo -e "${RED}AtChem2 simulation for no-field case failed.${NC}"
        cd - >/dev/null

        cd $ATCHEM2_DIR/withfield
        ./atchem2 || echo -e "${RED}AtChem2 simulation for with-field case failed.${NC}"
        cd - >/dev/null
    else
        echo -e "${YELLOW}AtChem2 executable not found. Skipping AtChem2 simulations.${NC}"
        echo -e "${YELLOW}You may need to build AtChem2 separately.${NC}"
    fi

    echo -e "${GREEN}AtChem2 processing completed.${NC}"
fi

# Step 5: Analyze results if both output files exist
if [ -f "$ATCHEM2_DIR/nofield/output.csv" ] && [ -f "$ATCHEM2_DIR/withfield/output.csv" ]; then
    echo -e "${BLUE}Analyzing results...${NC}"

    python $SCRIPTS_DIR/analyze_results.py \
        --nofield $ATCHEM2_DIR/nofield/output.csv \
        --withfield $ATCHEM2_DIR/withfield/output.csv \
        --output-dir $ANALYSIS_DIR || {
        echo -e "${RED}Results analysis failed.${NC}"
        exit 1
    }

    echo -e "${GREEN}Results analysis completed.${NC}"
else
    echo -e "${YELLOW}Skipping results analysis because output files are not available.${NC}"
fi

# Clean up if we activated a virtual environment
if [ "$CHECK_DEPS" = true ] && [ "$SHOULD_DEACTIVATE" = true ]; then
    deactivate
fi

echo -e "${GREEN}Simulation pipeline completed successfully!${NC}"
echo -e "${BLUE}Results can be found in:${NC}"
echo -e "${BLUE}- GEANT4 output: $RESULTS_DIR${NC}"
echo -e "${BLUE}- AtChem2 output: $ATCHEM2_DIR/nofield and $ATCHEM2_DIR/withfield${NC}"
echo -e "${BLUE}- Analysis: $ANALYSIS_DIR${NC}"

#!/bin/bash

# Define color codes
RED="\033[0;31m"
GREEN="\033[0;32m"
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

# Create logs directory if it doesn't exist
mkdir -p "${LOGS_DIR}"
mkdir -p "${RESULTS_DIR}"
mkdir -p "${ANALYSIS_DIR}"

# Define timestamp for log files
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
MAIN_LOG="${LOGS_DIR}/run_simulation_${TIMESTAMP}.log"
GEANT4_LOG="${LOGS_DIR}/geant4_${TIMESTAMP}.log"
ATCHEM2_NOFIELD_LOG="${LOGS_DIR}/atchem2_nofield_${TIMESTAMP}.log"
ATCHEM2_WITHFIELD_LOG="${LOGS_DIR}/atchem2_withfield_${TIMESTAMP}.log"
ANALYSIS_LOG="${LOGS_DIR}/analysis_${TIMESTAMP}.log"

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

    if ! python3 -c "import numpy, matplotlib, pandas" &>/dev/null; then
        log "INFO" "Installing required Python packages..."
        pip install numpy matplotlib pandas | tee -a "${MAIN_LOG}"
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
    mkdir -p $ATCHEM2_DIR/nofield
    mkdir -p $ATCHEM2_DIR/withfield

    log "INFO" "AtChem2 directories ready."
    return 0
}

# Parse arguments
RUN_GEANT4=true
RUN_ATCHEM2=true
CHECK_DEPS=true
PROTON_FLUX=1000000 # 1e6 protons/cm²/s
NUM_EVENTS=10000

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
    --no-deps-check)
        CHECK_DEPS=false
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
log "INFO" "Starting simulation with proton flux: ${PROTON_FLUX}, events: ${NUM_EVENTS}"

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
        --output ${ATCHEM2_DIR}/nofield/photolysis.config \
        --flux ${PROTON_FLUX} \
        --plot | tee -a "${GEANT4_LOG}"

    # Process with-field output
    log "INFO" "Processing with-field simulation output..."
    python ${SCRIPTS_DIR}/process_geant4_output.py \
        --input ${RESULTS_DIR}/prebioticCosmic_field.root \
        --output ${ATCHEM2_DIR}/withfield/photolysis.config \
        --flux ${PROTON_FLUX} \
        --plot | tee -a "${GEANT4_LOG}"

    # Step 3: Generate AtChem2 input files
    log "INFO" "Generating AtChem2 input files..."

    # Generate input files for no-field case
    python ${SCRIPTS_DIR}/generate_atchem2_input.py \
        --output-dir ${ATCHEM2_DIR}/nofield | tee -a "${ATCHEM2_NOFIELD_LOG}"

    # Generate input files for with-field case
    python ${SCRIPTS_DIR}/generate_atchem2_input.py \
        --output-dir ${ATCHEM2_DIR}/withfield | tee -a "${ATCHEM2_WITHFIELD_LOG}"

    log "INFO" "AtChem2 input files generated."

    # Step 4: Run AtChem2 simulations
    log "INFO" "Running AtChem2 simulations..."

    # Run no-field case
    log "INFO" "Running no-field case..."
    cd ${ATCHEM2_DIR}/nofield
    if command -v atchem2 &>/dev/null; then
        atchem2 | tee -a "${ATCHEM2_NOFIELD_LOG}"
    else
        log "WARNING" "AtChem2 executable not found in PATH."
        log "WARNING" "Please run AtChem2 manually in the ${ATCHEM2_DIR}/nofield directory."
    fi
    cd ${SCRIPT_DIR}

    # Run with-field case
    log "INFO" "Running with-field case..."
    cd ${ATCHEM2_DIR}/withfield
    if command -v atchem2 &>/dev/null; then
        atchem2 | tee -a "${ATCHEM2_WITHFIELD_LOG}"
    else
        log "WARNING" "AtChem2 executable not found in PATH."
        log "WARNING" "Please run AtChem2 manually in the ${ATCHEM2_DIR}/withfield directory."
    fi
    cd ${SCRIPT_DIR}

    log "INFO" "AtChem2 simulations completed."

    # Step 5: Analyze results
    log "INFO" "Analyzing results..."

    # Check if output files exist
    if [ -f "${ATCHEM2_DIR}/nofield/output.csv" ] && [ -f "${ATCHEM2_DIR}/withfield/output.csv" ]; then
        python ${SCRIPTS_DIR}/analyze_results.py \
            --nofield ${ATCHEM2_DIR}/nofield/output.csv \
            --withfield ${ATCHEM2_DIR}/withfield/output.csv \
            --output-dir ${ANALYSIS_DIR} | tee -a "${ANALYSIS_LOG}"

        log "INFO" "Results analysis completed."
    else
        log "WARNING" "AtChem2 output files not found. Skipping analysis."
    fi
else
    log "INFO" "Skipping AtChem2 simulations and analysis."
fi

log "INFO" "Simulation completed! Logs are available in ${LOGS_DIR}"
log "INFO" "Results are available in ${RESULTS_DIR} and ${ANALYSIS_DIR}"

exit 0
