#!/bin/bash

# This script sets up the Geant4 environment for the project

# Check for custom Geant4 installation first
if [ -f ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh ]; then
    echo "Setting up Geant4 from custom installation..."
    source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh
    export Geant4_DIR=~/Geant4/geant4-v11.2.1-install/lib/Geant4-11.2.1
    echo "Geant4 environment has been set up."
    echo "Use Geant4_DIR=${Geant4_DIR} when running cmake"
    return 0 2>/dev/null || exit 0
fi

# Try to find other common Geant4 installations
for dir in \
    /usr/local/lib/Geant4-* \
    /usr/lib/Geant4-* \
    /opt/Geant4/lib/*; do
    if [ -f "${dir}/Geant4Config.cmake" ]; then
        echo "Found Geant4 installation at: ${dir}"
        export Geant4_DIR="${dir}"
        echo "Geant4 environment has been set up."
        echo "Use Geant4_DIR=${Geant4_DIR} when running cmake"
        return 0 2>/dev/null || exit 0
    fi
done

echo "No Geant4 installation found."
echo "Please install Geant4 following the instructions in the README."
return 1 2>/dev/null || exit 1
