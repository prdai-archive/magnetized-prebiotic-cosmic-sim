#include "PhysicsList.hh"

#include "G4EmLivermorePhysics.hh"
#include "G4EmStandardPhysics.hh"
#include "G4EmExtraPhysics.hh"
#include "G4DecayPhysics.hh"
#include "G4HadronElasticPhysics.hh"
#include "G4HadronInelasticQBBC.hh"
#include "G4IonPhysics.hh"
#include "G4StoppingPhysics.hh"
#include "G4SystemOfUnits.hh"

// Physics list constructor
PhysicsList::PhysicsList()
    : G4VModularPhysicsList()
{
    // Set the default cut value to a small value for good electrons tracking
    defaultCutValue = 0.1 * mm;

    // Use FTFP_BERT base physics processes - standard hadronic processes
    // for high-energy cosmic ray interactions
    RegisterPhysics(new G4HadronElasticPhysics());
    RegisterPhysics(new G4HadronInelasticQBBC());
    RegisterPhysics(new G4IonPhysics());
    RegisterPhysics(new G4StoppingPhysics());

    // EM Physics - use Livermore low-energy EM physics
    // which provides better accuracy for low-energy electrons down to ~250 eV
    RegisterPhysics(new G4EmLivermorePhysics());

    // Add EM extra physics (gamma-nuclear, muon-nuclear)
    RegisterPhysics(new G4EmExtraPhysics());

    // Add decay physics for unstable particles
    RegisterPhysics(new G4DecayPhysics());

    SetVerboseLevel(1);
}

PhysicsList::~PhysicsList()
{
}

void PhysicsList::SetCuts()
{
    // Set production cuts for particles
    // Lower cuts mean more accurate tracking but slower simulation
    SetCutValue(0.1 * mm, "gamma");
    SetCutValue(0.01 * mm, "e-");
    SetCutValue(0.01 * mm, "e+");
    SetCutValue(0.1 * mm, "proton");
}
