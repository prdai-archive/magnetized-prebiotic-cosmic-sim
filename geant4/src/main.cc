#include "DetectorConstruction.hh"
#include "ActionInitialization.hh"
#include "PhysicsList.hh"

// Replace single-threaded run manager with multi-threaded version
#include "G4MTRunManager.hh" // Multi-threaded run manager
#include "G4RunManager.hh"   // Keep this for fallback to single-threaded
#include "G4UImanager.hh"
#include "G4VisExecutive.hh"
#include "G4UIExecutive.hh"
#include "G4SystemOfUnits.hh"
#include "Randomize.hh"

// Add this include for explicit thread control
#include "G4Threading.hh"
// Add include for analysis manager
#include "G4AnalysisManager.hh"

#include <getopt.h>
#include <thread> // For getting hardware concurrency

int main(int argc, char **argv)
{
    // Command line options
    double energy = 2000.0; // Default energy in MeV
    int nEvents = 100;    // Default number of events
    bool enableVis = false;
    bool enableMagField = false;
    G4String macroFile = "";
    int nThreads = 6; // Default to number of CPU cores

    // Process command line options
    int opt;
    while ((opt = getopt(argc, argv, "e:n:vbm:t:")) != -1)
    {
        switch (opt)
        {
        case 'e':
            energy = atof(optarg);
            break;
        case 'n':
            nEvents = atoi(optarg);
            break;
        case 'v':
            enableVis = true;
            break;
        case 'b':
            // When -b flag is provided, also use the next argument as the macro file
            if (optind < argc && argv[optind][0] != '-')
            {
                macroFile = argv[optind++];
            }
            break;
        case 'm':
            enableMagField = atoi(optarg) != 0;
            break;
        case 't':
            nThreads = atoi(optarg);
            break;
        default:
            fprintf(stderr, "Usage: %s [-e energy(MeV)] [-n events] [-v] [-b macro] [-m magField(0/1)] [-t threads]\n", argv[0]);
            return 1;
        }
    }

    // Ensure at least 1 thread
    if (nThreads < 1)
        nThreads = 1;

    // Print configuration
    G4cout << "Running simulation with:" << G4endl;
    G4cout << "  Energy: " << energy << " MeV" << G4endl;
    G4cout << "  Events: " << nEvents << G4endl;
    G4cout << "  Magnetic field: " << (enableMagField ? "enabled" : "disabled") << G4endl;
    G4cout << "  Threads: " << nThreads << G4endl;

    // Use G4Random to set seeds
    G4Random::setTheEngine(new CLHEP::RanecuEngine);
    G4Random::setTheSeed(time(NULL));

    // Create appropriate run manager based on mode
    G4RunManager *runManager = nullptr;

    // Use single-threaded mode for visualization or if only one thread requested
    if (enableVis || nThreads == 1 || !macroFile.empty())
    {
        G4cout << "Using single-threaded mode" << G4endl;
        // Explicitly disable threading if visualization is enabled
        G4Threading::G4SetThreadId(G4Threading::MASTER_ID);
        runManager = new G4RunManager();
    }
    else
    {
        G4cout << "Using multi-threaded mode with " << nThreads << " threads" << G4endl;
        G4MTRunManager *mtRunManager = new G4MTRunManager();
        mtRunManager->SetNumberOfThreads(nThreads);
        runManager = mtRunManager;
    }

    // Set mandatory initialization classes
    runManager->SetUserInitialization(new DetectorConstruction(enableMagField));
    runManager->SetUserInitialization(new PhysicsList());
    runManager->SetUserInitialization(new ActionInitialization(energy));

    // Initialize G4 kernel
    runManager->Initialize();

    // Get the pointer to the UI manager
    G4UImanager *UImanager = G4UImanager::GetUIpointer();

    // Set additional UI commands for verbosity
    UImanager->ApplyCommand("/run/verbose 1");
    UImanager->ApplyCommand("/event/verbose 0");
    UImanager->ApplyCommand("/tracking/verbose 0");

    if (!macroFile.empty())
    {
        // Batch mode - process macro file
        G4String command = "/control/execute " + macroFile;
        UImanager->ApplyCommand(command);
    }
    else if (enableVis)
    {
        // Interactive mode with visualization
        G4VisManager *visManager = new G4VisExecutive;
        visManager->Initialize();
        G4UIExecutive *ui = new G4UIExecutive(argc, argv);
        UImanager->ApplyCommand("/control/execute init_vis.mac");
        ui->SessionStart();
        delete ui;
        delete visManager;
    }
    else
    {
        // Just run n events directly
        runManager->BeamOn(nEvents);
        // Ensure everything is cleaned up
        if (G4AnalysisManager::Instance()) {
            G4AnalysisManager::Instance()->CloseFile(true);
            delete G4AnalysisManager::Instance();
        }
        // Force immediate program exit after run completion
        std::exit(0);
    }

    // Job termination
    delete runManager;
    return 0;
}
