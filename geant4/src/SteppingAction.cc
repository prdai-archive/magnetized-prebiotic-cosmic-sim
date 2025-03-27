#include "SteppingAction.hh"
#include "RunAction.hh"

#include "G4Step.hh"
#include "G4RunManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"
#include "G4VProcess.hh"

SteppingAction::SteppingAction(RunAction *runAction)
    : G4UserSteppingAction(),
      fRunAction(runAction)
{
}

SteppingAction::~SteppingAction()
{
}

void SteppingAction::UserSteppingAction(const G4Step *step)
{
    // Get energy deposition in this step
    G4double edep = step->GetTotalEnergyDeposit();

    // Get position information
    G4ThreeVector pos = step->GetPreStepPoint()->GetPosition();
    G4double altitude = pos.z(); // z-coordinate represents altitude

    // Get material information
    const G4Material *material = step->GetPreStepPoint()->GetMaterial();
    G4String materialName = material->GetName();

    // Get particle information
    G4Track *track = step->GetTrack();
    G4String particleName = track->GetDefinition()->GetParticleName();

    // Get analysis manager
    G4AnalysisManager *analysisManager = G4AnalysisManager::Instance();

    // Record energy deposition by altitude (if any)
    if (edep > 0.0)
    {
        // Fill histogram with altitude vs energy deposition (in keV)
        analysisManager->FillH2(0, altitude / km, edep / keV);

        // Optionally track which gas component received the energy deposit
        if (materialName == "PrebioticAir")
        {
            // Could add specialized histograms for energy in specific gases if needed
        }
    }

    // Track ionization events specifically
    const G4VProcess *process = step->GetPostStepPoint()->GetProcessDefinedStep();
    if (process)
    {
        G4String processName = process->GetProcessName();

        // Check if this is an ionization process
        if (processName == "ionIoni")
        {
            // Record ionization altitude in histogram
            analysisManager->FillH1(0, altitude / km);

            // If we want to distinguish which gas was ionized (for chemistry modeling)
            if (materialName == "PrebioticAir")
            {
                // Here we could increment counters for specific gas ionizations
                // based on microscopic analysis, but for now we just bin by altitude
                analysisManager->FillH1(1, altitude / km);

                // Optionally fill specific histograms for N2, CO2, CH4 ionizations
                // This would require checking the regions or using a scoring mesh

                // Fill detailed information in ntuple if available
                G4int eventID = G4RunManager::GetRunManager()->GetCurrentEvent()->GetEventID();
                try
                {
                    analysisManager->FillNtupleDColumn(0, (G4double)eventID);
                    analysisManager->FillNtupleDColumn(1, pos.x() / m);
                    analysisManager->FillNtupleDColumn(2, pos.y() / m);
                    analysisManager->FillNtupleDColumn(3, pos.z() / m);
                    analysisManager->FillNtupleDColumn(4, edep / keV);

                    // Add row to ntuple
                    analysisManager->AddNtupleRow();
                }
                catch (...)
                {
                    // Silent catch in case ntuple structure is not as expected
                }
            }
        }
    }
}
