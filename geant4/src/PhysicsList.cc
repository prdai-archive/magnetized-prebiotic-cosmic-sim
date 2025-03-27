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
    // Initialize with the reference physics list
    G4PhysListFactory factory;
    G4VModularPhysicsList *physList = factory.GetReferencePhysList("FTFP_BERT");

    // Copy the physics constructors from the reference list
    for (G4int i = 0; i < physList->GetPhysicsListSize(); ++i)
    {
        G4VPhysicsConstructor *elem = const_cast<G4VPhysicsConstructor *>(physList->GetPhysics(i));
        if (elem)
        {
            RegisterPhysics(elem);
        }
    }

    // Register low-energy EM physics for accurate ionization
    RegisterPhysics(new G4EmLivermorePhysics());

    // Add decay physics for any unstable particles
    RegisterPhysics(new G4DecayPhysics());

    // Optional: add additional physics as needed
    // RegisterPhysics(new G4HadronElasticPhysics());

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
