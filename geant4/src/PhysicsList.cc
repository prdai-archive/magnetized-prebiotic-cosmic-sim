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
#include "G4PhysListFactory.hh"

PhysicsList::PhysicsList()
    : G4VModularPhysicsList()
{
    // Initialize with the reference physics list (FTFP_BERT)
    // Register the standard physics processes directly instead of trying
    // to copy from an existing list

    // Register EM physics
    RegisterPhysics(new G4EmStandardPhysics());

    // Register low-energy EM physics for accurate ionization
    RegisterPhysics(new G4EmLivermorePhysics());

    // Add decay physics for any unstable particles
    RegisterPhysics(new G4DecayPhysics());

    // Add hadronic physics
    RegisterPhysics(new G4HadronElasticPhysics());
    RegisterPhysics(new G4HadronInelasticQBBC());

    // Add ion physics
    RegisterPhysics(new G4IonPhysics());

    // Add stopping physics
    RegisterPhysics(new G4StoppingPhysics());

    // Add extra EM physics (gamma nuclear, muon nuclear, etc.)
    RegisterPhysics(new G4EmExtraPhysics());

    SetVerboseLevel(1);
}

PhysicsList::~PhysicsList()
{
}

void PhysicsList::SetCuts()
{
    // Set cuts for particles
    // Lower cuts mean more accurate tracking but slower simulation
    SetCutValue(0.1 * mm, "gamma");
    SetCutValue(0.01 * mm, "e-");
    SetCutValue(0.01 * mm, "e+");
    SetCutValue(0.1 * mm, "proton");
}
