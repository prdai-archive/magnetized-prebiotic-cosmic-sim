#include "ActionInitialization.hh"
#include "PrimaryGeneratorAction.hh"
#include "RunAction.hh"
#include "EventAction.hh"
#include "SteppingAction.hh"
#include "DetectorConstruction.hh"
#include "G4RunManager.hh"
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

    // Get detector construction from run manager
    const DetectorConstruction *detConstruction =
        static_cast<const DetectorConstruction *>(G4RunManager::GetRunManager()->GetUserDetectorConstruction());

    // SteppingAction - where we track ionization and energy deposition
    // Now needs both RunAction and DetectorConstruction for altitude-segmented tracking
    SteppingAction *steppingAction = new SteppingAction(runAction, const_cast<DetectorConstruction *>(detConstruction));
    SetUserAction(steppingAction);
}
