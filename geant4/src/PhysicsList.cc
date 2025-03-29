#include "PhysicsList.hh"

#include "G4EmLivermorePhysics.hh"
#include "G4EmExtraPhysics.hh"
#include "G4DecayPhysics.hh"
#include "G4HadronElasticPhysics.hh"
#include "G4HadronInelasticQBBC.hh"
#include "G4HadronPhysicsQGSP_BERT.hh"
#include "G4IonPhysics.hh"
#include "G4StoppingPhysics.hh"
#include "G4SystemOfUnits.hh"
#include "G4UnitsTable.hh" // Added for G4BestUnit

// Physics list constructor - following the revised plan requirements
PhysicsList::PhysicsList()
    : G4VModularPhysicsList()
{
    G4int verboseLevel = 1;
    SetVerboseLevel(verboseLevel);

    // Set default cut value for all particle types
    // A lower cut means more accurate tracking but slower simulation
    defaultCutValue = 0.01 * mm;

    // Use QGSP_BERT hadronic physics as required for cosmic ray simulations
    RegisterPhysics(new G4HadronPhysicsQGSP_BERT());
    RegisterPhysics(new G4HadronElasticPhysics(verboseLevel));
    RegisterPhysics(new G4IonPhysics(verboseLevel));
    RegisterPhysics(new G4StoppingPhysics(verboseLevel));

    // EM Physics - use Livermore low-energy EM physics for accurate
    // ionization tracking down to ~250 eV as specified in the requirements
    RegisterPhysics(new G4EmLivermorePhysics(verboseLevel));

    // Add EM extra physics (gamma-nuclear, muon-nuclear, etc.)
    RegisterPhysics(new G4EmExtraPhysics(verboseLevel));

    // Add decay physics for unstable particles (pions, muons)
    RegisterPhysics(new G4DecayPhysics(verboseLevel));
}

PhysicsList::~PhysicsList()
{
    // Nothing to do here
}

void PhysicsList::SetCuts()
{
    // Set production cuts for particles
    // Lower cuts mean more accurate tracking of secondaries
    SetCutValue(0.1 * mm, "gamma");
    SetCutValue(0.01 * mm, "e-"); // Smaller cut for electrons for accurate ionization
    SetCutValue(0.01 * mm, "e+");
    SetCutValue(0.01 * mm, "proton");

    G4cout << "PhysicsList::SetCuts:";
    G4cout << " CutLength : " << G4BestUnit(defaultCutValue, "Length") << G4endl;
}
