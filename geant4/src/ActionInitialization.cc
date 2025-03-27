#include "ActionInitialization.hh"
#include "PrimaryGeneratorAction.hh"
#include "RunAction.hh"
#include "EventAction.hh"
#include "SteppingAction.hh"
#include "G4SystemOfUnits.hh" // Add GEANT4 units

ActionInitialization::ActionInitialization(double energy)
    : G4VUserActionInitialization(),
      fEnergy(energy)
{
}

ActionInitialization::~ActionInitialization()
{
}

void ActionInitialization::BuildForMaster() const
{
    // Actions for the master thread only (in multi-threading mode)
    SetUserAction(new RunAction());
}

void ActionInitialization::Build() const
{
    // Primary generator
    PrimaryGeneratorAction *primaryGenerator = new PrimaryGeneratorAction();
    // Set energy - Note: fEnergy is already in MeV from main.cc
    primaryGenerator->SetEnergy(fEnergy);
    SetUserAction(primaryGenerator);

    // Other user actions
    RunAction *runAction = new RunAction();
    SetUserAction(runAction);

    EventAction *eventAction = new EventAction(runAction);
    SetUserAction(eventAction);

    SteppingAction *steppingAction = new SteppingAction(runAction);
    SetUserAction(steppingAction);
}
