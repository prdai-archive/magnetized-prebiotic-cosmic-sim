#ifndef SteppingAction_h
#define SteppingAction_h 1

#include "G4UserSteppingAction.hh"
#include "globals.hh"
#include <map>
#include <tuple>

class G4Step;
class RunAction;

class SteppingAction : public G4UserSteppingAction
{
public:
    SteppingAction(RunAction *runAction);
    virtual ~SteppingAction();
    virtual void UserSteppingAction(const G4Step *step);

private:
    RunAction *fRunAction;

    // Map to store initial electron data:
    // key=trackID, value=(initX,initY,initZ,initPx,initPy,initPz,startTime)
    std::map<G4int, std::tuple<G4double, G4double, G4double, G4double, G4double, G4double, G4double>> fElectronInitData;
};

#endif
