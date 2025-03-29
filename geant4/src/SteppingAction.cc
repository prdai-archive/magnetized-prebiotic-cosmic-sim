#include "SteppingAction.hh"
#include "RunAction.hh"
#include "G4Step.hh"
#include "G4RunManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"
#include "G4VProcess.hh"
#include "G4Electron.hh"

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

    // Get time information
    G4double stepTime = step->GetPreStepPoint()->GetGlobalTime();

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

        // Fill 3D energy deposition histogram
        analysisManager->FillH3(2, pos.x() / m, pos.y() / m, pos.z() / m, edep / keV);

        // Fill XY energy deposition
        analysisManager->FillH2(3, pos.x() / m, pos.y() / m, edep / keV);

        // Fill time-resolved energy deposition
        analysisManager->FillH2(4, stepTime / ns, edep / keV);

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

                // Fill detailed information in ntuple if available
                G4int eventID = G4RunManager::GetRunManager()->GetCurrentEvent()->GetEventID();
                try
                {
                    analysisManager->FillNtupleDColumn(0, (G4double)eventID);
                    analysisManager->FillNtupleDColumn(1, pos.x() / m);
                    analysisManager->FillNtupleDColumn(2, pos.y() / m);
                    analysisManager->FillNtupleDColumn(3, pos.z() / m);
                    analysisManager->FillNtupleDColumn(4, edep / keV);
                    analysisManager->FillNtupleDColumn(5, stepTime / ns); // NEW: Add time data

                    // Add row to ntuple
                    analysisManager->AddNtupleRow(0);
                }
                catch (...)
                {
                    // Silent catch in case ntuple structure is not as expected
                }
            }
        }
    }

    // Track electron trajectories and time evolution
    if (track->GetDefinition() == G4Electron::Definition())
    {
        // For electrons, we track detailed spatial and time information

        // Record electron time distribution
        analysisManager->FillH1(3, stepTime / ns);

        // Record electron energy vs time
        analysisManager->FillH1(4, track->GetKineticEnergy() / keV);

        // Get event and track IDs
        G4int eventID = G4RunManager::GetRunManager()->GetCurrentEvent()->GetEventID();
        G4int trackID = track->GetTrackID();
        G4int parentID = track->GetParentID();

        // When energy is deposited, record electron time data
        if (edep > 0.0)
        {
            fRunAction->RecordElectronTime(stepTime / ns, edep / keV);
        }

        // Only track electrons created by ionization or other physics processes (not primaries)
        if (parentID > 0)
        {
            // Track the electron trajectory data
            if (track->GetCurrentStepNumber() == 1)
            {
                // This is the first step of the electron - store its initial properties
                G4ThreeVector initPos = track->GetPosition();
                G4ThreeVector initMom = track->GetMomentum();
                G4double startTime = track->GetGlobalTime();

                // Store the data in temporary map for retrieval at the end of the track
                fElectronInitData[trackID] = std::make_tuple(
                    initPos.x() / mm,
                    initPos.y() / mm,
                    initPos.z() / mm,
                    initMom.x() / MeV,
                    initMom.y() / MeV,
                    initMom.z() / MeV,
                    startTime / ns); // NEW: Store start time
            }

            // Check if this is the last step for this electron
            if (step->GetPostStepPoint()->GetStepStatus() == fStopAndKill ||
                track->GetTrackStatus() == fStopAndKill)
            {
                // This electron is about to be killed, record its final state
                G4ThreeVector finalPos = track->GetPosition();
                G4ThreeVector finalMom = track->GetMomentum();
                G4double energy = track->GetKineticEnergy() / keV;
                G4double time = track->GetGlobalTime() / ns;
                G4double stepLength = track->GetTrackLength() / mm;
                G4double endTime = track->GetGlobalTime() / ns; // NEW: Track end time

                // Process name that ended the track
                G4String processName = "unknown";
                if (process)
                {
                    processName = process->GetProcessName();
                }

                // Check if we have initial position data for this electron
                auto it = fElectronInitData.find(trackID);
                if (it != fElectronInitData.end())
                {
                    // Using structured binding for cleaner code
                    auto [initX, initY, initZ, initPx, initPy, initPz, startTime] = it->second;

                    // Now we can fill the Electrons ntuple (ntuple ID = 1)
                    try
                    {
                        analysisManager->FillNtupleDColumn(1, 0, (G4double)eventID);
                        analysisManager->FillNtupleDColumn(1, 1, (G4double)trackID);
                        analysisManager->FillNtupleDColumn(1, 2, (G4double)parentID);
                        analysisManager->FillNtupleDColumn(1, 3, initX);
                        analysisManager->FillNtupleDColumn(1, 4, initY);
                        analysisManager->FillNtupleDColumn(1, 5, initZ);
                        analysisManager->FillNtupleDColumn(1, 6, finalPos.x() / mm);
                        analysisManager->FillNtupleDColumn(1, 7, finalPos.y() / mm);
                        analysisManager->FillNtupleDColumn(1, 8, finalPos.z() / mm);
                        analysisManager->FillNtupleDColumn(1, 9, initPx);
                        analysisManager->FillNtupleDColumn(1, 10, initPy);
                        analysisManager->FillNtupleDColumn(1, 11, initPz);
                        analysisManager->FillNtupleDColumn(1, 12, finalMom.x() / MeV);
                        analysisManager->FillNtupleDColumn(1, 13, finalMom.y() / MeV);
                        analysisManager->FillNtupleDColumn(1, 14, finalMom.z() / MeV);
                        analysisManager->FillNtupleDColumn(1, 15, energy);
                        analysisManager->FillNtupleDColumn(1, 16, time);
                        analysisManager->FillNtupleDColumn(1, 17, stepLength);
                        analysisManager->FillNtupleSColumn(1, 18, processName);
                        analysisManager->FillNtupleDColumn(1, 19, startTime); // NEW: Fill start time
                        analysisManager->FillNtupleDColumn(1, 20, endTime);   // NEW: Fill end time

                        // Add the row to the ntuple
                        analysisManager->AddNtupleRow(1); // Explicitly specify ntuple ID for Electrons
                    }
                    catch (...)
                    {
                        G4cerr << "Error filling electron trajectory ntuple" << G4endl;
                    }

                    // Remove this entry from our map
                    fElectronInitData.erase(it);
                }
            }
        }
    }
}
