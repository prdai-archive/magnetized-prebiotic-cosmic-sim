#!/bin/bash
# Script to configure and build the GEANT4 simulation project

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &>/dev/null && pwd)"
GEANT4_DIR="$SCRIPT_DIR/geant4"
GEANT4_BUILD_DIR="$SCRIPT_DIR/geant4/build"
GEANT4_SRC_DIR="$SCRIPT_DIR/geant4/src"
GEANT4_INCLUDE_DIR="$SCRIPT_DIR/geant4/include"

echo "Configuring GEANT4 project..."

# Ensure the build directory exists
mkdir -p "$GEANT4_BUILD_DIR"

# Copy the run_simulation.mac file to the build directory
if [ -f "$GEANT4_DIR/run_simulation.mac" ]; then
    echo "Copying run_simulation.mac to build directory..."
    cp "$GEANT4_DIR/run_simulation.mac" "$GEANT4_BUILD_DIR/"
else
    echo "Warning: run_simulation.mac not found in $GEANT4_DIR"
    # Create a default one
    echo "Creating default run_simulation.mac..."
    cat >"$GEANT4_BUILD_DIR/run_simulation.mac" <<'EOF'
# Macro for prebioticCosmic simulation
/run/initialize
/run/beamOn 100
EOF
    echo "Created default run_simulation.mac in $GEANT4_BUILD_DIR"
fi

# Copy init_vis.mac if it exists
if [ -f "$GEANT4_DIR/init_vis.mac" ]; then
    echo "Copying init_vis.mac to build directory..."
    cp "$GEANT4_DIR/init_vis.mac" "$GEANT4_BUILD_DIR/"
fi

# Navigate to build directory
cd "$GEANT4_BUILD_DIR" || exit 1

# Check if cmake is installed
if ! command -v cmake &>/dev/null; then
    echo "Error: cmake not found. Please install cmake."
    exit 1
fi

# Check if the Geant4 environment is set up
if [ -z "$G4INSTALL" ]; then
    echo "Warning: GEANT4 environment not detected."
    echo "You may need to source your Geant4 environment setup script before building."
    echo "For example: source /path/to/geant4/bin/geant4.sh"
fi

# Run CMake to configure the project
echo "Running CMake to configure the project..."
cmake -S "$GEANT4_DIR" -B "$GEANT4_BUILD_DIR"
if [ $? -ne 0 ]; then
    echo "Error: CMake configuration failed."
    exit 1
fi

# Build the project
echo "Building the GEANT4 project..."
cmake --build "$GEANT4_BUILD_DIR" -- -j$(nproc)
if [ $? -ne 0 ]; then
    echo "Error: Build failed."
    exit 1
fi

echo "GEANT4 project configured and built successfully."
echo "You can now run the simulation with ./run_simulation.sh"

# Make the script executable
chmod +x "$SCRIPT_DIR/configure_geant4_project.sh"
