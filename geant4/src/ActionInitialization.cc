#include "ActionInitialization.hh"
#include "PrimaryGeneratorAction.hh"
#include "RunAction.hh"
#include "EventAction.hh"
#include "SteppingAction.hh"
#include "G4SystemOfUnits.hh"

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
    // Actions for the master thread (in multi-threading mode)
    // Only RunAction is necessary for the master
    SetUserAction(new RunAction());
}

void ActionInitialization::Build() const
{
    // Primary generator - setup with specified energy
    PrimaryGeneratorAction *primaryGenerator = new PrimaryGeneratorAction();
    primaryGenerator->SetEnergy(fEnergy * MeV); // Convert to MeV with G4 units
    SetUserAction(primaryGenerator);

    // RunAction - for analysis manager setup
    RunAction *runAction = new RunAction();
    SetUserAction(runAction);

    // EventAction - needs RunAction for potential data sharing
    EventAction *eventAction = new EventAction(runAction);
    SetUserAction(eventAction);

    // SteppingAction - where we track ionization and energy deposition
    SteppingAction *steppingAction = new SteppingAction(runAction);
    SetUserAction(steppingAction);
}
