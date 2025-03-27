# Geant4 Quick Start Guide

This document provides a quick way to get Geant4 running for the simulation.

## Option 1: Automatic Installation (Recommended)

We've provided an automatic installation script that will install Geant4 with all required dependencies.

```bash
# Run the installation script
./install_geant4.sh

# Source the environment setup script
source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh

# Run the simulation with the installed Geant4
./run_simulation.sh --geant4-dir ~/Geant4/geant4-v11.2.1-install
```

The installation may take some time (20-60 minutes depending on your system), as it involves downloading, compiling, and installing Geant4 and its data libraries.

## Option 2: Skip Geant4 Simulation

If you don't need to run the Geant4 simulation part and just want to use existing data:

```bash
./run_simulation.sh --no-geant4
```

## Option 3: Manual Installation

If you prefer to install Geant4 manually, follow these steps:

1. Install prerequisites:

   ```bash
   sudo apt update
   sudo apt install -y build-essential cmake libexpat1-dev libxerces-c-dev \
     libxmu-dev libmotif-dev libgl1-mesa-dev libglu1-mesa-dev libxt-dev \
     qtbase5-dev qt5-qmake
   ```

2. Download and extract Geant4:

   ```bash
   mkdir -p ~/Geant4
   cd ~/Geant4
   wget https://geant4-data.web.cern.ch/releases/geant4-v11.2.1.tar.gz
   tar -xzf geant4-v11.2.1.tar.gz
   ```

3. Configure, build and install:

   ```bash
   mkdir -p geant4-v11.2.1-build
   cd geant4-v11.2.1-build

   cmake -DCMAKE_INSTALL_PREFIX=~/Geant4/geant4-v11.2.1-install \
         -DGEANT4_INSTALL_DATA=ON \
         -DGEANT4_USE_OPENGL_X11=ON \
         -DGEANT4_USE_QT=ON \
         ../geant4-v11.2.1

   # Compile (adjust -j based on your number of CPU cores)
   make -j$(nproc)

   # Install
   make install
   ```

4. Set up the environment:

   ```bash
   source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh
   ```

5. Run the simulation specifying the Geant4 directory:
   ```bash
   ./run_simulation.sh --geant4-dir ~/Geant4/geant4-v11.2.1-install
   ```

## Troubleshooting

1. If you see errors about missing data files, ensure you built with `-DGEANT4_INSTALL_DATA=ON`

2. If you still have issues finding Geant4, add the following to your `.bashrc`:

   ```bash
   export Geant4_DIR=~/Geant4/geant4-v11.2.1-install/lib/Geant4-11.2.1
   ```

3. Check our detailed installation guide: [GEANT4_INSTALL.md](GEANT4_INSTALL.md)
