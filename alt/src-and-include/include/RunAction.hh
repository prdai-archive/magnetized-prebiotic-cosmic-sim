#ifndef RunAction_h
#define RunAction_h 1

#include "G4UserRunAction.hh"
#include "globals.hh"
#include <map>
#include <vector>
#include "AnalysisIds.hh"

class G4Run;

// Structure to track electron time data
struct ElectronTimeData
{
    G4int activeElectrons = 0;
    G4double energyDeposition = 0.0;
};

// Structure to track ionization data by altitude layer with gas component details
struct IonizationData
{
    G4int ionCount = 0;
    G4double energyDep = 0.0;
    G4int n2IonCount = 0;        // N2-specific ionizations
    G4int co2IonCount = 0;       // CO2-specific ionizations
    G4int ch4IonCount = 0;       // CH4-specific ionizations
    G4double n2EnergyDep = 0.0;  // Energy deposited in N2
    G4double co2EnergyDep = 0.0; // Energy deposited in CO2
    G4double ch4EnergyDep = 0.0; // Energy deposited in CH4
};

// Structure to hold boundary data for particles
struct BoundaryEscapeData
{
    G4int count = 0;             // Number of particles escaping at this altitude
    G4double totalEnergy = 0.0;  // Total energy of escaping particles
    G4double avgDirection = 0.0; // Average direction (-1 = down, +1 = up)
};

class RunAction : public G4UserRunAction
{
public:


    RunAction();
    virtual ~RunAction();

    virtual void BeginOfRunAction(const G4Run *run);
    virtual void EndOfRunAction(const G4Run *run);

    #ifdef G4MULTITHREADED
    virtual void Merge(const G4Run* run);
#endif

    // Methods to record and retrieve electron time data
    void RecordElectronTime(G4double time, G4double energyDep);
    G4double GetMaxElectronTime() const;

    // Method to record ionization events by altitude layer with specific gas information
    void RecordIonizationByAltitude(G4double altitude, G4double energyDep, const G4String &material);

    // Method to record particles escaping at boundaries
    void RecordBoundaryEscape(G4double altitude, G4double energy, G4double direction);

    // Method to initialize altitude bins for statistics
    void InitializeAltitudeBins(G4int numBins, G4double minAlt, G4double maxAlt);

    // Method to export altitude-segmented data for AtChem2 integration
    void ExportAltitudeProfileData(const G4String &filename) const;

private:
    

    G4String fOutputFilename;
    G4double fMaxElectronTime; // Maximum electron time observed

    // Map to store electron time analysis data: key=time, value=data
    std::map<G4double, ElectronTimeData> fElectronTimeMap;

    // Map to store ionization data by altitude bin: key=altitude bin, value=data
    std::map<G4int, IonizationData> fAltitudeIonizationMap;

    // Map to store boundary escape data: key=altitude bin, value=data
    std::map<G4int, BoundaryEscapeData> fBoundaryEscapeMap;

    // Altitude binning parameters
    G4int fNumAltitudeBins;
    G4double fMinAltitude; // in km
    G4double fMaxAltitude; // in km
    G4double fAltitudeBinWidth;

    // Helper function to get bin number from altitude
    G4int GetAltitudeBin(G4double altitude) const;
};

#endif
