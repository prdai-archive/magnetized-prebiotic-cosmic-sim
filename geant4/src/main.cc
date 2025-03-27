#include "DetectorConstruction.hh"
#include "PhysicsList.hh"
#include "PrimaryGeneratorAction.hh"
#include "RunAction.hh"
#include "EventAction.hh"
#include "SteppingAction.hh"

#include "G4RunManagerFactory.hh"
#include "G4UImanager.hh"
#include "G4UIcommand.hh"
#include "G4VisExecutive.hh"
#include "G4UIExecutive.hh"
#include "G4SystemOfUnits.hh"

// Function to print usage instructions
void PrintUsage()
{
    G4cerr << "Usage: prebioticCosmic [options] [macro]" << G4endl;
    G4cerr << "Options:" << G4endl;
    G4cerr << "  -m   Enable magnetic field (default: disabled)" << G4endl;
    G4cerr << "  -e   Set primary proton energy in MeV (default: 100 MeV)" << G4endl;
    G4cerr << "  -h   Show this help message" << G4endl;
}

int main(int argc, char **argv)
{
    // Parse command line arguments
    G4bool enableUI = false;
    G4bool enableVis = false;
    G4bool enableMagField = false;
    G4double energy = 100.0 * MeV;
    G4String macroFile = "";

    for (G4int i = 1; i < argc; i++)
    {
        if (G4String(argv[i]) == "-m")
        {
            enableMagField = true;
        }
        else if (G4String(argv[i]) == "-e" && i + 1 < argc)
        {
            energy = G4UIcommand::ConvertToDouble(argv[++i]) * MeV;
        }
        else if (G4String(argv[i]) == "-h")
        {
            PrintUsage();
            return 0;
        }
        else if (G4String(argv[i]) == "-ui")
        {
            enableUI = true;
        }
        else
        {
            // Assume it's a macro filename
            macroFile = argv[i];
        }
    }

    // Detect batch mode based on macroFile
    if (macroFile == "")
        enableUI = true;

    // Create the run manager
    auto *runManager = G4RunManagerFactory::CreateRunManager();

    // Set mandatory initialization classes
    runManager->SetUserInitialization(new DetectorConstruction(enableMagField));
    runManager->SetUserInitialization(new PhysicsList());

    // Set primary generator action
    auto primaryGenerator = new PrimaryGeneratorAction();
    primaryGenerator->SetEnergy(energy);
    runManager->SetUserAction(primaryGenerator);

    // Set user actions
    auto runAction = new RunAction();
    runManager->SetUserAction(runAction);

    auto eventAction = new EventAction(runAction);
    runManager->SetUserAction(eventAction);

    auto steppingAction = new SteppingAction(runAction);
    runManager->SetUserAction(steppingAction);

    // Initialize G4 kernel
    runManager->Initialize();

    // Initialize visualization
    G4VisManager *visManager = nullptr;
    if (enableUI || enableVis)
    {
        visManager = new G4VisExecutive;
        visManager->Initialize();
    }

    // Get the UI manager
    G4UImanager *UImanager = G4UImanager::GetUIpointer();

    if (enableUI)
    {
        // Interactive mode
        G4UIExecutive *ui = new G4UIExecutive(argc, argv);

        if (enableVis)
        {
            UImanager->ApplyCommand("/control/execute init_vis.mac");
        }

        // Check if macro file was provided
        if (macroFile != "")
        {
            G4String command = "/control/execute " + macroFile;
            UImanager->ApplyCommand(command);
        }

        ui->SessionStart();
        delete ui;
    }
    else
    {
        // Batch mode
        G4String command = "/control/execute " + macroFile;
        UImanager->ApplyCommand(command);
    }

    // Job termination
    delete visManager;
    delete runManager;

    return 0;
}
