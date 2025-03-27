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
    G4AnalysisManager *analysisManager = G4AnalysisManager::Instance();
    analysisManager->SetVerboseLevel(1);

    // Default file format is ROOT
    // Can be changed to CSV or other formats if needed

    // Create histograms
    // Altitude distribution of ionization events (in km)
    analysisManager->CreateH1("IonAltitude", "Ionization altitude distribution", 100, -5, 5);

    // Specialized ionization histograms
    analysisManager->CreateH1("PrebioticIonAltitude", "Prebiotic Air ionization events", 100, -5, 5);

    // 2D histogram for energy deposition vs altitude
    analysisManager->CreateH2("EnergyVsAlt", "Energy deposition vs altitude",
                              100, -5, 5,    // altitude in km
                              100, 0, 1000); // energy in keV

    // Ntuple for detailed event tracking
    analysisManager->CreateNtuple("IonizationEvents", "Ionization Data");
    analysisManager->CreateNtupleDColumn("EventID");
    analysisManager->CreateNtupleDColumn("X");
    analysisManager->CreateNtupleDColumn("Y");
    analysisManager->CreateNtupleDColumn("Z");
    analysisManager->CreateNtupleDColumn("Energy");
    analysisManager->CreateNtupleIColumn("ParticleID");
    analysisManager->CreateNtupleIColumn("MaterialID");
    analysisManager->CreateNtupleIColumn("ProcessID");
    analysisManager->FinishNtuple();
}

RunAction::~RunAction()
{
    delete G4AnalysisManager::Instance();
}

void RunAction::BeginOfRunAction(const G4Run *run)
{
    // Get analysis manager
    G4AnalysisManager *analysisManager = G4AnalysisManager::Instance();

    // Check if field is enabled and append to filename accordingly
    const DetectorConstruction *detConstruction =
        static_cast<const DetectorConstruction *>(G4RunManager::GetRunManager()
                                                      ->GetUserDetectorConstruction());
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

    // Open output file
    analysisManager->OpenFile(filename);
}

void RunAction::EndOfRunAction(const G4Run *run)
{
    // Get analysis manager
    G4AnalysisManager *analysisManager = G4AnalysisManager::Instance();

    // Print some output
    G4int nEvents = run->GetNumberOfEvent();
    if (nEvents == 0)
        return;

    G4cout << "--------------------End of Run---------------------" << G4endl;
    G4cout << " The run had " << nEvents << " events" << G4endl;

    // Save histograms
    analysisManager->Write();
    analysisManager->CloseFile();
}
