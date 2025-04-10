#include "SteppingAction.hh"
#include "RunAction.hh"
#include "DetectorConstruction.hh"
#include "G4Step.hh"
#include "G4RunManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"
#include "G4VProcess.hh"
#include "G4Electron.hh"
#include "G4StepPoint.hh"
#include "G4Material.hh"
#include <cmath> // For std::abs
#include "AnalysisIds.hh"

SteppingAction::SteppingAction(RunAction *runAction, DetectorConstruction *detector)
    : G4UserSteppingAction(),
      fRunAction(runAction),
      fDetector(detector),
      fNumAltitudeBins(40), // Increased resolution from 20 to 40 bins
      fMinAltitude(-10.0),  // Min altitude in km
      fMaxAltitude(10.0),   // Max altitude in km
      fAltitudeBinWidth((fMaxAltitude - fMinAltitude) / fNumAltitudeBins)
{
    // Initialize altitude bins for ionization tracking
    InitializeAltitudeBins(fNumAltitudeBins, fMinAltitude, fMaxAltitude);

    // Also initialize the RunAction altitude bins
    fRunAction->InitializeAltitudeBins(fNumAltitudeBins, fMinAltitude, fMaxAltitude);
}

SteppingAction::~SteppingAction()
{
}

void SteppingAction::InitializeAltitudeBins(G4int numBins, G4double minAlt, G4double maxAlt)
{
    fAltitudeIonizationData.clear();
    fNumAltitudeBins = numBins;
    fMinAltitude = minAlt;
    fMaxAltitude = maxAlt;
    fAltitudeBinWidth = (maxAlt - minAlt) / numBins;

    // Initialize bins
    for (G4int i = 0; i < numBins; i++)
    {
        AltitudeIonization data;
        data.minAltitude = fMinAltitude + i * fAltitudeBinWidth;
        data.maxAltitude = data.minAltitude + fAltitudeBinWidth;
        data.ionizationCount = 0;
        data.energyDeposited = 0.0;
        data.n2IonizationCount = 0;
        data.co2IonizationCount = 0;
        data.ch4IonizationCount = 0;

        fAltitudeIonizationData.push_back(data);
    }
}

void SteppingAction::RecordIonizationByAltitude(G4double altitude, G4double edep, const G4String &material)
{
    // Convert altitude to km
    G4double altKm = altitude / km;

    // Find appropriate bin
    if (altKm >= fMinAltitude && altKm < fMaxAltitude)
    {
        G4int bin = static_cast<G4int>((altKm - fMinAltitude) / fAltitudeBinWidth);

        if (bin >= 0 && bin < fNumAltitudeBins)
        {
            // Update bin data
            fAltitudeIonizationData[bin].ionizationCount++;
            fAltitudeIonizationData[bin].energyDeposited += edep;

            // Update gas-specific counters
            if (material.find("N2") != G4String::npos)
            {
                fAltitudeIonizationData[bin].n2IonizationCount++;
            }
            else if (material.find("CO2") != G4String::npos)
            {
                fAltitudeIonizationData[bin].co2IonizationCount++;
            }
            else if (material.find("CH4") != G4String::npos)
            {
                fAltitudeIonizationData[bin].ch4IonizationCount++;
            }
        }
    }
}

void SteppingAction::UserSteppingAction(const G4Step *step)
{
    // Get analysis manager and verify it exists
    auto analysisManager = G4AnalysisManager::Instance();
    if (!analysisManager) {
        G4cerr << "ERROR: No AnalysisManager available!" << G4endl;
        return;
    }

    // Get energy deposition in this step
    G4double edep = step->GetTotalEnergyDeposit();

    // Verify we have an active event
    G4RunManager* runManager = G4RunManager::GetRunManager();
    if (!runManager || !runManager->GetCurrentEvent()) {
        G4cerr << "ERROR: No active event!" << G4endl;
        return;
    }

    // Get position information
    G4ThreeVector pos = step->GetPreStepPoint()->GetPosition();
    G4double altitude = pos.z(); // z-coordinate represents altitude

    // Get time information
    G4double stepTime = step->GetPreStepPoint()->GetGlobalTime();

    G4int eventID = G4RunManager::GetRunManager()->GetCurrentEvent()->GetEventID();

    // Get material information from atmospheric layer database
    G4Material *material = nullptr;
    G4String materialName;

    if (fDetector)
    {
        // Use detector's altitude-specific material lookup
        material = fDetector->GetAtmosphericMaterial(altitude);
        if (material)
        {
            materialName = material->GetName();
        }
        else
        {
            // Fallback to step's material if detector lookup fails
            material = step->GetPreStepPoint()->GetMaterial();
            materialName = material->GetName();
        }
    }
    else
    {
        // Fallback to step's material if detector is not available
        material = step->GetPreStepPoint()->GetMaterial();
        materialName = material->GetName();
    }

    // Get particle information
    G4Track *track = step->GetTrack();
    G4String particleName = track->GetDefinition()->GetParticleName();

    // IMPROVED BOUNDARY HANDLING
    // Check if particle is at a boundary
    G4StepPoint *postStepPoint = step->GetPostStepPoint();
    if (postStepPoint && postStepPoint->GetStepStatus() == fGeomBoundary)
    {
        // Check if this boundary is the world boundary (simulation edge)
        const G4VPhysicalVolume *postPV = postStepPoint->GetPhysicalVolume();
        const G4VPhysicalVolume *prePV = step->GetPreStepPoint()->GetPhysicalVolume();

        // If postPV is null or different from prePV, we're at a real boundary
        if (!postPV || postPV->GetName() == "World" || prePV != postPV)
        {
            // Collect particle data before termination
            G4double energy = track->GetKineticEnergy();
            G4int trackID = track->GetTrackID();
            G4int parentID = track->GetParentID();
            G4ThreeVector momentum = track->GetMomentum();
            G4ThreeVector direction = momentum.unit();
            G4double directionZ = direction.z(); // Direction along Z axis (-1 to +1)

            // Record boundary escape in RunAction for altitude-based statistics
            // Only proceed with ntuple filling if the current run is still valid
            fRunAction->RecordBoundaryEscape(altitude / km, energy / MeV, directionZ);

            try
            {
                // Record boundary escape data in a special ntuple
                // Make sure we're using the right ID from AnalysisIds.hh
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 0, (G4double)eventID);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 1, (G4double)trackID);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 2, pos.x() / m);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 3, pos.y() / m);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 4, pos.z() / m);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 5, energy / MeV);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 6, momentum.x() / MeV);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 7, momentum.y() / MeV);
                analysisManager->FillNtupleDColumn(fBoundaryEscapeDataNtupleId, 8, momentum.z() / MeV);
                analysisManager->FillNtupleSColumn(fBoundaryEscapeDataNtupleId, 9, particleName);
                analysisManager->AddNtupleRow(fBoundaryEscapeDataNtupleId);
            }
            catch (...)
            {
                G4cerr << "Error filling boundary escape data ntuple - likely the ntuple ID is not valid" << G4endl;
            }

            // Kill the track to prevent reflection/bouncing at simulation boundaries
            track->SetTrackStatus(fStopAndKill);
        }
    }

    // Record energy deposition by altitude (if any)
    if (edep > 0.0)
    {
        // Get the atmospheric properties at this altitude from the detector
        G4double density = fDetector ? fDetector->GetAtmosphericDensity(altitude) : 0.0;

        analysisManager->FillH2(hEnergyVsAltId, altitude / km, edep / keV);
        analysisManager->FillH3(hEnergyDeposition3DId, pos.x() / m, pos.y() / m, pos.z() / m, edep / keV);
        analysisManager->FillH2(hEnergyDepositionXYId, pos.x() / m, pos.y() / m, edep / keV);
        analysisManager->FillH2(hEnergyVsTimeId, stepTime / ns, edep / keV);

        // Handle energy deposition by material type - enhanced for multi-layer atmosphere
        if (materialName.find("AtmoLayer") != G4String::npos || materialName == "PrebioticAir")
        {
            // Look for specific gas components in the material
            G4String gasType = "Unknown";
            if (materialName.find("N2") != G4String::npos)
            {
                gasType = "N2";
            }
            else if (materialName.find("CO2") != G4String::npos)
            {
                gasType = "CO2";
            }
            else if (materialName.find("CH4") != G4String::npos)
            {
                gasType = "CH4";
            }

            // Fill histograms for this specific gas component if identified
            if (gasType != "Unknown")
            {
                // Could add specialized histograms here if needed
            }
        }
    }

    // Enhanced tracking of ionization events specifically, with altitude segmentation
    const G4VProcess *process = step->GetPostStepPoint()->GetProcessDefinedStep();
    if (process)
    {
        G4String processName = process->GetProcessName();

        // Check if this is an ionization process
        if (processName == "ionIoni" || processName.find("Ion") != G4String::npos)
        {
            // Record ionization altitude in histogram
            analysisManager->FillH1(hIonAltitudeId, altitude / km);

            // Calculate altitude bin with higher resolution for detailed analysis
            G4int altBin = static_cast<G4int>((altitude / km - fMinAltitude) / fAltitudeBinWidth);

            // Fill detailed ionization rate by altitude histogram - for visualization
            if (altBin >= 0 && altBin < fNumAltitudeBins)
            {
                analysisManager->FillH1(hIonRateByAltitudeId, fMinAltitude + altBin * fAltitudeBinWidth + fAltitudeBinWidth / 2.0);
            }
            // Record ionization in our altitude tracking system
            RecordIonizationByAltitude(altitude, edep, materialName);

            // Also record the ionization in the RunAction for permanent storage
            fRunAction->RecordIonizationByAltitude(altitude, edep, materialName);

            // Fill basic ionization histogram and detailed information in ntuple
            analysisManager->FillH1(hPrebioticIonAltitudeId, altitude / km);
            G4int eventID = G4RunManager::GetRunManager()->GetCurrentEvent()->GetEventID();

            try
            {
                // Fill event-level ntuple with more detailed data
                analysisManager->FillNtupleDColumn(fIonizationEventsNtupleId, 0, (G4double)eventID);
                analysisManager->FillNtupleDColumn(fIonizationEventsNtupleId, 1, pos.x() / m);
                analysisManager->FillNtupleDColumn(fIonizationEventsNtupleId, 2, pos.y() / m);
                analysisManager->FillNtupleDColumn(fIonizationEventsNtupleId, 3, pos.z() / m);
                analysisManager->FillNtupleDColumn(fIonizationEventsNtupleId, 4, edep / keV);
                analysisManager->FillNtupleDColumn(fIonizationEventsNtupleId, 5, stepTime / ns);
                analysisManager->FillNtupleDColumn(fIonizationEventsNtupleId, 6, (G4double)altBin);
                analysisManager->FillNtupleSColumn(fIonizationEventsNtupleId, 7, materialName);
                analysisManager->AddNtupleRow(fIonizationEventsNtupleId);
            }
            catch (...)
            {
                // Silent catch in case ntuple structure is not as expected
                G4cerr << "Error filling ionization ntuple" << G4endl;
            }
        }
    }

    // Track electron trajectories and time evolution
    if (track->GetDefinition() == G4Electron::Definition())
    {
        // For electrons, we track detailed spatial and time information
        // Record electron time distribution
        analysisManager->FillH1(hElectronTimeDistId, stepTime / ns);

        // Record electron energy vs time
        analysisManager->FillH1(hElectronEnergyVsTimeId, track->GetKineticEnergy() / keV);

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
                    startTime / ns);
            }

            // Check if this is the last step for this electron
            if (track->GetTrackStatus() == fStopAndKill)

            {
                // This electron is about to be kille4TrackStatuss final state
                G4ThreeVector finalPos = track->GetPosition();
                G4ThreeVector finalMom = track->GetMomentum();
                G4double energy = track->GetKineticEnergy() / keV;
                G4double time = track->GetGlobalTime() / ns;
                G4double stepLength = track->GetTrackLength() / mm;
                G4double endTime = track->GetGlobalTime() / ns;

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
                    // Extract the initial data
                    auto [initX, initY, initZ, initPx, initPy, initPz, startTime] = it->second;

                    // Calculate mid-points for visualization
                    G4double midX = (initX + finalPos.x() / mm) / 2.0;
                    G4double midY = (initY + finalPos.y() / mm) / 2.0;
                    G4double midZ = (initZ + finalPos.z() / mm) / 2.0;

                    // Determine the altitude layer this electron traversed
                    G4double avgAltitude = (initZ + finalPos.z() / mm) / 2.0 / 1000.0; // Convert to km

                    // Fill the Electrons ntuple (ntuple ID = 1)
                    try
                    {
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 0, (G4double)eventID);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 1, (G4double)trackID);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 2, (G4double)parentID);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 3, initX);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 4, initY);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 5, initZ);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 6, finalPos.x() / mm);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 7, finalPos.y() / mm);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 8, finalPos.z() / mm);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 9, initPx);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 10, initPy);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 11, initPz);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 12, finalMom.x() / MeV);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 13, finalMom.y() / MeV);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 14, finalMom.z() / MeV);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 15, energy);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 16, time);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 17, stepLength);
                        analysisManager->FillNtupleSColumn(fElectronsNtupleId, 18, processName);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 19, startTime);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 20, endTime);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 21, midX); // Added midpoint data
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 22, midY);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 23, midZ);
                        analysisManager->FillNtupleDColumn(fElectronsNtupleId, 24, endTime - startTime); // Lifetime

                        // Add altitude bin information

                        // Add altitude bin information
                        G4double altKm = finalPos.z() / km;
                        G4int altBin = static_cast<G4int>((altKm - fMinAltitude) / fAltitudeBinWidth);
                        if (altBin >= 0 && altBin < fNumAltitudeBins)
                        {
                            analysisManager->FillNtupleDColumn(fElectronsNtupleId, 25, (G4double)altBin);
                        }
                        else
                        {
                            analysisManager->FillNtupleDColumn(fElectronsNtupleId, 25, -1.0); // Invalid bin
                        }

                        // Add the row to the ntuple
                        analysisManager->AddNtupleRow(fElectronsNtupleId);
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
