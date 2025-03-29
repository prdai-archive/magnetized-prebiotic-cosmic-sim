#include "RunAction.hh"
#include "DetectorConstruction.hh"

#include "G4Run.hh"
#include "G4RunManager.hh"
#include "G4UnitsTable.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"

RunAction::RunAction()
    : G4UserRunAction(),
      fOutputFilename("prebioticCosmic"),
      fMaxElectronTime(0.0)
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

    // NEW: Time-based analysis histograms
    analysisManager->CreateH1("ElectronTimeDist", "Electron time distribution", 100, 0.0, 1000.0);  // Time in ns
    analysisManager->CreateH1("ElectronEnergyVsTime", "Electron energy vs time", 100, 0.0, 1000.0); // Energy in keV

    // NEW: Spatial energy deposition histograms
    analysisManager->CreateH2("EnergyDepositionXY", "Energy deposition in XY plane",
                              100, -5.0, 5.0,  // X in meters
                              100, -5.0, 5.0); // Y in meters

    analysisManager->CreateH3("EnergyDeposition3D", "3D energy deposition",
                              50, -5.0, 5.0,  // X in meters
                              50, -5.0, 5.0,  // Y in meters
                              50, -5.0, 5.0); // Z in meters (altitude)

    // NEW: Time-resolved energy deposition
    analysisManager->CreateH2("EnergyVsTime", "Energy deposition vs time",
                              100, 0.0, 1000.0,  // Time in ns
                              100, 0.0, 1000.0); // Energy in keV

    // Create ntuple for detailed ionization data
    analysisManager->CreateNtuple("IonizationEvents", "Ionization Data");
    analysisManager->CreateNtupleDColumn("EventID");
    analysisManager->CreateNtupleDColumn("X_m");      // X position in meters
    analysisManager->CreateNtupleDColumn("Y_m");      // Y position in meters
    analysisManager->CreateNtupleDColumn("Z_m");      // Z position (altitude) in meters
    analysisManager->CreateNtupleDColumn("Edep_keV"); // Energy deposition in keV
    analysisManager->CreateNtupleDColumn("Time_ns");  // NEW: Time in nanoseconds
    analysisManager->FinishNtuple();

    // Create a dedicated ntuple for electron trajectory tracking with high precision
    analysisManager->CreateNtuple("Electrons", "Electron Trajectory Data");
    analysisManager->CreateNtupleDColumn("EventID");
    analysisManager->CreateNtupleDColumn("TrackID");
    analysisManager->CreateNtupleDColumn("ParentID");
    analysisManager->CreateNtupleDColumn("initX");      // Initial X position in mm
    analysisManager->CreateNtupleDColumn("initY");      // Initial Y position in mm
    analysisManager->CreateNtupleDColumn("initZ");      // Initial Z position (altitude) in mm
    analysisManager->CreateNtupleDColumn("endX");       // Final X position in mm
    analysisManager->CreateNtupleDColumn("endY");       // Final Y position in mm
    analysisManager->CreateNtupleDColumn("endZ");       // Final Z position (altitude) in mm
    analysisManager->CreateNtupleDColumn("initPx");     // Initial X momentum in MeV/c
    analysisManager->CreateNtupleDColumn("initPy");     // Initial Y momentum in MeV/c
    analysisManager->CreateNtupleDColumn("initPz");     // Initial Z momentum in MeV/c
    analysisManager->CreateNtupleDColumn("endPx");      // Final X momentum in MeV/c
    analysisManager->CreateNtupleDColumn("endPy");      // Final Y momentum in MeV/c
    analysisManager->CreateNtupleDColumn("endPz");      // Final Z momentum in MeV/c
    analysisManager->CreateNtupleDColumn("energy");     // Energy in keV
    analysisManager->CreateNtupleDColumn("time");       // Time in ns
    analysisManager->CreateNtupleDColumn("stepLength"); // Total track length in mm
    analysisManager->CreateNtupleSColumn("process");    // Final process name
    analysisManager->CreateNtupleDColumn("startTime");  // NEW: Track start time in ns
    analysisManager->CreateNtupleDColumn("endTime");    // NEW: Track end time in ns
    analysisManager->FinishNtuple();

    // NEW: Create detailed time-based analysis ntuple for electron effects
    analysisManager->CreateNtuple("ElectronTimeAnalysis", "Electron Time Analysis");
    analysisManager->CreateNtupleDColumn("Time_ns");            // Time in nanoseconds
    analysisManager->CreateNtupleDColumn("ElectronsActive");    // Number of active electrons
    analysisManager->CreateNtupleDColumn("CumulativeEdep_keV"); // Cumulative energy deposition
    analysisManager->CreateNtupleDColumn("InstantEdep_keV");    // Instantaneous energy deposition rate
    analysisManager->FinishNtuple();
}

RunAction::~RunAction()
{
    // We shouldn't delete the G4AnalysisManager here, as it's a singleton
}

void RunAction::BeginOfRunAction(const G4Run *run)
{
    // Reset the maximum electron time
    fMaxElectronTime = 0.0;

    // Initialize electron time analysis map
    fElectronTimeMap.clear();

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

    // Process time analysis data for electron effects
    if (!fElectronTimeMap.empty())
    {
        // Sort the time points
        std::vector<G4double> times;
        for (const auto &entry : fElectronTimeMap)
        {
            times.push_back(entry.first);
        }
        std::sort(times.begin(), times.end());

        // Fill the time analysis ntuple
        G4double cumulativeEdep = 0.0;
        G4double prevTime = 0.0;
        G4double instantRate = 0.0;

        for (const auto &time : times)
        {
            const auto &data = fElectronTimeMap[time];
            cumulativeEdep += data.energyDeposition;

            if (time > prevTime)
            {
                instantRate = data.energyDeposition / (time - prevTime);
            }

            analysisManager->FillNtupleDColumn(2, 0, time);
            analysisManager->FillNtupleDColumn(2, 1, data.activeElectrons);
            analysisManager->FillNtupleDColumn(2, 2, cumulativeEdep);
            analysisManager->FillNtupleDColumn(2, 3, instantRate);
            analysisManager->AddNtupleRow(2);

            prevTime = time;
        }
    }

    // Print end-of-run statistics
    G4cout << "--- End of Run ---" << G4endl;
    G4cout << "Number of events processed: " << nEvents << G4endl;
    G4cout << "Maximum electron time: " << G4BestUnit(fMaxElectronTime, "Time") << G4endl;
    G4cout << "Electron effects duration: " << G4BestUnit(fMaxElectronTime, "Time") << G4endl;

    // Save histograms and ntuple
    analysisManager->Write();
    analysisManager->CloseFile();
}

void RunAction::RecordElectronTime(G4double time, G4double energyDep)
{
    // Update maximum electron time
    if (time > fMaxElectronTime)
    {
        fMaxElectronTime = time;
    }

    // Update time map entry
    auto &entry = fElectronTimeMap[time];
    entry.activeElectrons += 1;
    entry.energyDeposition += energyDep;
}

G4double RunAction::GetMaxElectronTime() const
{
    return fMaxElectronTime;
}
