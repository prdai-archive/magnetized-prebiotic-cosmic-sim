#include "PrimaryGeneratorAction.hh"

#include "G4ParticleGun.hh"
#include "G4ParticleTable.hh"
#include "G4ParticleDefinition.hh"
#include "G4SystemOfUnits.hh"
#include "G4Event.hh"
#include "G4Proton.hh"

PrimaryGeneratorAction::PrimaryGeneratorAction()
    : G4VUserPrimaryGeneratorAction(),
      fParticleGun(nullptr),
      fEnergy(100.0 * MeV)
{
    // Create a particle gun with a single proton
    fParticleGun = new G4ParticleGun(1);

    // Configure the particle gun to shoot protons vertically downward
    // from the top of our simulation volume
    fParticleGun->SetParticleDefinition(G4Proton::ProtonDefinition());
    fParticleGun->SetParticleEnergy(fEnergy);
    fParticleGun->SetParticleMomentumDirection(G4ThreeVector(0., 0., -1.)); // downward
    fParticleGun->SetParticlePosition(G4ThreeVector(0., 0., 4.9 * km));     // just below top surface
}

PrimaryGeneratorAction::~PrimaryGeneratorAction()
{
    delete fParticleGun;
}

void PrimaryGeneratorAction::GeneratePrimaries(G4Event *event)
{
    // For each event, generate one primary proton with the configured parameters
    fParticleGun->GeneratePrimaryVertex(event);
}
