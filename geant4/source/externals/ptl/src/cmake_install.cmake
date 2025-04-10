# Install script for directory: /home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/src

# Set the install prefix
if(NOT DEFINED CMAKE_INSTALL_PREFIX)
  set(CMAKE_INSTALL_PREFIX "/home/iruka/Geant4/geant4-v11.2.1-install")
endif()
string(REGEX REPLACE "/$" "" CMAKE_INSTALL_PREFIX "${CMAKE_INSTALL_PREFIX}")

# Set the install configuration name.
if(NOT DEFINED CMAKE_INSTALL_CONFIG_NAME)
  if(BUILD_TYPE)
    string(REGEX REPLACE "^[^A-Za-z0-9_]+" ""
           CMAKE_INSTALL_CONFIG_NAME "${BUILD_TYPE}")
  else()
    set(CMAKE_INSTALL_CONFIG_NAME "Release")
  endif()
  message(STATUS "Install configuration: \"${CMAKE_INSTALL_CONFIG_NAME}\"")
endif()

# Set the component getting installed.
if(NOT CMAKE_INSTALL_COMPONENT)
  if(COMPONENT)
    message(STATUS "Install component: \"${COMPONENT}\"")
    set(CMAKE_INSTALL_COMPONENT "${COMPONENT}")
  else()
    set(CMAKE_INSTALL_COMPONENT)
  endif()
endif()

# Install shared libraries without execute permission?
if(NOT DEFINED CMAKE_INSTALL_SO_NO_EXE)
  set(CMAKE_INSTALL_SO_NO_EXE "1")
endif()

# Is this installation the result of a crosscompile?
if(NOT DEFINED CMAKE_CROSSCOMPILING)
  set(CMAKE_CROSSCOMPILING "FALSE")
endif()

# Set default install directory permissions.
if(NOT DEFINED CMAKE_OBJDUMP)
  set(CMAKE_OBJDUMP "/usr/bin/objdump")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Development" OR NOT CMAKE_INSTALL_COMPONENT)
  foreach(file
      "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/libG4ptl.so.2.3.3"
      "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/libG4ptl.so.2"
      )
    if(EXISTS "${file}" AND
       NOT IS_SYMLINK "${file}")
      file(RPATH_CHECK
           FILE "${file}"
           RPATH "")
    endif()
  endforeach()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib" TYPE SHARED_LIBRARY MESSAGE_LAZY FILES
    "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/BuildProducts/lib/libG4ptl.so.2.3.3"
    "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/BuildProducts/lib/libG4ptl.so.2"
    )
  foreach(file
      "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/libG4ptl.so.2.3.3"
      "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/libG4ptl.so.2"
      )
    if(EXISTS "${file}" AND
       NOT IS_SYMLINK "${file}")
      if(CMAKE_INSTALL_DO_STRIP)
        execute_process(COMMAND "/usr/bin/strip" "${file}")
      endif()
    endif()
  endforeach()
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Development" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib" TYPE SHARED_LIBRARY MESSAGE_LAZY FILES "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/BuildProducts/lib/libG4ptl.so")
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Development" OR NOT CMAKE_INSTALL_COMPONENT)
  if(EXISTS "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/cmake/Geant4/PTL/PTLTargets.cmake")
    file(DIFFERENT _cmake_export_file_changed FILES
         "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/cmake/Geant4/PTL/PTLTargets.cmake"
         "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/source/externals/ptl/src/CMakeFiles/Export/02afe429609f391c56380d1a7ff6309e/PTLTargets.cmake")
    if(_cmake_export_file_changed)
      file(GLOB _cmake_old_config_files "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/cmake/Geant4/PTL/PTLTargets-*.cmake")
      if(_cmake_old_config_files)
        string(REPLACE ";" ", " _cmake_old_config_files_text "${_cmake_old_config_files}")
        message(STATUS "Old export file \"$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/cmake/Geant4/PTL/PTLTargets.cmake\" will be replaced.  Removing files [${_cmake_old_config_files_text}].")
        unset(_cmake_old_config_files_text)
        file(REMOVE ${_cmake_old_config_files})
      endif()
      unset(_cmake_old_config_files)
    endif()
    unset(_cmake_export_file_changed)
  endif()
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/cmake/Geant4/PTL" TYPE FILE MESSAGE_LAZY FILES "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/source/externals/ptl/src/CMakeFiles/Export/02afe429609f391c56380d1a7ff6309e/PTLTargets.cmake")
  if(CMAKE_INSTALL_CONFIG_NAME MATCHES "^([Rr][Ee][Ll][Ee][Aa][Ss][Ee])$")
    file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/cmake/Geant4/PTL" TYPE FILE MESSAGE_LAZY FILES "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/source/externals/ptl/src/CMakeFiles/Export/02afe429609f391c56380d1a7ff6309e/PTLTargets-release.cmake")
  endif()
endif()

if(CMAKE_INSTALL_COMPONENT STREQUAL "Development" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/include/Geant4/PTL" TYPE FILE MESSAGE_LAZY FILES
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/AutoLock.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Backtrace.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Globals.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/JoinFunction.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/PTL.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Singleton.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/TBBTaskGroup.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Task.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/TaskGroup.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/TaskManager.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/TaskRunManager.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/TaskSubQueue.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/ThreadData.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/ThreadPool.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Threading.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Timer.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Types.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/UserTaskQueue.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/Utility.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/VTask.hh"
    "/home/iruka/Geant4/geant4-v11.2.1/source/externals/ptl/include/PTL/VUserTaskQueue.hh"
    "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/source/externals/ptl/src/PTL/Config.hh"
    "/mnt/i/magnetized-prebiotic-cosmic-sim/geant4/source/externals/ptl/src/PTL/Version.hh"
    )
endif()

