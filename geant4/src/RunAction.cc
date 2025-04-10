#include "RunAction.hh"
#include "DetectorConstruction.hh"
#include "G4Run.hh"
#include "G4RunManager.hh"
#include "G4UnitsTable.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"
#include "G4Threading.hh"
#include "G4AutoLock.hh"
#include <fstream>
#include <algorithm>
// Include the analysis IDs
#include "AnalysisIds.hh"

// Define the global variables here (this will be the only definition)
G4int fIonizationEventsNtupleId;
G4int fElectronsNtupleId;
G4int fElectronTimeAnalysisNtupleId;
G4int fBoundaryEscapeDataNtupleId;
G4int fAltitudeIonizationNtupleId;
G4int hIonAltitudeId;
G4int hPrebioticIonAltitudeId;
G4int hEnergyVsAltId;
G4int hElectronTimeDistId;
G4int hElectronEnergyVsTimeId;
G4int hEnergyDepositionXYId;
G4int hEnergyDeposition3DId;
G4int hEnergyVsTimeId;
G4int hIonRateByAltitudeId;

namespace
{
    G4Mutex runActionMutex = G4MUTEX_INITIALIZER;
}

RunAction::RunAction()
    : G4UserRunAction(),
      fOutputFilename("prebioticCosmic"),
      fMaxElectronTime(0.0),
      fNumAltitudeBins(40),
      fMinAltitude(-10.0),
      fMaxAltitude(10.0),
      fAltitudeBinWidth(0.5)
{
    // Create analysis manager
    auto analysisManager = G4AnalysisManager::Instance();

    // Set output format to ROOT with improved settings
    analysisManager->SetVerboseLevel(1);
    analysisManager->SetNtupleMerging(true);  // Enable ntuple merging for multi-threading
    analysisManager->SetNtupleRowWise(false); // Column-wise ntuple for better performance
    analysisManager->SetHistoDirectoryName("histograms");
    analysisManager->SetNtupleDirectoryName("ntuples");

    // Improved histogram creation with more descriptive titles
    hIonAltitudeId = analysisManager->CreateH1("IonAltitude", "Ionization altitude distribution", 200, -5.0, 5.0);
    hPrebioticIonAltitudeId = analysisManager->CreateH1("PrebioticIonAltitude", "Prebiotic Air ionization events", 200, -5.0, 5.0);
    hEnergyVsAltId = analysisManager->CreateH2("EnergyVsAlt", "Energy deposition vs altitude", 100, -5.0, 5.0, 100, 0.0, 1000.0);
    hElectronTimeDistId = analysisManager->CreateH1("ElectronTimeDist", "Electron time distribution", 100, 0.0, 1000.0);
    hElectronEnergyVsTimeId = analysisManager->CreateH1("ElectronEnergyVsTime", "Electron energy vs time", 100, 0.0, 1000.0);
    hEnergyDepositionXYId = analysisManager->CreateH2("EnergyDepositionXY", "Energy deposition in XY plane", 100, -5.0, 5.0, 100, -5.0, 5.0);
    hEnergyDeposition3DId = analysisManager->CreateH3("EnergyDeposition3D", "3D energy deposition", 50, -5.0, 5.0, 50, -5.0, 5.0, 50, -5.0, 5.0);
    hEnergyVsTimeId = analysisManager->CreateH2("EnergyVsTime", "Energy deposition vs time", 100, 0.0, 1000.0, 100, 0.0, 1000.0);
    hIonRateByAltitudeId = analysisManager->CreateH1("IonRateByAltitude", "Ionization Rate by Altitude Layer", 40, -10.0, 10.0);

    // Create ntuple for detailed ionization data
    fIonizationEventsNtupleId = analysisManager->CreateNtuple("IonizationEvents", "Ionization Data");
    analysisManager->CreateNtupleDColumn("EventID");
    analysisManager->CreateNtupleDColumn("X_m");      // X position in meters
    analysisManager->CreateNtupleDColumn("Y_m");      // Y position in meters
    analysisManager->CreateNtupleDColumn("Z_m");      // Z position (altitude) in meters
    analysisManager->CreateNtupleDColumn("Edep_keV"); // Energy deposition in keV
    analysisManager->CreateNtupleDColumn("Time_ns");  // Time in nanoseconds
    analysisManager->CreateNtupleDColumn("AltLayer"); // NEW: Altitude layer index
    analysisManager->CreateNtupleSColumn("Material"); // NEW: Material name
    analysisManager->FinishNtuple();

    // Create a dedicated ntuple for electron trajectory tracking with high precision
    fElectronsNtupleId = analysisManager->CreateNtuple("Electrons", "Electron Trajectory Data");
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
    analysisManager->CreateNtupleDColumn("startTime");  // Track start time in ns
    analysisManager->CreateNtupleDColumn("endTime");    // Track end time in ns
    analysisManager->CreateNtupleDColumn("midX");       // NEW: Midpoint X for visualization
    analysisManager->CreateNtupleDColumn("midY");       // NEW: Midpoint Y for visualization
    analysisManager->CreateNtupleDColumn("midZ");       // NEW: Midpoint Z for visualization
    analysisManager->CreateNtupleDColumn("lifetime");   // NEW: Electron lifetime
    analysisManager->CreateNtupleDColumn("altBin");     // NEW: Altitude bin
    analysisManager->FinishNtuple();

    // NEW: Create detailed time-based analysis ntuple for electron effects
    fElectronTimeAnalysisNtupleId = analysisManager->CreateNtuple("ElectronTimeAnalysis", "Electron Time Analysis");
    analysisManager->CreateNtupleDColumn("Time_ns");            // Time in nanoseconds
    analysisManager->CreateNtupleDColumn("ElectronsActive");    // Number of active electrons
    analysisManager->CreateNtupleDColumn("CumulativeEdep_keV"); // Cumulative energy deposition
    analysisManager->CreateNtupleDColumn("InstantEdep_keV");    // Instantaneous energy deposition rate
    analysisManager->FinishNtuple();

    // NEW: Create boundary escape data ntuple for particles escaping simulation domain
    fBoundaryEscapeDataNtupleId = analysisManager->CreateNtuple("BoundaryEscapeData", "Particle Boundary Escape Data");
    analysisManager->CreateNtupleDColumn("EventID");      // Event ID
    analysisManager->CreateNtupleDColumn("TrackID");      // Track ID
    analysisManager->CreateNtupleDColumn("X_m");          // X position in meters
    analysisManager->CreateNtupleDColumn("Y_m");          // Y position in meters
    analysisManager->CreateNtupleDColumn("Z_m");          // Z position in meters
    analysisManager->CreateNtupleDColumn("Energy_MeV");   // Kinetic energy in MeV
    analysisManager->CreateNtupleDColumn("Px_MeV");       // X momentum in MeV/c
    analysisManager->CreateNtupleDColumn("Py_MeV");       // Y momentum in MeV/c
    analysisManager->CreateNtupleDColumn("Pz_MeV");       // Z momentum in MeV/c
    analysisManager->CreateNtupleSColumn("ParticleName"); // Particle name
    analysisManager->FinishNtuple();

    // NEW: Create altitude-segmented ionization data for chemistry
    fAltitudeIonizationNtupleId = analysisManager->CreateNtuple("AltitudeIonization", "Altitude-Segmented Ionization Data");
    analysisManager->CreateNtupleDColumn("AltitudeMin_km");    // Min altitude for this layer (km)
    analysisManager->CreateNtupleDColumn("AltitudeMax_km");    // Max altitude for this layer (km)
    analysisManager->CreateNtupleDColumn("IonCount");          // Total ionization events
    analysisManager->CreateNtupleDColumn("N2_IonCount");       // N2-specific ionization events
    analysisManager->CreateNtupleDColumn("CO2_IonCount");      // CO2-specific ionization events
    analysisManager->CreateNtupleDColumn("CH4_IonCount");      // CH4-specific ionization events
    analysisManager->CreateNtupleDColumn("EnergyDep_keV");     // Total energy deposited (keV)
    analysisManager->CreateNtupleDColumn("N2_EnergyDep_keV");  // Energy in N2 (keV)
    analysisManager->CreateNtupleDColumn("CO2_EnergyDep_keV"); // Energy in CO2 (keV)
    analysisManager->CreateNtupleDColumn("CH4_EnergyDep_keV"); // Energy in CH4 (keV)
    analysisManager->CreateNtupleDColumn("IonRate_cm3s");      // Ionization rate (molecules/cm³/s)
    analysisManager->CreateNtupleDColumn("Density_kgm3");      // Atmospheric density (kg/m³)
    analysisManager->CreateNtupleDColumn("Pressure_Pa");       // Pressure (Pa)
    analysisManager->CreateNtupleDColumn("Temperature_K");     // Temperature (K)
    analysisManager->FinishNtuple();
}

RunAction::~RunAction()
{
    // We shouldn't delete the G4AnalysisManager here, as it's a singleton
}

void RunAction::InitializeAltitudeBins(G4int numBins, G4double minAlt, G4double maxAlt)
{
    fNumAltitudeBins = numBins;
    fMinAltitude = minAlt;
    fMaxAltitude = maxAlt;
    fAltitudeBinWidth = (maxAlt - minAlt) / numBins;
}

G4int RunAction::GetAltitudeBin(G4double altitude) const
{
    // Convert altitude to km if needed
    G4double altKm = altitude;
    if (std::abs(altKm) > 100.0)
    { // If value is large, assume it's in mm or m
        altKm = altitude / km;
    }

    // Calculate bin number
    G4int bin = static_cast<G4int>((altKm - fMinAltitude) / fAltitudeBinWidth);

    // Check if bin is in valid range
    if (bin >= 0 && bin < fNumAltitudeBins)
    {
        return bin;
    }
    else
    {
        return -1; // Invalid bin
    }
}

void RunAction::BeginOfRunAction(const G4Run *run)
{
    // Reset data structures in a thread-safe way
    G4AutoLock lock(&runActionMutex);

    // Reset the maximum electron time
    fMaxElectronTime = 0.0;

    // Initialize electron time analysis map
    fElectronTimeMap.clear();

    // Initialize altitude ionization mapping
    fAltitudeIonizationMap.clear();

    // Initialize boundary escape map
    fBoundaryEscapeMap.clear();

    lock.unlock();

    // Inform the runManager to save random number seed
    G4RunManager::GetRunManager()->SetRandomNumberStore(false);

    // Get analysis manager
    auto analysisManager = G4AnalysisManager::Instance();

    // Only the master thread should handle file operations
    if (G4Threading::IsMasterThread())
    {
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

        // Open output file with appropriate name and force file creating options
        analysisManager->SetFileName(filename);
        G4bool fileOpen = analysisManager->OpenFile();

        if (!fileOpen)
        {
            G4cerr << "ERROR: Failed to open output file: " << filename << G4endl;
            G4cerr << "Check file permissions and disk space" << G4endl;
            return;
        }

        // Ensure file is created and accessible
        analysisManager->Write();

        // Print run start information
        G4int runID = run->GetRunID();
        G4cout << "--- Run " << runID << " start with magnetic field "
               << (fieldEnabled ? "enabled" : "disabled") << " ---" << G4endl;
        G4cout << "Running with " << G4Threading::GetNumberOfRunningWorkerThreads()
               << " worker threads" << G4endl;
        G4cout << "Output file: " << filename << G4endl;
    }
}

void RunAction::Merge(const G4Run *localRun)
{
    // We need to implement this to merge data from worker threads
    // This will be called by the G4MTRunManager to merge results

    // Use a lock to ensure thread safety
    G4AutoLock lock(&runActionMutex);

    // Merge data from this thread's RunAction to the master RunAction
    // This method will only be called in multi-threaded mode

    // For now, this is a placeholder as we don't have access to the
    // worker RunActions directly. In a real implementation, we would
    // merge fElectronTimeMap, fAltitudeIonizationMap, and fBoundaryEscapeMap

    // Note: In GEANT4, the actual merging of data will happen in EndOfRunAction
    // as the master thread will have access to all the worker data

    lock.unlock();
}

void RunAction::EndOfRunAction(const G4Run *run)
{
    // Get analysis manager
    auto analysisManager = G4AnalysisManager::Instance();

    // Number of events in this run
    G4int nEvents = run->GetNumberOfEvent();
    if (nEvents == 0)
    {
        G4cerr << "WARNING: No events were processed in this run!" << G4endl;
        return;
    }

    if (G4Threading::IsMasterThread())
    {
        // Force write to ROOT file
        G4bool writeSuccess = false;
        try
        {
            writeSuccess = analysisManager->Write();
            analysisManager->CloseFile(true); // true forces synchronization
        }
        catch (const std::exception &e)
        {
            G4cerr << "ERROR: Exception while writing ROOT file: " << e.what() << G4endl;
        }

        if (!writeSuccess)
        {
            G4cerr << "ERROR: Failed to write data to ROOT file!" << G4endl;
        }

        // Export altitude data before closing
       // ExportAltitudeProfileData("altitude_profile_data.csv");

        // Print end-of-run statistics
        G4cout << " Run terminated." << G4endl;
        G4cout << "Run Summary" << G4endl;
        G4cout << "  Number of events processed : " << nEvents << G4endl;

        // Force immediate termination after run completion
        if (!G4Threading::IsWorkerThread())
        {
            G4RunManager::GetRunManager()->AbortRun(true);
        }
    }
}

void RunAction::RecordElectronTime(G4double time, G4double energyDep)
{
    // Use a lock for thread safety
    G4AutoLock lock(&runActionMutex);

    // Update maximum electron time
    if (time > fMaxElectronTime)
    {
        fMaxElectronTime = time;
    }

    // Update time map entry
    auto &entry = fElectronTimeMap[time];
    entry.activeElectrons += 1;
    entry.energyDeposition += energyDep;

    lock.unlock();
}

G4double RunAction::GetMaxElectronTime() const
{
    // Use a lock for thread safety when reading shared data
    G4AutoLock lock(&runActionMutex);
    G4double maxTime = fMaxElectronTime;
    lock.unlock();
    return maxTime;
}

void RunAction::RecordIonizationByAltitude(G4double altitude, G4double energyDep, const G4String &material)
{
    // Get the corresponding altitude bin
    G4int altBin = GetAltitudeBin(altitude / km);

    // Ensure the bin is valid
    if (altBin >= 0 && altBin < fNumAltitudeBins)
    {
        // Use a lock for thread safety
        G4AutoLock lock(&runActionMutex);

        auto &data = fAltitudeIonizationMap[altBin];
        data.ionCount++;
        data.energyDep += (energyDep / keV); // Store in keV

        // Update specific gas component counts based on material name
        if (material.find("N2") != G4String::npos)
        {
            data.n2IonCount++;
            data.n2EnergyDep += (energyDep / keV);
        }
        else if (material.find("CO2") != G4String::npos)
        {
            data.co2IonCount++;
            data.co2EnergyDep += (energyDep / keV);
        }
        else if (material.find("CH4") != G4String::npos)
        {
            data.ch4IonCount++;
            data.ch4EnergyDep += (energyDep / keV);
        }
        // For mixed materials, distribute the energy proportionally (simplified)
        else if (material.find("AtmoLayer") != G4String::npos || material == "PrebioticAir")
        {
            // Assume default composition (80% N2, 15% CO2, 5% CH4) for mixed materials
            data.n2IonCount++;
            data.n2EnergyDep += (energyDep * 0.80 / keV);
            data.co2IonCount++;
            data.co2EnergyDep += (energyDep * 0.15 / keV);
            data.ch4IonCount++;
            data.ch4EnergyDep += (energyDep * 0.05 / keV);
        }

        lock.unlock();
    }
}

void RunAction::RecordBoundaryEscape(G4double altitude, G4double energy, G4double direction)
{
    // Get the corresponding altitude bin
    G4int altBin = GetAltitudeBin(altitude);

    // Ensure the bin is valid
    if (altBin >= 0 && altBin < fNumAltitudeBins)
    {
        // Use a lock for thread safety
        G4AutoLock lock(&runActionMutex);

        auto &data = fBoundaryEscapeMap[altBin];
        data.count++;
        data.totalEnergy += energy;
        data.avgDirection += direction; // Will be averaged at the end of run

        lock.unlock();
    }
}
