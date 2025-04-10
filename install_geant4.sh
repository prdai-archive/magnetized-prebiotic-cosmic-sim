#!/bin/bash

# Color codes for formatting
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default installation directory
INSTALL_DIR="$HOME/Geant4"
GEANT4_VERSION="11.2.1"

# Function to display help
show_help() {
    echo "Geant4 Installation Script"
    echo "Usage: $0 [options]"
    echo
    echo "Options:"
    echo "  --dir DIR         Installation directory (default: ~/Geant4)"
    echo "  --version X.Y.Z   Geant4 version to install (default: 11.2.1)"
    echo "  --help            Show this help message"
    exit 1
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
    --dir)
        INSTALL_DIR="$2"
        shift 2
        ;;
    --version)
        GEANT4_VERSION="$2"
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

echo -e "${BLUE}Installing Geant4 version ${GEANT4_VERSION} in ${INSTALL_DIR}${NC}"

# Ensure the installation directory exists
mkdir -p "$INSTALL_DIR"
cd "$INSTALL_DIR" || {
    echo -e "${RED}Failed to create or access installation directory${NC}"
    exit 1
}

# Check if necessary tools are installed
command -v cmake >/dev/null 2>&1 || {
    echo -e "${RED}CMake is required but not installed. Installing...${NC}"
    sudo apt-get update && sudo apt-get install -y cmake
}

command -v g++ >/dev/null 2>&1 || {
    echo -e "${RED}G++ is required but not installed. Installing...${NC}"
    sudo apt-get update && sudo apt-get install -y g++
}

# Install dependencies
echo -e "${BLUE}Installing dependencies...${NC}"
sudo apt-get update && sudo apt-get install -y \
    build-essential \
    libexpat1-dev \
    libxerces-c-dev \
    libxmu-dev \
    libmotif-dev \
    libgl1-mesa-dev \
    libglu1-mesa-dev \
    libxt-dev \
    qt5-qmake \
    qtbase5-dev

# Download and extract Geant4
echo -e "${BLUE}Downloading Geant4 ${GEANT4_VERSION}...${NC}"
if [ ! -f "geant4-v${GEANT4_VERSION}.tar.gz" ]; then
    wget "https://geant4-data.web.cern.ch/releases/geant4-v${GEANT4_VERSION}.tar.gz" || {
        echo -e "${RED}Failed to download Geant4${NC}"
        exit 1
    }
fi

if [ ! -d "geant4-v${GEANT4_VERSION}" ]; then
    echo -e "${BLUE}Extracting Geant4...${NC}"
    tar -xzf "geant4-v${GEANT4_VERSION}.tar.gz" || {
        echo -e "${RED}Failed to extract Geant4${NC}"
        exit 1
    }
fi

# Build and install Geant4
BUILD_DIR="${INSTALL_DIR}/geant4-v${GEANT4_VERSION}-build"
INSTALL_PREFIX="${INSTALL_DIR}/geant4-v${GEANT4_VERSION}-install"

mkdir -p "$BUILD_DIR"
cd "$BUILD_DIR" || {
    echo -e "${RED}Failed to create or access build directory${NC}"
    exit 1
}

echo -e "${BLUE}Configuring Geant4...${NC}"
cmake -DCMAKE_INSTALL_PREFIX="$INSTALL_PREFIX" \
    -DGEANT4_INSTALL_DATA=ON \
    -DGEANT4_USE_OPENGL_X11=ON \
    -DGEANT4_USE_QT=ON \
    "${INSTALL_DIR}/geant4-v${GEANT4_VERSION}" || {
    echo -e "${YELLOW}Failed with Qt support. Trying without Qt...${NC}"
    cmake -DCMAKE_INSTALL_PREFIX="$INSTALL_PREFIX" \
        -DGEANT4_INSTALL_DATA=ON \
        -DGEANT4_USE_OPENGL_X11=ON \
        -DGEANT4_USE_QT=OFF \
        "${INSTALL_DIR}/geant4-v${GEANT4_VERSION}" || {
        echo -e "${RED}Configuration failed${NC}"
        exit 1
    }
}

echo -e "${BLUE}Building Geant4 (this may take a while)...${NC}"
CPU_CORES=$(nproc)
make -j"$CPU_CORES" || {
    echo -e "${RED}Build failed${NC}"
    exit 1
}

echo -e "${BLUE}Installing Geant4...${NC}"
make install || {
    echo -e "${RED}Installation failed${NC}"
    exit 1
}

echo -e "${GREEN}Geant4 ${GEANT4_VERSION} installed successfully in ${INSTALL_PREFIX}${NC}"
echo -e "${BLUE}To use this Geant4 installation:${NC}"
echo -e "${YELLOW}source ${INSTALL_PREFIX}/bin/geant4.sh${NC}"
echo
echo -e "${BLUE}When running the simulation, specify:${NC}"
echo -e "${YELLOW}./run_simulation.sh --geant4-dir ${INSTALL_PREFIX}${NC}"
echo
echo -e "${BLUE}Adding setup to your .bashrc${NC}"

# Add to bashrc if not already there
if ! grep -q "geant4-v${GEANT4_VERSION}-install/bin/geant4.sh" "$HOME/.bashrc"; then
    echo "# Geant4 setup" >>"$HOME/.bashrc"
    echo "if [ -f ${INSTALL_PREFIX}/bin/geant4.sh ]; then" >>"$HOME/.bashrc"
    echo "    source ${INSTALL_PREFIX}/bin/geant4.sh" >>"$HOME/.bashrc"
    echo "fi" >>"$HOME/.bashrc"
    echo -e "${GREEN}Geant4 setup added to your .bashrc${NC}"
else
    echo -e "${YELLOW}Geant4 setup already in .bashrc${NC}"
fi

echo -e "${GREEN}Installation complete. Please run:${NC}"
echo -e "${YELLOW}source ${INSTALL_PREFIX}/bin/geant4.sh${NC}"
echo -e "${GREEN}before running the simulation.${NC}"

# Make the script executable
chmod +x "$0"
