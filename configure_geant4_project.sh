#!/bin/bash
# filepath: /home/ranuga/Programming/Projects/All/magnetized-prebiotic-cosmic-sim/configure_geant4_project.sh

# Navigate to the build directory
mkdir -p geant4/build
cd geant4/build || exit

# Check for user-provided Geant4 directory
if [ -n "$1" ]; then
    GEANT4_DIR=$1
    echo "Using provided Geant4 directory: $GEANT4_DIR"
    cmake -DGeant4_DIR="$GEANT4_DIR" ..
else
    # Try to find Geant4 automatically
    echo "No Geant4 directory provided, trying to find it automatically..."

    # Common locations for Geant4Config.cmake
    for dir in /usr/local/lib/Geant4* /usr/lib/Geant4* /opt/Geant4*/lib* ~/Geant4*/lib*; do
        if [ -f "$dir/Geant4Config.cmake" ]; then
            echo "Found Geant4 at: $dir"
            cmake -DGeant4_DIR="$dir" ..
            break
        fi
    done

    # If we got here without finding Geant4, try the default CMake command
    if [ $? -ne 0 ]; then
        echo "Could not find Geant4 automatically. Trying default CMake configuration..."
        cmake ..
    fi
fi

# If cmake was successful, build the project
if [ $? -eq 0 ]; then
    echo "Configuration successful. Building project..."
    make -j4
else
    echo "Configuration failed. Please make sure Geant4 is installed and try again."
    echo "You can run this script with the path to your Geant4 config directory:"
    echo "  ./configure_geant4_project.sh /path/to/Geant4/lib"
fi
