#!/bin/bash
# Shell script to run the full cosmic ray - prebiotic chemistry simulation pipeline

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &>/dev/null && pwd)"
GEANT4_DIR="$SCRIPT_DIR/geant4"
SCRIPTS_DIR="$SCRIPT_DIR/scripts"
ATCHEM2_DIR="$SCRIPT_DIR/atchem2"
RESULTS_DIR="$SCRIPT_DIR/results"
ANALYSIS_DIR="$SCRIPT_DIR/analysis"
LOGS_DIR="$SCRIPT_DIR/logs"
DATA_DIR="$SCRIPT_DIR/data"
ELECTRON_ANALYSIS_DIR="$ANALYSIS_DIR/electron_trajectories"
ELECTRON_TIME_ANALYSIS_DIR="$ANALYSIS_DIR/electron_time_effects"
REQUIREMENTS_FILE="$SCRIPT_DIR/requirements.txt"
VENV_DIR="$SCRIPT_DIR/.venv"

# Create directories if they don't exist
mkdir -p "$RESULTS_DIR"
mkdir -p "$ANALYSIS_DIR"
mkdir -p "$LOGS_DIR"
mkdir -p "$DATA_DIR"
mkdir -p "$ELECTRON_ANALYSIS_DIR"
mkdir -p "$ELECTRON_TIME_ANALYSIS_DIR"

# Set timestamp for log files
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_LOG="$LOGS_DIR/run_simulation_${TIMESTAMP}.log"
GEANT4_LOG="$LOGS_DIR/geant4_${TIMESTAMP}.log"
ANALYSIS_LOG="$LOGS_DIR/analysis_${TIMESTAMP}.log"
ATCHEM2_NOFIELD_LOG="$LOGS_DIR/atchem2_nofield_${TIMESTAMP}.log"
ATCHEM2_WITHFIELD_LOG="$LOGS_DIR/atchem2_withfield_${TIMESTAMP}.log"
ELECTRON_ANALYSIS_LOG="$LOGS_DIR/electron_analysis_${TIMESTAMP}.log"
ELECTRON_TIME_ANALYSIS_LOG="$LOGS_DIR/electron_time_analysis_${TIMESTAMP}.log"
VARIATION_METRICS_LOG="$LOGS_DIR/variation_metrics_${TIMESTAMP}.log"

# Default values
RUN_GEANT4=true
RUN_ATCHEM2=true
PROTON_FLUX=1000000 # 1e6 protons/cm²/s
NUM_EVENTS=1000
SIMULATION_DAYS=20
FORCE_SIMULATED=false
SKIP_ELECTRON_ANALYSIS=false
SKIP_DEPS_CHECK=false
BURST_MODE=true
BURST_DURATION=1.0   # microseconds
ENERGY=100           # MeV
USE_VARIATIONS=true  # Flag to use atmospheric/cosmic ray variations from Variations.md
NUM_THREADS=$(nproc) # Use all available CPU cores by default
USE_GPU=false        # Enable GPU acceleration if available
GPU_DEVICE=0         # Default GPU device ID

# Function for logging
log() {
    local level=$1
    local message=$2
    local timestamp=$(date +"%Y-%m-%d %H:%M:%S")
    echo "[$level] $timestamp - $message" | tee -a "$RUN_LOG"
}

# Show help
show_help() {
    echo "Usage: $0 [options]"
    echo ""
    echo "Options:"
    echo "  --no-geant4           Skip GEANT4 simulation"
    echo "  --no-atchem2          Skip AtChem2 simulation"
    echo "  --proton-flux VALUE   Set proton flux (default: 1e6 protons/cm²/s)"
    echo "  --events VALUE        Set number of events (default: 1000)"
    echo "  --simulation-days VALUE  Set number of days to simulate in AtChem2 (default: 20)"
    echo "  --energy VALUE        Set proton energy in MeV (default: 100)"
    echo "  --force-simulated     Force the use of simulated AtChem2 output"
    echo "  --skip-electron-analysis  Skip the electron trajectory analysis"
    echo "  --continuous-beam     Use continuous beam instead of burst mode"
    echo "  --burst-duration VALUE  Set burst duration in microseconds (default: 1.0)"
    echo "  --no-deps-check       Skip dependency checking"
    echo "  --no-variations       Do not use atmospheric variations from Variations.md"
    echo "  --threads VALUE       Number of CPU threads to use (default: all available)"
    echo "  --gpu                 Enable GPU acceleration where possible"
    echo "  --gpu-device VALUE    GPU device ID to use (default: 0)"
    echo "  --help                Show this help message"
    exit 0
}

# Parse command-line arguments
while [[ "$#" -gt 0 ]]; do
    case $1 in
    --no-geant4) RUN_GEANT4=false ;;
    --no-atchem2) RUN_ATCHEM2=false ;;
    --proton-flux)
        PROTON_FLUX="$2"
        shift
        ;;
    --events)
        NUM_EVENTS="$2"
        shift
        ;;
    --simulation-days)
        SIMULATION_DAYS="$2"
        shift
        ;;
    --energy)
        ENERGY="$2"
        shift
        ;;
    --force-simulated) FORCE_SIMULATED=true ;;
    --skip-electron-analysis) SKIP_ELECTRON_ANALYSIS=true ;;
    --continuous-beam) BURST_MODE=false ;;
    --burst-duration)
        BURST_DURATION="$2"
        shift
        ;;
    --no-deps-check) SKIP_DEPS_CHECK=true ;;
    --no-variations) USE_VARIATIONS=false ;;
    --threads)
        NUM_THREADS="$2"
        shift
        ;;
    --gpu) USE_GPU=true ;;
    --gpu-device)
        GPU_DEVICE="$2"
        shift
        ;;
    --help) show_help ;;
    *)
        echo "Unknown parameter: $1"
        show_help
        ;;
    esac
    shift
done

# Setup Python dependencies
setup_python_deps() {
    log "INFO" "Setting up Python dependencies..."

    # Check if Python is installed
    if ! command -v python3 &>/dev/null; then
        log "ERROR" "Python 3 is not installed. Please install Python 3 and try again."
        exit 1
    fi

    # Create virtual environment if it doesn't exist
    if [ ! -d "$VENV_DIR" ]; then
        log "INFO" "Creating virtual environment..."
        python3 -m venv "$VENV_DIR"
        if [ $? -ne 0 ]; then
            log "ERROR" "Failed to create virtual environment."
            exit 1
        fi
    fi

    # Activate virtual environment
    source "$VENV_DIR/bin/activate"

    # Install dependencies
    log "INFO" "Installing Python dependencies..."
    python3 -m pip install --upgrade pip
    python3 -m pip install -r "$REQUIREMENTS_FILE"

    # Install GPU packages for Python if GPU is enabled
    if [ "$USE_GPU" = true ]; then
        log "INFO" "Installing GPU acceleration packages for Python..."
        # Check if CUDA is available by looking for nvidia-smi
        if command -v nvidia-smi &>/dev/null; then
            # Install CuPy for GPU-accelerated NumPy operations
            python3 -m pip install cupy-cuda11x
            # Install PyTorch with CUDA support
            python3 -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
            # Install TensorFlow with GPU support
            python3 -m pip install tensorflow
        else
            log "WARNING" "NVIDIA GPU not detected. Skipping GPU packages installation."
            USE_GPU=false
        fi
    fi

    if [ $? -ne 0 ]; then
        log "ERROR" "Failed to install Python dependencies."
        exit 1
    fi
}

# Check if GEANT4 is installed
check_geant4() {
    log "INFO" "Checking GEANT4 installation..."

    # Run the GEANT4 check script
    bash "$SCRIPT_DIR/check_geant4.sh"
    if [ $? -ne 0 ]; then
        log "WARNING" "GEANT4 is not properly configured."
        log "INFO" "Attempting to set up GEANT4..."

        # Try to set up GEANT4
        bash "$SCRIPT_DIR/setup_geant4.sh"
        if [ $? -ne 0 ]; then
            log "ERROR" "Failed to set up GEANT4. Please install GEANT4 and try again."
            exit 1
        fi
    else
        log "INFO" "GEANT4 is properly configured."
    fi
}

# Check if AtChem2 is properly set up
check_atchem2() {
    log "INFO" "Checking AtChem2 setup..."

    # Check if the setup script exists
    if [ ! -f "$SCRIPT_DIR/setup_atchem2.sh" ]; then
        log "ERROR" "AtChem2 setup script not found. Please ensure setup_atchem2.sh exists."
        return 1
    fi

    # Check if AtChem2 executables exist
    if [ ! -f "$ATCHEM2_DIR/nofield/atchem2" ] || [ ! -f "$ATCHEM2_DIR/withfield/atchem2" ]; then
        log "INFO" "AtChem2 executables not found. Running setup script..."
        bash "$SCRIPT_DIR/setup_atchem2.sh"
        if [ $? -ne 0 ]; then
            log "ERROR" "AtChem2 setup failed. Please check setup_atchem2.sh log."
            return 1
        fi
    fi

    # Check if mechanism files exist
    if [ ! -f "$ATCHEM2_DIR/nofield/mechanism.so" ] || [ ! -f "$ATCHEM2_DIR/withfield/mechanism.so" ]; then
        log "WARNING" "AtChem2 mechanism files not found. They will be generated during the run."
    fi

    log "INFO" "AtChem2 setup check completed."
    return 0
}

# Check for GPU availability
check_gpu() {
    if [ "$USE_GPU" = true ]; then
        log "INFO" "Checking GPU availability..."
        if command -v nvidia-smi &>/dev/null; then
            # Get GPU information
            GPU_INFO=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader)
            log "INFO" "GPU detected: $GPU_INFO"
            return 0
        else
            log "WARNING" "NVIDIA GPU not detected. Falling back to CPU-only mode."
            USE_GPU=false
            return 1
        fi
    fi
    return 0
}

# Process atmospheric and cosmic ray variation data
process_variations() {
    log "INFO" "Processing atmospheric and cosmic ray variation data from Variations.md..."

    # Activate virtual environment if it exists
    if [ -d "$VENV_DIR" ]; then
        source "$VENV_DIR/bin/activate"
    fi

    # Run the import script
    python3 "$SCRIPTS_DIR/import_variation_metrics.py" | tee -a "$VARIATION_METRICS_LOG"

    # Check if script executed successfully
    if [ $? -ne 0 ]; then
        log "WARNING" "Failed to process variation metrics. Continuing with default values."
    else
        log "INFO" "Successfully processed variation metrics."

        # Check if cosmic ray parameters exist and update proton flux if applicable
        if [ -f "$DATA_DIR/cosmic_ray_parameters.json" ]; then
            # Extract GCR flux density using jq if available
            if command -v jq &>/dev/null; then
                GCR_FLUX=$(jq -r '.flux_densities."Galactic Cosmic Rays (GCRS)"' "$DATA_DIR/cosmic_ray_parameters.json")
                SCR_FLUX=$(jq -r '.flux_densities."Stellar Cosmic Rays (SCRS)"' "$DATA_DIR/cosmic_ray_parameters.json")

                if [[ "$GCR_FLUX" != "null" && "$GCR_FLUX" != "" ]]; then
                    log "INFO" "Using GCR flux density from Variations.md: $GCR_FLUX particles/cm²/s"
                    PROTON_FLUX=$GCR_FLUX
                elif [[ "$SCR_FLUX" != "null" && "$SCR_FLUX" != "" ]]; then
                    log "INFO" "Using SCR flux density from Variations.md: $SCR_FLUX particles/cm²/s"
                    PROTON_FLUX=$SCR_FLUX
                fi
            fi
        fi
    fi
}

# Check requirements
if [ "$SKIP_DEPS_CHECK" = false ]; then
    setup_python_deps
    check_geant4
    check_atchem2
    check_gpu
fi

# Process variation metrics if enabled
if [ "$USE_VARIATIONS" = true ]; then
    process_variations
fi

log "INFO" "Starting simulation with proton flux: ${PROTON_FLUX}, events: ${NUM_EVENTS}, simulation days: ${SIMULATION_DAYS}"
log "INFO" "Energy: ${ENERGY} MeV"
log "INFO" "Using ${NUM_THREADS} CPU threads"
if [ "$USE_GPU" = true ]; then
    log "INFO" "GPU acceleration enabled, using device ${GPU_DEVICE}"
else
    log "INFO" "Running in CPU-only mode"
fi

if [ "$BURST_MODE" = true ]; then
    log "INFO" "Using BURST mode with duration: ${BURST_DURATION} microseconds"
else
    log "INFO" "Using CONTINUOUS beam mode"
fi

# Step 1: Run GEANT4 simulations if enabled
if [ "$RUN_GEANT4" = true ]; then
    log "INFO" "Running GEANT4 simulations..."

    # Navigate to GEANT4 build directory
    cd "$GEANT4_DIR/build"

    # Update events in macro file
    sed -i "s|/run/beamOn [0-9]*|/run/beamOn $NUM_EVENTS|" ../run_simulation.mac

    # Update thread count in macro file
    sed -i "s|/run/numberOfThreads [0-9]*|/run/numberOfThreads $NUM_THREADS|" ../run_simulation.mac

    # No-field simulation
    log "INFO" "Running no-field simulation..."
    if [ "$BURST_MODE" = true ]; then
        # Burst mode with no field
        ./prebioticCosmic -e $ENERGY -n $NUM_EVENTS -t $NUM_THREADS -b ../run_simulation.mac | tee -a "$GEANT4_LOG"
    else
        # Continuous mode with no field
        ./prebioticCosmic -e $ENERGY -n $NUM_EVENTS -t $NUM_THREADS -b ../run_simulation.mac | tee -a "$GEANT4_LOG"
    fi

    # With-field simulation
    log "INFO" "Running with-field simulation..."
    if [ "$BURST_MODE" = true ]; then
        # Burst mode with field
        ./prebioticCosmic -e $ENERGY -n $NUM_EVENTS -m 1 -t $NUM_THREADS -b ../run_simulation.mac | tee -a "$GEANT4_LOG"
    else
        # Continuous mode with field
        ./prebioticCosmic -e $ENERGY -n $NUM_EVENTS -m 1 -t $NUM_THREADS -b ../run_simulation.mac | tee -a "$GEANT4_LOG"
    fi

    # Copy results
    cp prebioticCosmic_nofield.root "$RESULTS_DIR/prebioticCosmic_nofield.root"
    cp prebioticCosmic_field.root "$RESULTS_DIR/prebioticCosmic_field.root"
    cd "$SCRIPT_DIR"
    log "INFO" "GEANT4 simulations completed."
else
    log "INFO" "Skipping GEANT4 simulations."
fi

# Step 2: Process GEANT4 output if AtChem2 is enabled
if [ "$RUN_ATCHEM2" = true ]; then
    log "INFO" "Processing GEANT4 output for AtChem2..."

    # Set GPU environment variable if GPU is enabled
    if [ "$USE_GPU" = true ]; then
        export CUDA_VISIBLE_DEVICES=$GPU_DEVICE
        GPU_FLAG="--use-gpu"
    else
        GPU_FLAG=""
    fi

    # Process no-field output
    log "INFO" "Processing no-field simulation output..."
    python3 "$SCRIPTS_DIR/process_geant4_output.py" \
        --input "$RESULTS_DIR/prebioticCosmic_nofield.root" \
        --output "$ATCHEM2_DIR/nofield/input/photolysis.config" \
        --flux $PROTON_FLUX \
        --plot \
        --num-threads $NUM_THREADS \
        $GPU_FLAG \
        --output-dir "$RESULTS_DIR" | tee -a "$GEANT4_LOG"

    # Copy photolysis file to main directory
    cp "$ATCHEM2_DIR/nofield/input/photolysis.config" "$ATCHEM2_DIR/nofield/photolysis.config"

    # Process with-field output
    log "INFO" "Processing with-field simulation output..."
    python3 "$SCRIPTS_DIR/process_geant4_output.py" \
        --input "$RESULTS_DIR/prebioticCosmic_field.root" \
        --output "$ATCHEM2_DIR/withfield/input/photolysis.config" \
        --flux $PROTON_FLUX \
        --plot \
        --num-threads $NUM_THREADS \
        $GPU_FLAG \
        --output-dir "$RESULTS_DIR" | tee -a "$GEANT4_LOG"

    # Copy photolysis file to main directory
    cp "$ATCHEM2_DIR/withfield/input/photolysis.config" "$ATCHEM2_DIR/withfield/photolysis.config"

    # Step 3: Generate AtChem2 input files
    log "INFO" "Generating AtChem2 input files..."

    # Generate input files for nofield case
    python3 "$SCRIPTS_DIR/generate_atchem2_input.py" \
        --output-dir "$ATCHEM2_DIR/nofield/input" \
        --num-threads $NUM_THREADS \
        $GPU_FLAG | tee -a "$ATCHEM2_NOFIELD_LOG"

    # Generate input files for withfield case
    python3 "$SCRIPTS_DIR/generate_atchem2_input.py" \
        --output-dir "$ATCHEM2_DIR/withfield/input" \
        --num-threads $NUM_THREADS \
        $GPU_FLAG | tee -a "$ATCHEM2_WITHFIELD_LOG"

    # Update simulation days if specified
    if [ "$SIMULATION_DAYS" -ne 20 ]; then
        TEND=$(echo "$SIMULATION_DAYS * 86400" | bc)
        # Update model.parameters files for both configurations
        sed -i "s/TEND = [0-9.]*/TEND = $TEND/" "$ATCHEM2_DIR/nofield/input/model.parameters"
        sed -i "s/TEND = [0-9.]*/TEND = $TEND/" "$ATCHEM2_DIR/withfield/input/model.parameters"
    fi

    # Step 4: Run AtChem2 simulations
    log "INFO" "Running AtChem2 simulations..."

    # Check if we should use simulated outputs
    if [ "$FORCE_SIMULATED" = true ]; then
        log "INFO" "Forced use of simulated AtChem2 output."
        USE_SIMULATED=true
    else
        # Check if AtChem2 is already properly set up
        if [ -x "$ATCHEM2_DIR/nofield/run_atchem2.sh" ] && [ -x "$ATCHEM2_DIR/withfield/run_atchem2.sh" ]; then
            log "INFO" "AtChem2 is properly set up."
            USE_SIMULATED=false
        else
            log "INFO" "AtChem2 run scripts not found. Checking if we can set up AtChem2..."
            bash "$SCRIPT_DIR/setup_atchem2.sh" | tee -a "$ATCHEM2_NOFIELD_LOG" "$ATCHEM2_WITHFIELD_LOG"

            if [ -x "$ATCHEM2_DIR/nofield/run_atchem2.sh" ] && [ -x "$ATCHEM2_DIR/withfield/run_atchem2.sh" ]; then
                log "INFO" "AtChem2 successfully set up."
                USE_SIMULATED=false
            else
                log "WARNING" "AtChem2 setup failed. Using simulated output."
                USE_SIMULATED=true
            fi
        fi
    fi

    if [ "$USE_SIMULATED" = false ]; then
        # Set OMP_NUM_THREADS for AtChem2 to utilize multiple cores
        export OMP_NUM_THREADS=$NUM_THREADS

        # Run nofield simulation
        log "INFO" "Running no-field AtChem2 simulation..."
        cd "$ATCHEM2_DIR/nofield"
        ./run_atchem2.sh | tee -a "$ATCHEM2_NOFIELD_LOG"
        cd "$SCRIPT_DIR"

        # Run withfield simulation
        log "INFO" "Running with-field AtChem2 simulation..."
        cd "$ATCHEM2_DIR/withfield"
        ./run_atchem2.sh | tee -a "$ATCHEM2_WITHFIELD_LOG"
        cd "$SCRIPT_DIR"

        # Copy output files to results directory
        if [ -f "$ATCHEM2_DIR/nofield/output/output.csv" ]; then
            cp "$ATCHEM2_DIR/nofield/output/output.csv" "$RESULTS_DIR/nofield_output.csv"
        fi

        if [ -f "$ATCHEM2_DIR/withfield/output/output.csv" ]; then
            cp "$ATCHEM2_DIR/withfield/output/output.csv" "$RESULTS_DIR/withfield_output.csv"
        fi

        # Check if we need to fall back to simulated output
        if [ ! -f "$RESULTS_DIR/nofield_output.csv" ] || [ ! -f "$RESULTS_DIR/withfield_output.csv" ]; then
            log "WARNING" "AtChem2 did not produce output files. Falling back to simulated output."
            USE_SIMULATED=true
        fi
    fi

    # Generate simulated output if needed
    if [ "$USE_SIMULATED" = true ]; then
        log "INFO" "Generating simulated AtChem2 output..."
        python3 "$SCRIPTS_DIR/simulate_atchem2_output.py" \
            --nofield-photolysis "$ATCHEM2_DIR/nofield/photolysis.config" \
            --withfield-photolysis "$ATCHEM2_DIR/withfield/photolysis.config" \
            --simulation-days "$SIMULATION_DAYS" \
            --num-threads $NUM_THREADS \
            $GPU_FLAG \
            --output-dir "$RESULTS_DIR" | tee -a "$ATCHEM2_NOFIELD_LOG" "$ATCHEM2_WITHFIELD_LOG"

        # Copy simulated outputs to AtChem2 directories for later analysis
        if [ -f "$RESULTS_DIR/nofield_output.csv" ]; then
            mkdir -p "$ATCHEM2_DIR/nofield/output"
            cp "$RESULTS_DIR/nofield_output.csv" "$ATCHEM2_DIR/nofield/output/output.csv"
        fi

        if [ -f "$RESULTS_DIR/withfield_output.csv" ]; then
            mkdir -p "$ATCHEM2_DIR/withfield/output"
            cp "$RESULTS_DIR/withfield_output.csv" "$ATCHEM2_DIR/withfield/output/output.csv"
        fi

        log "INFO" "Simulated AtChem2 output generated."
    fi

    log "INFO" "AtChem2 simulations completed."
fi

# Step 5: Analyze electron trajectories
if [ "$SKIP_ELECTRON_ANALYSIS" = false ]; then
    log "INFO" "Analyzing electron trajectories..."

    python3 "$SCRIPTS_DIR/analyze_electron_trajectories.py" \
        --nofield "$RESULTS_DIR/prebioticCosmic_nofield.root" \
        --withfield "$RESULTS_DIR/prebioticCosmic_field.root" \
        --output-dir "$ELECTRON_ANALYSIS_DIR" \
        --num-threads $NUM_THREADS \
        $GPU_FLAG \
        --plot-format "png" | tee -a "$ELECTRON_ANALYSIS_LOG"

    # Analyze electron time effects for both field configurations
    log "INFO" "Analyzing electron time effects..."

    python3 "$SCRIPTS_DIR/analyze_electron_time_effects.py" \
        --input "$RESULTS_DIR/prebioticCosmic_nofield.root" \
        --output-dir "$ELECTRON_TIME_ANALYSIS_DIR/nofield" \
        --num-threads $NUM_THREADS \
        $GPU_FLAG | tee -a "$ELECTRON_TIME_ANALYSIS_LOG"

    python3 "$SCRIPTS_DIR/analyze_electron_time_effects.py" \
        --input "$RESULTS_DIR/prebioticCosmic_field.root" \
        --output-dir "$ELECTRON_TIME_ANALYSIS_DIR/withfield" \
        --num-threads $NUM_THREADS \
        $GPU_FLAG | tee -a "$ELECTRON_TIME_ANALYSIS_LOG"

    log "INFO" "Electron analysis completed."
else
    log "INFO" "Skipping electron trajectory analysis."
fi

# Step 6: Generate final analysis and plots with variation metrics
log "INFO" "Generating final analysis with variation metrics..."

# If variation metrics are enabled, include them in the analysis
if [ "$USE_VARIATIONS" = true ] && [ -f "$DATA_DIR/atmospheric_parameters.json" ]; then
    log "INFO" "Using atmospheric parameters from Variations.md for analysis"

    python3 "$SCRIPTS_DIR/generate_analysis_report.py" \
        --use-variations \
        --variations-file "$DATA_DIR/atmospheric_parameters.json" \
        --cosmic-ray-file "$DATA_DIR/cosmic_ray_parameters.json" \
        --num-threads $NUM_THREADS \
        $GPU_FLAG \
        --output-dir "$ANALYSIS_DIR" | tee -a "$ANALYSIS_LOG"
else
    log "INFO" "Using default parameters for analysis"

    python3 "$SCRIPTS_DIR/generate_analysis_report.py" \
        --num-threads $NUM_THREADS \
        $GPU_FLAG \
        --output-dir "$ANALYSIS_DIR" | tee -a "$ANALYSIS_LOG"
fi

log "INFO" "Simulation completed. Results are in $RESULTS_DIR and $ANALYSIS_DIR"
log "INFO" "Log files are in $LOGS_DIR"

exit 0
