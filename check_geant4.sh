#!/bin/bash
# Script to check if GEANT4 is properly installed and configured

echo "Checking GEANT4 installation..."

# Check if geant4-config is available
if command -v geant4-config &>/dev/null; then
    echo "✓ geant4-config found"
    echo "GEANT4 version: $(geant4-config --version)"
    echo "GEANT4 prefix: $(geant4-config --prefix)"
    echo "GEANT4 includes: $(geant4-config --include-dir)"
    echo "GEANT4 libs: $(geant4-config --libs)"
    exit 0
else
    echo "✗ geant4-config not found in PATH"

    # Check for environment variables
    if [ -n "$G4INSTALL" ]; then
        echo "✓ G4INSTALL is set: $G4INSTALL"
    else
        echo "✗ G4INSTALL environment variable not set"
    fi

    if [ -n "$G4SYSTEM" ]; then
        echo "✓ G4SYSTEM is set: $G4SYSTEM"
    else
        echo "✗ G4SYSTEM environment variable not set"
    fi

    # Check common GEANT4 installation paths
    COMMON_PATHS=(
        "/usr/local/geant4"
        "/opt/geant4"
        "/usr/local/bin/geant4-config"
        "$HOME/geant4"
        "/usr/bin/geant4-config"
    )

    for path in "${COMMON_PATHS[@]}"; do
        if [ -e "$path" ]; then
            echo "Found potential GEANT4 installation at: $path"
        fi
    done

    echo ""
    echo "GEANT4 appears to be not properly installed or configured."
    echo "Please ensure GEANT4 is installed and the environment is properly set up."
    echo "You may need to run one of the following:"
    echo "  source /path/to/geant4/bin/geant4.sh"
    echo "  source /path/to/geant4/share/Geant4-*/geant4make/geant4make.sh"

    exit 1
fi
