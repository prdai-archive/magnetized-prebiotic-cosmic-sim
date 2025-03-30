#include "RunAction.hh"
#include "DetectorConstruction.hh"
#include "G4Run.hh"
#include "G4RunManager.hh"
#include "G4UnitsTable.hh"
#include "G4SystemOfUnits.hh"
#include "G4AnalysisManager.hh"
#include <fstream>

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
    // Set output format to ROOT
    analysisManager->SetVerboseLevel(1);
    // Create histograms for tracking ionization and energy deposition by altitude
    // Improve altitude resolution for ionization tracking (0.5 km bins from -5 to 5 km)
    analysisManager->CreateH1("IonAltitude", "Ionization altitude distribution", 200, -5.0, 5.0);
    // Specialized histogram for ionizations in prebiotic atmosphere with higher resolution
    analysisManager->CreateH1("PrebioticIonAltitude", "Prebiotic Air ionization events", 200, -5.0, 5.0);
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
    // NEW: Create histogram for ionization rate by altitude layer with higher resolution
    analysisManager->CreateH1("IonRateByAltitude", "Ionization Rate by Altitude Layer",
                              40, -10.0, 10.0); // Covers full 20km with 0.5km bins

    // Create ntuple for detailed ionization data
    analysisManager->CreateNtuple("IonizationEvents", "Ionization Data");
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
    analysisManager->CreateNtupleDColumn("startTime");  // Track start time in ns
    analysisManager->CreateNtupleDColumn("endTime");    // Track end time in ns
    analysisManager->CreateNtupleDColumn("midX");       // NEW: Midpoint X for visualization
    analysisManager->CreateNtupleDColumn("midY");       // NEW: Midpoint Y for visualization
    analysisManager->CreateNtupleDColumn("midZ");       // NEW: Midpoint Z for visualization
    analysisManager->CreateNtupleDColumn("lifetime");   // NEW: Electron lifetime
    analysisManager->CreateNtupleDColumn("altBin");     // NEW: Altitude bin
    analysisManager->FinishNtuple();

    // NEW: Create detailed time-based analysis ntuple for electron effects
    analysisManager->CreateNtuple("ElectronTimeAnalysis", "Electron Time Analysis");
    analysisManager->CreateNtupleDColumn("Time_ns");            // Time in nanoseconds
    analysisManager->CreateNtupleDColumn("ElectronsActive");    // Number of active electrons
    analysisManager->CreateNtupleDColumn("CumulativeEdep_keV"); // Cumulative energy deposition
    analysisManager->CreateNtupleDColumn("InstantEdep_keV");    // Instantaneous energy deposition rate
    analysisManager->FinishNtuple();

    // NEW: Create boundary escape data ntuple for particles escaping simulation domain
    analysisManager->CreateNtuple("BoundaryEscapeData", "Particle Boundary Escape Data");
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
    analysisManager->CreateNtuple("AltitudeIonization", "Altitude-Segmented Ionization Data");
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
    // Reset the maximum electron time
    fMaxElectronTime = 0.0;

    // Initialize electron time analysis map
    fElectronTimeMap.clear();

    // Initialize altitude ionization mapping
    fAltitudeIonizationMap.clear();

    // Initialize boundary escape map
    fBoundaryEscapeMap.clear();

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

    // Process altitude-segmented ionization data
    if (!fAltitudeIonizationMap.empty())
    {
        // Setup parameters for conversion to ionization rate
        const G4double protonFlux = 1.0e6;           // protons/cm²/s - default value, can be updated later
        const G4double simTime = 1.0;                // s - normalized to 1 second
        const G4double crossSection = 100.0 * cm2;   // effective area of simulation
        const G4double energyPerIonPair = 34.0 * eV; // ~34 eV to create an ion pair in air

        // Create template atmospheric profile
        // These would ideally come from a more sophisticated atmospheric model
        std::map<G4int, std::tuple<G4double, G4double, G4double>> atmosphereProfile;

        for (G4int i = 0; i < fNumAltitudeBins; i++)
        {
            G4double altitude = fMinAltitude + i * fAltitudeBinWidth; // km

            // Simple atmospheric model with exponential decay of density with altitude
            G4double densityFactor = std::exp(-altitude * 0.14);
            G4double density = 1.225 * densityFactor;                           // kg/m³
            G4double pressure = 101325.0 * densityFactor;                       // Pa
            G4double temperature = 288.0 - (altitude > 0 ? altitude * 6.5 : 0); // K, troposphere lapse rate

            atmosphereProfile[i] = std::make_tuple(density, pressure, temperature);
        }

        // Process each altitude bin and fill the ntuple
        for (const auto &entry : fAltitudeIonizationMap)
        {
            G4int altBin = entry.first;
            const IonizationData &data = entry.second;

            // Skip invalid bins
            if (altBin < 0 || altBin >= fNumAltitudeBins)
                continue;

            // Calculate bin edges
            G4double altMin = fMinAltitude + altBin * fAltitudeBinWidth;
            G4double altMax = altMin + fAltitudeBinWidth;

            // Calculate ionization rate per cm³/s
            // This is a simplified model - in reality would need to account for
            // actual atmospheric density and chemistry
            G4double binVolume = crossSection * fAltitudeBinWidth * km; // cm² * bin height in cm
            G4double ionRate = (data.ionCount * protonFlux) / (binVolume * simTime * nEvents);

            // Get atmospheric parameters for this layer
            auto atmParams = atmosphereProfile[altBin];
            G4double density = std::get<0>(atmParams);
            G4double pressure = std::get<1>(atmParams);
            G4double temperature = std::get<2>(atmParams);

            // Fill the altitude ionization ntuple
            analysisManager->FillNtupleDColumn(4, 0, altMin);
            analysisManager->FillNtupleDColumn(4, 1, altMax);
            analysisManager->FillNtupleDColumn(4, 2, data.ionCount);
            analysisManager->FillNtupleDColumn(4, 3, data.n2IonCount);
            analysisManager->FillNtupleDColumn(4, 4, data.co2IonCount);
            analysisManager->FillNtupleDColumn(4, 5, data.ch4IonCount);
            analysisManager->FillNtupleDColumn(4, 6, data.energyDep);
            analysisManager->FillNtupleDColumn(4, 7, data.n2EnergyDep);
            analysisManager->FillNtupleDColumn(4, 8, data.co2EnergyDep);
            analysisManager->FillNtupleDColumn(4, 9, data.ch4EnergyDep);
            analysisManager->FillNtupleDColumn(4, 10, ionRate);
            analysisManager->FillNtupleDColumn(4, 11, density);
            analysisManager->FillNtupleDColumn(4, 12, pressure);
            analysisManager->FillNtupleDColumn(4, 13, temperature);
            analysisManager->AddNtupleRow(4);
        }

        // Export altitude profile data for AtChem2 integration
        ExportAltitudeProfileData("altitude_profile_data.csv");
    }

    // Print end-of-run statistics
    G4cout << "--- End of Run ---" << G4endl;
    G4cout << "Number of events processed: " << nEvents << G4endl;
    G4cout << "Maximum electron time: " << G4BestUnit(fMaxElectronTime, "Time") << G4endl;
    G4cout << "Electron effects duration: " << G4BestUnit(fMaxElectronTime, "Time") << G4endl;
    G4cout << "Altitude ionization layers recorded: " << fAltitudeIonizationMap.size() << G4endl;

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

void RunAction::RecordIonizationByAltitude(G4double altitude, G4double energyDep, const G4String &material)
{
    // Get the corresponding altitude bin
    G4int altBin = GetAltitudeBin(altitude / km);

    // Ensure the bin is valid
    if (altBin >= 0 && altBin < fNumAltitudeBins)
    {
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
    }
}

void RunAction::RecordBoundaryEscape(G4double altitude, G4double energy, G4double direction)
{
    // Get the corresponding altitude bin
    G4int altBin = GetAltitudeBin(altitude);

    // Ensure the bin is valid
    if (altBin >= 0 && altBin < fNumAltitudeBins)
    {
        auto &data = fBoundaryEscapeMap[altBin];
        data.count++;
        data.totalEnergy += energy;
        data.avgDirection += direction; // Will be averaged at the end of run
    }
}

void RunAction::ExportAltitudeProfileData(const G4String &filename) const
{
    // Create output file for AtChem2 integration
    std::ofstream outFile(filename);
    if (!outFile.is_open())
    {
        G4cerr << "Error: Unable to open file " << filename << " for writing." << G4endl;
        return;
    }

    // Write CSV header
    outFile << "AltitudeMin_km,AltitudeMax_km,IonCount,N2_IonCount,CO2_IonCount,CH4_IonCount,"
            << "EnergyDep_keV,N2_EnergyDep_keV,CO2_EnergyDep_keV,CH4_EnergyDep_keV,"
            << "Density_kgm3,Temperature_K,Pressure_Pa" << G4endl;

    // Write data for each altitude bin
    for (G4int i = 0; i < fNumAltitudeBins; i++)
    {
        // Calculate bin edges
        G4double altMin = fMinAltitude + i * fAltitudeBinWidth;
        G4double altMax = altMin + fAltitudeBinWidth;

        // See if we have data for this bin
        auto it = fAltitudeIonizationMap.find(i);

        if (it != fAltitudeIonizationMap.end())
        {
            const auto &data = it->second;

            // Simple atmospheric model with exponential decay of density with altitude
            G4double midAlt = (altMin + altMax) / 2.0;
            G4double densityFactor = std::exp(-midAlt * 0.14);
            G4double density = 1.225 * densityFactor;                       // kg/m³
            G4double pressure = 101325.0 * densityFactor;                   // Pa
            G4double temperature = 288.0 - (midAlt > 0 ? midAlt * 6.5 : 0); // K

            // Write data row
            outFile << altMin << "," << altMax << ","
                    << data.ionCount << "," << data.n2IonCount << "," << data.co2IonCount << "," << data.ch4IonCount << ","
                    << data.energyDep << "," << data.n2EnergyDep << "," << data.co2EnergyDep << "," << data.ch4EnergyDep << ","
                    << density << "," << temperature << "," << pressure << G4endl;
        }
        else
        {
            // Write zeros for bins with no data
            // Simple atmospheric model for empty bins
            G4double midAlt = (altMin + altMax) / 2.0;
            G4double densityFactor = std::exp(-midAlt * 0.14);
            G4double density = 1.225 * densityFactor;                       // kg/m³
            G4double pressure = 101325.0 * densityFactor;                   // Pa
            G4double temperature = 288.0 - (midAlt > 0 ? midAlt * 6.5 : 0); // K

            outFile << altMin << "," << altMax << ","
                    << "0,0,0,0,0.0,0.0,0.0,0.0,"
                    << density << "," << temperature << "," << pressure << G4endl;
        }
    }

    outFile.close();
    G4cout << "Altitude profile data exported to: " << filename << G4endl;
}
