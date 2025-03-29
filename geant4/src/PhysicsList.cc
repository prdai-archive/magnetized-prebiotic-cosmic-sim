#include "PhysicsList.hh"
#include "G4EmLivermorePhysics.hh"
#include "G4EmStandardPhysics_option4.hh"
#include "G4EmExtraPhysics.hh"
#include "G4DecayPhysics.hh"
#include "G4HadronElasticPhysics.hh"
#include "G4HadronInelasticQBBC.hh"
#include "G4HadronPhysicsQGSP_BERT.hh"
#include "G4IonPhysics.hh"
#include "G4StoppingPhysics.hh"
#include "G4SystemOfUnits.hh"
#include "G4UnitsTable.hh" // Added for G4BestUnit
#include "G4ProductionCutsTable.hh"
#include "G4EmParameters.hh"
#include "G4PhysicsListHelper.hh"
#include "G4ParticleDefinition.hh"
#include "G4ProcessManager.hh"
#include "G4Electron.hh"
#include "G4MuonPlus.hh"
#include "G4MuonMinus.hh"
#include "G4Gamma.hh"
#include "G4Proton.hh"
#include "G4LossTableManager.hh"

// Physics list constructor - following the revised plan requirements
PhysicsList::PhysicsList()
    : G4VModularPhysicsList(),
      verboseLevel(1)
{
    SetVerboseLevel(verboseLevel);

    // Set default cut value for all particle types
    // A lower cut means more accurate tracking but slower simulation
    defaultCutValue = 0.0005 * mm; // Decreased further for ultra-high accuracy

    // Use QGSP_BERT hadronic physics as required for cosmic ray simulations
    RegisterPhysics(new G4HadronPhysicsQGSP_BERT());
    RegisterPhysics(new G4HadronElasticPhysics(verboseLevel));
    RegisterPhysics(new G4IonPhysics(verboseLevel));
    RegisterPhysics(new G4StoppingPhysics(verboseLevel));

    // EM Physics options - use both Livermore and option4 for maximum accuracy
    // Livermore for low-energy electrons
    RegisterPhysics(new G4EmLivermorePhysics(verboseLevel));

    // Add EM extra physics (gamma-nuclear, muon-nuclear, etc.)
    RegisterPhysics(new G4EmExtraPhysics(verboseLevel));

    // Add decay physics for unstable particles (pions, muons)
    RegisterPhysics(new G4DecayPhysics(verboseLevel));

    // Configure EM parameters for ultra-high accuracy
    G4EmParameters *emParams = G4EmParameters::Instance();
    emParams->SetFluo(true);                               // Enable fluorescence
    emParams->SetAuger(true);                              // Enable Auger electrons
    emParams->SetPixe(true);                               // Enable PIXE
    emParams->SetDeexcitationIgnoreCut(true);              // Ignore production cuts for deexcitation
    emParams->SetLateralDisplacement(true);                // Enable lateral displacement
    emParams->SetMscStepLimitType(fUseDistanceToBoundary); // Most accurate step limit type
    emParams->SetMscLateralDisplacement(true);             // Enable MSC lateral displacement
    emParams->SetMuHadLateralDisplacement(true);           // Enable muon lateral displacement

    // Additional parameters for highest accuracy
    emParams->SetStepFunction(0.1, 0.02 * mm);  // Smaller step function for higher precision
    emParams->SetMinEnergy(10 * eV);            // Track electrons down to 10 eV
    emParams->SetMaxEnergy(1 * GeV);            // Upper limit for physics tables
    emParams->SetDEDXBinningForCSDARange(true); // Better binning for CSDA range
    emParams->SetMscRangeFactor(0.01);          // Better simulation near boundaries
    emParams->SetApplyCuts(true);               // Apply production cuts for all particles
    emParams->SetUseMottCorrection(true);       // Mott corrections for electrons/positrons

    // Set highest accuracy options particularly for electron effects
    G4LossTableManager::Instance()->SetVerbose(0);
    G4LossTableManager::Instance()->SetStepFunction(0.1, 0.02 * mm);
}

PhysicsList::~PhysicsList()
{
    // Nothing to do here
}

void PhysicsList::SetCuts()
{
    // For burst mode simulation and electron tracking, we need extremely low cuts
    // Ultra-fine production cuts for electrons to get the most accurate trajectories
    // Lower cuts mean more accurate tracking of secondaries but slower simulation

    // First set a default reasonably low cut for all particles
    SetCutValue(0.01 * mm, "gamma");
    SetCutValue(0.0005 * mm, "e-"); // Ultra low cut for electrons
    SetCutValue(0.0005 * mm, "e+"); // Same for positrons
    SetCutValue(0.01 * mm, "proton");

    // Print information
    const G4ProductionCutsTable *cuts_table = G4ProductionCutsTable::GetProductionCutsTable();
    if (verboseLevel > 0)
    {
        cuts_table->DumpCouples();
    }

    G4cout << "PhysicsList::SetCuts:";
    G4cout << " CutLength : " << G4BestUnit(defaultCutValue, "Length") << G4endl;
    G4cout << "PhysicsList: Using optimized settings for burst mode proton beam simulation" << G4endl;
    G4cout << "PhysicsList: Accuracy set to maximum for electron tracking" << G4endl;
    G4cout << "PhysicsList: Extended tracking of electrons down to 10 eV energy" << G4endl;
}
