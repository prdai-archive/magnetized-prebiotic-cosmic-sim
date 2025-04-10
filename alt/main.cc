#include "DetectorConstruction.hh"
#include "ActionInitialization.hh"
#include "PhysicsList.hh"

#include "G4RunManager.hh" // Single-threaded run manager
#include "G4UImanager.hh"
#include "G4VisExecutive.hh"
#include "G4UIExecutive.hh"
#include "G4SystemOfUnits.hh"
#include "Randomize.hh"

// Add this include for explicit thread control
#include "G4Threading.hh"

#include <getopt.h>

int main(int argc, char **argv)
{
    // Command line options
    double energy = 100.0; // Default energy in MeV
    int nEvents = 1000;    // Default number of events
    bool enableVis = false;
    bool enableMagField = false;
    G4String macroFile = "";

    // Process command line options
    int opt;
    while ((opt = getopt(argc, argv, "e:n:vbm:")) != -1)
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
        default:
            fprintf(stderr, "Usage: %s [-e energy(MeV)] [-n events] [-v] [-b macro] [-m magField(0/1)]\n", argv[0]);
            return 1;
        }
    }

    // Print configuration
    G4cout << "Running simulation with:" << G4endl;
    G4cout << "  Energy: " << energy << " MeV" << G4endl;
    G4cout << "  Events: " << nEvents << G4endl;
    G4cout << "  Magnetic field: " << (enableMagField ? "enabled" : "disabled") << G4endl;

    // Use G4Random to set seeds
    G4Random::setTheEngine(new CLHEP::RanecuEngine);
    G4Random::setTheSeed(time(NULL));

    // Explicitly disable threading if visualization is enabled
    // This helps prevent segmentation faults with visualization
    if (enableVis || !macroFile.empty())
    {
        G4Threading::G4SetThreadId(G4Threading::MASTER_ID);
    }

    // Create the Run Manager (single-threaded for debugging)
    G4RunManager *runManager = new G4RunManager();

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

    // Disable multi-threading in all UI modes
    UImanager->ApplyCommand("/run/numberOfThreads 1");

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
    }

    // Job termination
    delete runManager;
    return 0;
}
