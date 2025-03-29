#ifndef RunAction_h
#define RunAction_h 1

#include "G4UserRunAction.hh"
#include "globals.hh"
#include <map>

class G4Run;

// Structure to track electron time data
struct ElectronTimeData
{
    G4int activeElectrons = 0;
    G4double energyDeposition = 0.0;
};

class RunAction : public G4UserRunAction
{
public:
    RunAction();
    virtual ~RunAction();

    virtual void BeginOfRunAction(const G4Run *run);
    virtual void EndOfRunAction(const G4Run *run);

    // Methods to record and retrieve electron time data
    void RecordElectronTime(G4double time, G4double energyDep);
    G4double GetMaxElectronTime() const;

private:
    G4String fOutputFilename;
    G4double fMaxElectronTime; // Maximum electron time observed

    // Map to store electron time analysis data: key=time, value=data
    std::map<G4double, ElectronTimeData> fElectronTimeMap;
};

#endif
