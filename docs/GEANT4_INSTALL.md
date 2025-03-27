# Detailed Geant4 Installation Guide

This guide provides comprehensive instructions for installing Geant4 on various platforms.

## Ubuntu/Debian Installation

### Prerequisites

Install the required dependencies:

```bash
sudo apt update
sudo apt install -y build-essential cmake libexpat1-dev libxerces-c-dev \
  libxmu-dev libmotif-dev libgl1-mesa-dev libglu1-mesa-dev libxt-dev
```

For visualization support, you may also want to install:

```bash
sudo apt install -y qtbase5-dev qt5-qmake
```

### Download and Extract

```bash
mkdir -p ~/Geant4
cd ~/Geant4
wget https://geant4-data.web.cern.ch/releases/geant4-v11.2.1.tar.gz
tar -xzf geant4-v11.2.1.tar.gz
```

### Configure, Build and Install

```bash
mkdir -p geant4-v11.2.1-build
cd geant4-v11.2.1-build

# Basic configuration
cmake -DCMAKE_INSTALL_PREFIX=~/Geant4/geant4-v11.2.1-install \
      -DGEANT4_INSTALL_DATA=ON \
      -DGEANT4_USE_OPENGL_X11=ON \
      -DGEANT4_USE_QT=ON \
      ../geant4-v11.2.1

# For systems with limited resources, you may want to disable Qt support:
# cmake -DCMAKE_INSTALL_PREFIX=~/Geant4/geant4-v11.2.1-install \
#      -DGEANT4_INSTALL_DATA=ON \
#      -DGEANT4_USE_OPENGL_X11=ON \
#      -DGEANT4_USE_QT=OFF \
#      ../geant4-v11.2.1

# Compile (adjust -j based on your number of CPU cores)
make -j4

# Install
make install
```

### Set Up the Environment

After installation, you need to set up the environment variables:

```bash
source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh
```

To make this permanent, add it to your `.bashrc` file:

```bash
echo 'source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh' >> ~/.bashrc
```

## CentOS/Fedora/RHEL Installation

### Prerequisites

```bash
sudo dnf install -y gcc gcc-c++ make cmake expat-devel xerces-c-devel \
  libXmu-devel motif-devel mesa-libGL-devel mesa-libGLU-devel libXt-devel
```

For visualization:

```bash
sudo dnf install -y qt5-qtbase-devel
```

The rest of the steps are the same as for Ubuntu/Debian.

## macOS Installation

### Using Homebrew

```bash
brew install geant4
```

### Building from Source

1. Install XCode and Command Line Tools
2. Install dependencies with Homebrew:

```bash
brew install cmake xerces-c qt@5
```

Follow the same download, build and install steps as for Linux, but with macOS-specific options:

```bash
cmake -DCMAKE_INSTALL_PREFIX=~/Geant4/geant4-v11.2.1-install \
      -DGEANT4_INSTALL_DATA=ON \
      -DGEANT4_USE_QT=ON \
      ../geant4-v11.2.1
```

## Verifying the Installation

To verify your Geant4 installation:

1. Source the environment script:

   ```bash
   source ~/Geant4/geant4-v11.2.1-install/bin/geant4.sh
   ```

2. Try running a basic example:
   ```bash
   cd ~/Geant4/geant4-v11.2.1-install/share/Geant4-11.2.1/examples/basic/B1
   mkdir build
   cd build
   cmake ..
   make
   ./exampleB1
   ```

You should see a GUI window appear if visualization is properly configured.

## Using Geant4 in CMake Projects

To use Geant4 in your CMake projects, add the following to your CMakeLists.txt:

```cmake
find_package(Geant4 REQUIRED ui_all vis_all)
include(${Geant4_USE_FILE})
target_link_libraries(YourTarget ${Geant4_LIBRARIES})
```

When running CMake, you may need to specify the Geant4_DIR:

```bash
cmake -DGeant4_DIR=~/Geant4/geant4-v11.2.1-install/lib/Geant4-11.2.1 ..
```

## Troubleshooting

### Common Issues

1. **Cannot find Geant4Config.cmake**:

   - Make sure you're pointing to the correct directory with `-DGeant4_DIR`
   - The Geant4Config.cmake file is typically in the lib/Geant4-X.Y.Z directory

2. **Missing data files**:

   - Use `-DGEANT4_INSTALL_DATA=ON` during CMake configuration
   - Manually download data files from https://geant4.web.cern.ch/download/

3. **Visualization issues**:
   - Check that you built with `-DGEANT4_USE_OPENGL_X11=ON`
   - Ensure your system has the necessary graphics libraries

For more help, consult the official documentation:
https://geant4-userdoc.web.cern.ch/UsersGuides/InstallationGuide/html/
