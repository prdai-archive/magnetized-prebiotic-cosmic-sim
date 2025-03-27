#!/bin/bash

echo "Searching for Geant4 installation..."

# Check for Geant4 in common locations
GEANT4_FOUND=false

# Check for the custom installation
if [ -f ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh ]; then
    echo "✓ Found custom Geant4 installation at ~/Geant4/geant4-v11.2.1-install"
    echo "  Use: source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh"
    echo "  Set Geant4_DIR=~/Geant4/geant4-v11.2.1-install/lib/Geant4-11.2.1"
    GEANT4_FOUND=true
fi

# Check system installations - different potential locations
for dir in \
    /usr/local/lib/Geant4-* \
    /usr/lib/Geant4-* \
    /opt/Geant4/lib/* \
    /usr/local/share/Geant4-* \
    /usr/share/Geant4-*; do
    if [ -f "${dir}/Geant4Config.cmake" ]; then
        echo "✓ Found Geant4 installation at: ${dir}"
        echo "  Set Geant4_DIR=${dir} when running cmake"
        GEANT4_FOUND=true
    fi
done

# Check if geant4-config is in PATH
if command -v geant4-config &>/dev/null; then
    GEANT4_VERSION=$(geant4-config --version)
    echo "✓ Found Geant4 version ${GEANT4_VERSION} in PATH"
    GEANT4_FOUND=true
fi

if [ "$GEANT4_FOUND" = false ]; then
    echo "❌ No Geant4 installation detected in common locations."
    echo ""
    echo "Installation instructions:"
    echo ""
    echo "1. Install prerequisites:"
    echo "   sudo apt update"
    echo "   sudo apt install -y build-essential cmake libexpat1-dev libxerces-c-dev \\"
    echo "     libxmu-dev libmotif-dev libgl1-mesa-dev libglu1-mesa-dev libxt-dev"
    echo ""
    echo "2. Build from source:"
    echo "   mkdir -p ~/Geant4"
    echo "   cd ~/Geant4"
    echo "   wget https://geant4-data.web.cern.ch/releases/geant4-v11.2.1.tar.gz"
    echo "   tar -xzf geant4-v11.2.1.tar.gz"
    echo "   mkdir -p geant4-v11.2.1-build"
    echo "   cd geant4-v11.2.1-build"
    echo "   cmake -DCMAKE_INSTALL_PREFIX=~/Geant4/geant4-v11.2.1-install \\"
    echo "         -DGEANT4_INSTALL_DATA=ON \\"
    echo "         -DGEANT4_USE_OPENGL_X11=ON \\"
    echo "         -DGEANT4_USE_QT=OFF \\"
    echo "         ../geant4-v11.2.1"
    echo "   make -j4"
    echo "   make install"
    echo ""
    echo "3. After installation, set up the environment:"
    echo "   source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh"
    echo ""
    echo "For more information: https://geant4-userdoc.web.cern.ch/UsersGuides/InstallationGuide/html/"
fi
