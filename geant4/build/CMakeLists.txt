cmake_minimum_required(VERSION 3.16...3.21)
project(MagnetizedPrebiotiCosmicSim)

# Add debug information to build
set(CMAKE_BUILD_TYPE Debug)
set(CMAKE_CXX_FLAGS_DEBUG "${CMAKE_CXX_FLAGS_DEBUG} -g3 -O0")

# Provide more helpful error message for Geant4
message(STATUS "Looking for Geant4...")
find_package(Geant4 QUIET)
if(NOT Geant4_FOUND)
  message(STATUS "Geant4 not found with default settings.")
  message(STATUS "You might need to set Geant4_DIR to point to the directory containing Geant4Config.cmake")
  message(STATUS "Example: cmake -DGeant4_DIR=/path/to/Geant4/lib ..")
  message(STATUS "Now trying to find Geant4 in common locations...")
  
  # Try common installation locations
  foreach(dir IN ITEMS 
      "$ENV{HOME}/Geant4/geant4-v11.2.1-install/lib/Geant4-11.2.1"
      "$ENV{HOME}/Geant4/install/lib/Geant4-11.2.1"
      "$ENV{HOME}/Geant4/install/lib/Geant4-11.1.0"
      "$ENV{HOME}/Geant4/install/lib/Geant4-11.0.0"
      "/usr/local/lib/Geant4-11.2.1" 
      "/usr/local/lib/Geant4-11.1.0" 
      "/usr/local/lib/Geant4-11.0.0" 
      "/usr/local/lib/Geant4" 
      "/usr/lib/Geant4-11.2.1"
      "/usr/lib/Geant4-11.1.0"
      "/usr/lib/Geant4-11.0.0"
      "/usr/lib/Geant4"
      "/opt/Geant4/lib")
    if(EXISTS "${dir}/Geant4Config.cmake")
      message(STATUS "Found potential Geant4 installation at: ${dir}")
      set(Geant4_DIR "${dir}")
      break()
    endif()
  endforeach()
  
  # Try again with the potential location
  if(Geant4_DIR)
    find_package(Geant4 REQUIRED ui_all vis_all)
  else()
    # If we get here, we need to require Geant4 which will produce the standard error
    find_package(Geant4 REQUIRED ui_all vis_all)
  endif()
else()
  # Make sure we have the UI and visualization components
  find_package(Geant4 REQUIRED ui_all vis_all)
endif()

# Include Geant4 headers
include(${Geant4_USE_FILE})

# Locate sources and headers for this project
file(GLOB sources ${PROJECT_SOURCE_DIR}/src/*.cc)
file(GLOB headers ${PROJECT_SOURCE_DIR}/include/*.hh)

# Add the executable and link it to the Geant4 libraries
add_executable(prebioticCosmic ${sources} ${headers})
target_include_directories(prebioticCosmic PRIVATE ${PROJECT_SOURCE_DIR}/include)
target_link_libraries(prebioticCosmic ${Geant4_LIBRARIES})

# Install the executable
install(TARGETS prebioticCosmic DESTINATION bin)

# Copy macro files to build directory
file(GLOB MACRO_FILES "*.mac")
foreach(_macroFile ${MACRO_FILES})
  get_filename_component(_macroFileName ${_macroFile} NAME)
  configure_file(
    ${_macroFile}
    ${PROJECT_BINARY_DIR}/${_macroFileName}
    COPYONLY
    )
endforeach()
