#ifndef SteppingAction_h
#define SteppingAction_h 1

#include "G4UserSteppingAction.hh"
#include "globals.hh"
#include <map>
#include <tuple>
#include <vector>
#include "AnalysisIds.hh"

class G4Step;
class RunAction;
class DetectorConstruction;

// Struct to hold ionization data for each altitude bin
struct AltitudeIonization
{
    G4double minAltitude;     // Lower boundary in km
    G4double maxAltitude;     // Upper boundary in km
    G4int ionizationCount;    // Number of ionization events
    G4double energyDeposited; // Total energy deposited in this layer (keV)
    G4int n2IonizationCount;  // N2-specific ionization events
    G4int co2IonizationCount; // CO2-specific ionization events
    G4int ch4IonizationCount; // CH4-specific ionization events
};

class SteppingAction : public G4UserSteppingAction
{
public:


    SteppingAction(RunAction *runAction, DetectorConstruction *detector);
    virtual ~SteppingAction();
    virtual void UserSteppingAction(const G4Step *step);

    // Methods to access altitude-segmented ionization data
    const std::vector<AltitudeIonization> &GetAltitudeIonizationData() const { return fAltitudeIonizationData; }
    void InitializeAltitudeBins(G4int numBins, G4double minAlt, G4double maxAlt);
    void RecordIonizationByAltitude(G4double altitude, G4double edep, const G4String &material);

private:
    RunAction *fRunAction;
    DetectorConstruction *fDetector;
   
    




    // Map to store initial electron data:
    // key=trackID, value=(initX,initY,initZ,initPx,initPy,initPz,startTime)
    std::map<G4int, std::tuple<G4double, G4double, G4double, G4double, G4double, G4double, G4double>> fElectronInitData;

    // Altitude-segmented ionization data
    std::vector<AltitudeIonization> fAltitudeIonizationData;
    G4int fNumAltitudeBins;
    G4double fMinAltitude;
    G4double fMaxAltitude;
    G4double fAltitudeBinWidth;
};

#endif
