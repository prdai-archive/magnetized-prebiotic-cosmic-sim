#include "RunAction.hh"
#include "DetectorConstruction.hh"

#include "G4Run.hh"
#include "G4RunManager.hh"
#include "G4UnitsTable.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"

RunAction::RunAction()
    : G4UserRunAction(),
      fOutputFilename("prebioticCosmic")
{
    // Create analysis manager
    auto analysisManager = G4AnalysisManager::Instance();

    // Set output format to ROOT
    analysisManager->SetVerboseLevel(1);

    // Create histograms for tracking ionization and energy deposition by altitude

    // Histogram for ionization altitude distribution (-5 to 5 km range)
    analysisManager->CreateH1("IonAltitude", "Ionization altitude distribution", 100, -5.0, 5.0);

    // Specialized histogram for ionizations in prebiotic atmosphere
    analysisManager->CreateH1("PrebioticIonAltitude", "Prebiotic Air ionization events", 100, -5.0, 5.0);

    // 2D histogram for energy deposition vs altitude
    analysisManager->CreateH2("EnergyVsAlt", "Energy deposition vs altitude",
                              100, -5.0, 5.0,    // altitude in km
                              100, 0.0, 1000.0); // energy in keV

    // Create ntuple for detailed ionization data
    analysisManager->CreateNtuple("IonizationEvents", "Ionization Data");
    analysisManager->CreateNtupleDColumn("EventID");
    analysisManager->CreateNtupleDColumn("X_m");      // X position in meters
    analysisManager->CreateNtupleDColumn("Y_m");      // Y position in meters
    analysisManager->CreateNtupleDColumn("Z_m");      // Z position (altitude) in meters
    analysisManager->CreateNtupleDColumn("Edep_keV"); // Energy deposition in keV
    analysisManager->FinishNtuple();
}

RunAction::~RunAction()
{
    // We shouldn't delete the G4AnalysisManager here, as it's a singleton
}

void RunAction::BeginOfRunAction(const G4Run *run)
{
    // Inform the runManager to save random number seed
    G4RunManager::GetRunManager()->SetRandomNumberStore(false);

    // Get analysis manager
    auto analysisManager = G4AnalysisManager::Instance();

    // Check if magnetic field is enabled and append to filename
    const DetectorConstruction *detConstruction =
        static_cast<const DetectorConstruction *>(G4RunManager::GetRunManager()->GetUserDetectorConstruction());

    G4bool fieldEnabled = detConstruction->GetMagField();
    G4String filename = fOutputFilename;

    if (fieldEnabled)
    {
        filename += "_field";
    }
    else
    {
        filename += "_nofield";
    }
    filename += ".root";

    // Open output file with appropriate name
    analysisManager->OpenFile(filename);

    // Print run start information
    G4int runID = run->GetRunID();
    G4cout << "--- Run " << runID << " start with magnetic field "
           << (fieldEnabled ? "enabled" : "disabled") << " ---" << G4endl;
}

void RunAction::EndOfRunAction(const G4Run *run)
{
    // Get analysis manager
    auto analysisManager = G4AnalysisManager::Instance();

    // Number of events in this run
    G4int nEvents = run->GetNumberOfEvent();
    if (nEvents == 0)
        return;

    // Print end-of-run statistics
    G4cout << "--- End of Run ---" << G4endl;
    G4cout << "Number of events processed: " << nEvents << G4endl;

    // Save histograms and ntuple
    analysisManager->Write();
    analysisManager->CloseFile();
}
