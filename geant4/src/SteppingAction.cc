#include "SteppingAction.hh"
#include "RunAction.hh"

#include "G4Step.hh"
#include "G4RunManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"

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

    // Get information about the particle
    G4String particleName = step->GetTrack()->GetParticleDefinition()->GetParticleName();

    // Get position information
    G4ThreeVector prePos = step->GetPreStepPoint()->GetPosition();
    G4double z = prePos.z();

    // Get analysis manager
    G4AnalysisManager *analysisManager = G4AnalysisManager::Instance();

    // If there was energy deposited, record it
    if (edep > 0)
    {
        // Fill histogram with altitude vs energy deposition
        analysisManager->FillH2(0, z / km, edep / keV); // Altitude (km) vs energy (keV)
    }

    // Track ionization events specifically
    if (step->GetPostStepPoint()->GetProcessDefinedStep() &&
        step->GetPostStepPoint()->GetProcessDefinedStep()->GetProcessName() == "ionIoni")
    {

        // Record ionization event altitude
        analysisManager->FillH1(0, z / km); // Histogram of ionization altitude (km)

        // Track which material was ionized
        const G4Material *material = step->GetPreStepPoint()->GetMaterial();
        G4String materialName = material->GetName();

        // For our specific gases of interest, track their ionization events
        if (materialName == "PrebioticAir")
        {
            // We can't directly determine which component was ionized at this level,
            // but we can approximate based on relative concentration and cross-sections
            // For a full simulation, a more detailed tracking would be needed
            // Here we just count total ionizations by altitude

            analysisManager->FillH1(1, z / km); // All ionization events

            // If we could distinguish, we would do:
            // if (ionizedSpecies == "N2") analysisManager->FillH1(2, z/km);
            // if (ionizedSpecies == "CO2") analysisManager->FillH1(3, z/km);
            // if (ionizedSpecies == "CH4") analysisManager->FillH1(4, z/km);
        }
    }
}
