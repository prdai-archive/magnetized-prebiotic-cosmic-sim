# PowerShell script to run the full cosmic ray - prebiotic chemistry simulation pipeline

# Configuration
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$GEANT4_DIR = Join-Path -Path $SCRIPT_DIR -ChildPath "geant4"
$SCRIPTS_DIR = Join-Path -Path $SCRIPT_DIR -ChildPath "scripts"
$ATCHEM2_DIR = Join-Path -Path $SCRIPT_DIR -ChildPath "atchem2"
$RESULTS_DIR = Join-Path -Path $SCRIPT_DIR -ChildPath "results"
$ANALYSIS_DIR = Join-Path -Path $SCRIPT_DIR -ChildPath "analysis"
$LOGS_DIR = Join-Path -Path $SCRIPT_DIR -ChildPath "logs"
$ELECTRON_ANALYSIS_DIR = Join-Path -Path $ANALYSIS_DIR -ChildPath "electron_trajectories"
$REQUIREMENTS_FILE = Join-Path -Path $SCRIPT_DIR -ChildPath "requirements.txt"
$VENV_DIR = Join-Path -Path $SCRIPT_DIR -ChildPath ".venv"

# Create directories if they don't exist
if (-not (Test-Path $LOGS_DIR)) {
    New-Item -ItemType Directory -Path $LOGS_DIR | Out-Null
}
if (-not (Test-Path $RESULTS_DIR)) {
    New-Item -ItemType Directory -Path $RESULTS_DIR | Out-Null
}
if (-not (Test-Path $ANALYSIS_DIR)) {
    New-Item -ItemType Directory -Path $ANALYSIS_DIR | Out-Null
}
if (-not (Test-Path $ELECTRON_ANALYSIS_DIR)) {
    New-Item -ItemType Directory -Path $ELECTRON_ANALYSIS_DIR | Out-Null
}

# Define timestamp for log files
$TIMESTAMP = Get-Date -Format "yyyyMMdd_HHmmss"
$MAIN_LOG = Join-Path -Path $LOGS_DIR -ChildPath "run_simulation_${TIMESTAMP}.log"
$GEANT4_LOG = Join-Path -Path $LOGS_DIR -ChildPath "geant4_${TIMESTAMP}.log"
$ATCHEM2_NOFIELD_LOG = Join-Path -Path $LOGS_DIR -ChildPath "atchem2_nofield_${TIMESTAMP}.log"
$ATCHEM2_WITHFIELD_LOG = Join-Path -Path $LOGS_DIR -ChildPath "atchem2_withfield_${TIMESTAMP}.log"
$ANALYSIS_LOG = Join-Path -Path $LOGS_DIR -ChildPath "analysis_${TIMESTAMP}.log"
$ELECTRON_ANALYSIS_LOG = Join-Path -Path $LOGS_DIR -ChildPath "electron_analysis_${TIMESTAMP}.log"

# Logging function
function Log {
    param (
        [string]$Level,
        [string]$Message
    )
    
    $timestamp = Get-Date -Format "yyyy-MM-ddTHH:mm:ss"
    $logMessage = "[$timestamp] [$Level] $Message"
    Write-Host $logMessage
    Add-Content -Path $MAIN_LOG -Value $logMessage
}

# Function to show help message
function Show-Help {
    Write-Host "Usage: .\run_simulation.ps1 [options]"
    Write-Host "Options:"
    Write-Host "  -NoGeant4           Skip GEANT4 simulation"
    Write-Host "  -NoAtChem2          Skip AtChem2 simulation"
    Write-Host "  -ProtonFlux VALUE   Set proton flux (default: 1e6 protons/cm²/s)"
    Write-Host "  -Events VALUE       Set number of events (default: 10000)"
    Write-Host "  -SimulationDays VALUE  Set number of days to simulate in AtChem2 (default: 20)"
    Write-Host "  -ForceSimulated     Force the use of simulated AtChem2 output"
    Write-Host "  -SkipElectronAnalysis  Skip the electron trajectory analysis"
    Write-Host "  -NoDepsCheck        Skip dependency checking"
    Write-Host "  -Help               Show this help message"
    exit 0
}

# Setup Python dependencies
function Setup-PythonDeps {
    Log "INFO" "Setting up Python dependencies..."
    
    # Check if Python is installed
    try {
        $pythonVersion = python --version
        Log "INFO" "Found Python: $pythonVersion"
    }
    catch {
        Log "ERROR" "Python is required but not installed."
        exit 1
    }
    
    # Create or activate virtual environment
    if (-not (Test-Path $VENV_DIR)) {
        Log "INFO" "Creating Python virtual environment in $VENV_DIR..."
        python -m venv $VENV_DIR
        if (-not $?) {
            Log "ERROR" "Failed to create virtual environment."
            exit 1
        }
    }
    
    # Activate the virtual environment
    Log "INFO" "Activating virtual environment..."
    & "$VENV_DIR\Scripts\Activate.ps1"
    if (-not $?) {
        Log "ERROR" "Failed to activate virtual environment."
        exit 1
    }
    
    # Install required packages
    Log "INFO" "Installing Python dependencies..."
    python -m pip install --upgrade pip
    python -m pip install numpy matplotlib pandas uproot awkward scipy seaborn
    if (-not $?) {
        Log "WARNING" "Some packages might not have installed correctly."
    }
    
    Log "INFO" "Python dependencies setup complete."
    return $true
}

# Function to check GEANT4 setup
function Check-Geant4 {
    Log "INFO" "Checking GEANT4 setup..."
    
    # Create build directory if it doesn't exist
    $buildDir = Join-Path -Path $GEANT4_DIR -ChildPath "build"
    if (-not (Test-Path $buildDir)) {
        New-Item -ItemType Directory -Path $buildDir | Out-Null
    }
    
    # Check if binary exists
    $execPath = Join-Path -Path $buildDir -ChildPath "prebioticCosmic.exe"
    if (-not (Test-Path $execPath)) {
        Log "INFO" "GEANT4 simulation executable not found. Building..."
        
        # Navigate to build directory and run cmake
        Push-Location $buildDir
        & cmake .. | Tee-Object -FilePath $GEANT4_LOG
        & cmake --build . --config Release | Tee-Object -Append -FilePath $GEANT4_LOG
        if (-not (Test-Path $execPath)) {
            Log "ERROR" "Failed to build GEANT4 simulation."
            Pop-Location
            return $false
        }
        Log "INFO" "GEANT4 simulation built successfully."
        Pop-Location
    }
    else {
        Log "INFO" "GEANT4 simulation executable found."
    }
    
    return $true
}

# Function to check AtChem2 setup
function Check-AtChem2 {
    Log "INFO" "Checking AtChem2 setup..."
    
    # Create AtChem2 directories
    $nofieldDir = Join-Path -Path $ATCHEM2_DIR -ChildPath "nofield"
    $withfieldDir = Join-Path -Path $ATCHEM2_DIR -ChildPath "withfield"
    
    if (-not (Test-Path $nofieldDir)) {
        New-Item -ItemType Directory -Path $nofieldDir -Force | Out-Null
    }
    
    if (-not (Test-Path $withfieldDir)) {
        New-Item -ItemType Directory -Path $withfieldDir -Force | Out-Null
    }
    
    # Create input directories if they don't exist
    $nofieldInputDir = Join-Path -Path $nofieldDir -ChildPath "input"
    $withfieldInputDir = Join-Path -Path $withfieldDir -ChildPath "input"
    
    if (-not (Test-Path $nofieldInputDir)) {
        New-Item -ItemType Directory -Path $nofieldInputDir -Force | Out-Null
    }
    
    if (-not (Test-Path $withfieldInputDir)) {
        New-Item -ItemType Directory -Path $withfieldInputDir -Force | Out-Null
    }
    
    Log "INFO" "AtChem2 directories ready."
    return $true
}

# Parse arguments
$RUN_GEANT4 = $true
$RUN_ATCHEM2 = $true
$CHECK_DEPS = $true
$PROTON_FLUX = 1000000 # 1e6 protons/cm²/s
$NUM_EVENTS = 10000
$SIMULATION_DAYS = 20
$FORCE_SIMULATED = $false
$SKIP_ELECTRON_ANALYSIS = $false

# Process command line arguments
for ($i = 0; $i -lt $args.Count; $i++) {
    switch ($args[$i]) {
        "-NoGeant4" { $RUN_GEANT4 = $false }
        "-NoAtChem2" { $RUN_ATCHEM2 = $false }
        "-ProtonFlux" {
            $i++
            $PROTON_FLUX = $args[$i]
        }
        "-Events" {
            $i++
            $NUM_EVENTS = $args[$i]
        }
        "-SimulationDays" {
            $i++
            $SIMULATION_DAYS = $args[$i]
        }
        "-ForceSimulated" { $FORCE_SIMULATED = $true }
        "-SkipElectronAnalysis" { $SKIP_ELECTRON_ANALYSIS = $true }
        "-NoDepsCheck" { $CHECK_DEPS = $false }
        "-Help" { Show-Help }
        default {
            Log "ERROR" "Unknown option: $($args[$i])"
            Show-Help
        }
    }
}

# Check and setup dependencies if needed
if ($CHECK_DEPS) {
    Setup-PythonDeps
    
    if ($RUN_GEANT4) {
        $geant4Ok = Check-Geant4
        if (-not $geant4Ok) {
            Log "ERROR" "Failed to set up GEANT4. Try using -NoGeant4 to skip GEANT4 simulation."
            exit 1
        }
    }
    
    if ($RUN_ATCHEM2) {
        $atchemOk = Check-AtChem2
        if (-not $atchemOk) {
            Log "ERROR" "Failed to set up AtChem2 directories."
            exit 1
        }
    }
}

# Start actual simulation
Log "INFO" "Starting simulation with proton flux: ${PROTON_FLUX}, events: ${NUM_EVENTS}, simulation days: ${SIMULATION_DAYS}"

# Step 1: Run GEANT4 simulations if enabled
if ($RUN_GEANT4) {
    Log "INFO" "Running GEANT4 simulations..."
    
    # Navigate to GEANT4 build directory
    $buildDir = Join-Path -Path $GEANT4_DIR -ChildPath "build"
    Push-Location $buildDir
    
    # Update events in macro file
    $macFile = Join-Path -Path $GEANT4_DIR -ChildPath "run_simulation.mac"
    $macContent = Get-Content $macFile
    $macContent = $macContent -replace "/run/beamOn \d+", "/run/beamOn $NUM_EVENTS"
    Set-Content -Path "run_simulation.mac" -Value $macContent
    
    # No-field simulation
    Log "INFO" "Running no-field simulation..."
    & .\prebioticCosmic.exe -e 100 run_simulation.mac | Tee-Object -FilePath $GEANT4_LOG
    
    # With-field simulation
    Log "INFO" "Running with-field simulation..."
    & .\prebioticCosmic.exe -e 100 -m run_simulation.mac | Tee-Object -Append -FilePath $GEANT4_LOG
    
    # Copy results
    Copy-Item -Path "prebioticCosmic_nofield.root" -Destination (Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_nofield.root") -Force
    Copy-Item -Path "prebioticCosmic_field.root" -Destination (Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_field.root") -Force
    
    Pop-Location
    Log "INFO" "GEANT4 simulations completed."
}
else {
    Log "INFO" "Skipping GEANT4 simulations."
}

# Step 2: Process GEANT4 output if AtChem2 is enabled
if ($RUN_ATCHEM2) {
    Log "INFO" "Processing GEANT4 output for AtChem2..."
    
    # Process no-field output
    Log "INFO" "Processing no-field simulation output..."
    $noFieldInput = Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_nofield.root"
    $noFieldOutput = Join-Path -Path $ATCHEM2_DIR -ChildPath "nofield" | Join-Path -ChildPath "input" | Join-Path -ChildPath "photolysis.config"
    
    python "$SCRIPTS_DIR\process_geant4_output.py" --input $noFieldInput --output $noFieldOutput --flux $PROTON_FLUX --plot --output-dir $RESULTS_DIR | Tee-Object -FilePath $GEANT4_LOG
    
    # Copy photolysis file to main directory
    Copy-Item -Path $noFieldOutput -Destination (Join-Path -Path $ATCHEM2_DIR -ChildPath "nofield" | Join-Path -ChildPath "photolysis.config") -Force
    
    # Process with-field output
    Log "INFO" "Processing with-field simulation output..."
    $withFieldInput = Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_field.root"
    $withFieldOutput = Join-Path -Path $ATCHEM2_DIR -ChildPath "withfield" | Join-Path -ChildPath "input" | Join-Path -ChildPath "photolysis.config"
    
    python "$SCRIPTS_DIR\process_geant4_output.py" --input $withFieldInput --output $withFieldOutput --flux $PROTON_FLUX --plot --output-dir $RESULTS_DIR | Tee-Object -Append -FilePath $GEANT4_LOG
    
    # Copy photolysis file to main directory
    Copy-Item -Path $withFieldOutput -Destination (Join-Path -Path $ATCHEM2_DIR -ChildPath "withfield" | Join-Path -ChildPath "photolysis.config") -Force
    
    # Step 3: Generate AtChem2 input files
    Log "INFO" "Generating AtChem2 input files..."
    
    # Generate input files for no-field case
    $noFieldDir = Join-Path -Path $ATCHEM2_DIR -ChildPath "nofield"
    python "$SCRIPTS_DIR\generate_atchem2_input.py" --output-dir $noFieldDir | Tee-Object -FilePath $ATCHEM2_NOFIELD_LOG
    
    # Generate input files for with-field case
    $withFieldDir = Join-Path -Path $ATCHEM2_DIR -ChildPath "withfield"
    python "$SCRIPTS_DIR\generate_atchem2_input.py" --output-dir $withFieldDir | Tee-Object -FilePath $ATCHEM2_WITHFIELD_LOG
    
    Log "INFO" "AtChem2 input files generated."
    
    # Step 4: Run AtChem2 simulations
    Log "INFO" "Running AtChem2 simulations..."
    
    # Check if we should use simulated outputs
    $USE_SIMULATED = $false
    
    # Check if AtChem2 executable exists
    $atchem2Exec = $null
    
    if ($FORCE_SIMULATED) {
        $USE_SIMULATED = $true
        Log "INFO" "Forced use of simulated AtChem2 output."
    } else {
        if (Test-Path (Join-Path -Path $ATCHEM2_DIR -ChildPath "bin" | Join-Path -ChildPath "atchem2.exe")) {
            $atchem2Exec = Join-Path -Path $ATCHEM2_DIR -ChildPath "bin" | Join-Path -ChildPath "atchem2.exe"
            $USE_SIMULATED = $false
        } elseif (Get-Command "atchem2" -ErrorAction SilentlyContinue) {
            $atchem2Exec = "atchem2"
            $USE_SIMULATED = $false
        } else {
            Log "INFO" "AtChem2 executable not found. Using simulated output."
            $USE_SIMULATED = $true
        }
    }
    
    if (-not $USE_SIMULATED) {
        # Run no-field case
        Log "INFO" "Running no-field case..."
        Push-Location $noFieldDir
        & $atchem2Exec | Tee-Object -FilePath $ATCHEM2_NOFIELD_LOG
        Pop-Location
        
        # Run with-field case
        Log "INFO" "Running with-field case..."
        Push-Location $withFieldDir
        & $atchem2Exec | Tee-Object -FilePath $ATCHEM2_WITHFIELD_LOG
        Pop-Location
        
        # If real outputs weren't generated, use simulated ones
        if (-not (Test-Path (Join-Path -Path $noFieldDir -ChildPath "output.csv")) -or -not (Test-Path (Join-Path -Path $withFieldDir -ChildPath "output.csv"))) {
            Log "WARNING" "Real AtChem2 output files not generated. Falling back to simulated outputs."
            $USE_SIMULATED = $true
        } else {
            # Copy real outputs to results directory
            Copy-Item -Path (Join-Path -Path $noFieldDir -ChildPath "output.csv") -Destination (Join-Path -Path $RESULTS_DIR -ChildPath "nofield_output.csv") -Force
            Copy-Item -Path (Join-Path -Path $withFieldDir -ChildPath "output.csv") -Destination (Join-Path -Path $RESULTS_DIR -ChildPath "withfield_output.csv") -Force
        }
    }
    
    if ($USE_SIMULATED) {
        # Generate simulated data for analysis/visualization
        Log "INFO" "Generating simulated AtChem2 output..."
        python "$SCRIPTS_DIR\generate_simulated_output.py" --nofield $noFieldDir --withfield $withFieldDir --output-dir $RESULTS_DIR --days $SIMULATION_DAYS | Tee-Object -FilePath $ATCHEM2_NOFIELD_LOG
        
        # Copy the simulated outputs to the expected locations
        Copy-Item -Path (Join-Path -Path $RESULTS_DIR -ChildPath "nofield_output.csv") -Destination (Join-Path -Path $ATCHEM2_DIR -ChildPath "nofield" | Join-Path -ChildPath "output.csv") -Force
        Copy-Item -Path (Join-Path -Path $RESULTS_DIR -ChildPath "withfield_output.csv") -Destination (Join-Path -Path $ATCHEM2_DIR -ChildPath "withfield" | Join-Path -ChildPath "output.csv") -Force
        
        Log "INFO" "Simulated AtChem2 output generated."
    }
    
    Log "INFO" "AtChem2 simulations completed."
    
    # Step 5: Run electron trajectory analysis if not skipped
    if (-not $SKIP_ELECTRON_ANALYSIS -and (Test-Path (Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_nofield.root")) -and (Test-Path (Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_field.root"))) {
        Log "INFO" "Running electron trajectory analysis..."
        
        $noFieldElectronPath = Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_nofield.root"
        $withFieldElectronPath = Join-Path -Path $RESULTS_DIR -ChildPath "prebioticCosmic_field.root"
        
        python "$SCRIPTS_DIR\analyze_electron_trajectories.py" `
            --nofield-electron $noFieldElectronPath `
            --withfield-electron $withFieldElectronPath `
            --nofield-ion $noFieldElectronPath `
            --withfield-ion $withFieldElectronPath `
            --output-dir $ELECTRON_ANALYSIS_DIR | Tee-Object -FilePath $ELECTRON_ANALYSIS_LOG
            
        Log "INFO" "Electron trajectory analysis completed."
    } elseif ($SKIP_ELECTRON_ANALYSIS) {
        Log "INFO" "Skipping electron trajectory analysis."
    } else {
        Log "WARNING" "Skipping electron trajectory analysis because GEANT4 output files not found."
    }
    
    # Step 6: Analyze chemical results
    Log "INFO" "Analyzing AtChem2 results..."
    
    # Check if output files exist
    $noFieldCsv = Join-Path -Path $ATCHEM2_DIR -ChildPath "nofield" | Join-Path -ChildPath "output.csv"
    $withFieldCsv = Join-Path -Path $ATCHEM2_DIR -ChildPath "withfield" | Join-Path -ChildPath "output.csv"
    
    if ((Test-Path $noFieldCsv) -and (Test-Path $withFieldCsv)) {
        python "$SCRIPTS_DIR\analyze_results.py" --nofield $noFieldCsv --withfield $withFieldCsv --output-dir $ANALYSIS_DIR | Tee-Object -FilePath $ANALYSIS_LOG
        Log "INFO" "AtChem2 results analysis completed."
    } else {
        Log "ERROR" "AtChem2 output files not found. Analysis failed."
        exit 1
    }
}
else {
    Log "INFO" "Skipping AtChem2 simulations and analysis."
}

Log "INFO" "Simulation completed! Logs are available in $LOGS_DIR"
Log "INFO" "Results are available in $RESULTS_DIR and $ANALYSIS_DIR"
if (-not $SKIP_ELECTRON_ANALYSIS) {
    Log "INFO" "Electron trajectory analysis results are available in $ELECTRON_ANALYSIS_DIR"
}
