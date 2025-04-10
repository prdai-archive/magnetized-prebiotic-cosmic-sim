#include "PrimaryGeneratorAction.hh"
#include "G4ParticleGun.hh"
#include "G4ParticleTable.hh"
#include "G4ParticleDefinition.hh"
#include "G4SystemOfUnits.hh"
#include "G4Event.hh"
#include "G4Proton.hh"
#include "G4RandomDirection.hh"
#include "Randomize.hh"

PrimaryGeneratorAction::PrimaryGeneratorAction()
    : G4VUserPrimaryGeneratorAction(),
      fParticleGun(nullptr),
      fEnergy(2000.0 * MeV),
      fBurstMode(true),
      fBurstDuration(1.0 * us) // Define burst duration (1 microsecond)
{
    // Create a particle gun with a single proton
    fParticleGun = new G4ParticleGun(1);

    // Configure the particle gun to shoot protons vertically downward (-z)
    // from the top of our simulation volume
    // This ensures protons travel opposite to the magnetic field direction (+z)
    fParticleGun->SetParticleDefinition(G4Proton::ProtonDefinition());
    fParticleGun->SetParticleEnergy(fEnergy);
    fParticleGun->SetParticleMomentumDirection(G4ThreeVector(0., 0., -1.)); // downward (-z)
    fParticleGun->SetParticlePosition(G4ThreeVector(0., 0., 4.9 * km));     // just below top surface
}

PrimaryGeneratorAction::~PrimaryGeneratorAction()
{
    delete fParticleGun;
}

void PrimaryGeneratorAction::GeneratePrimaries(G4Event *event)
{
    // Update the energy (in case it was changed externally)
    fParticleGun->SetParticleEnergy(fEnergy);

    if (fBurstMode)
    {
        // Generate burst: Create position and time variations for the burst
        // Get the primary position
        G4ThreeVector basePosition = G4ThreeVector(0., 0., 4.9 * km);

        // Add small random lateral displacement (1m radius)
        G4double dx = 1.0 * m * (G4UniformRand() - 0.5);
        G4double dy = 1.0 * m * (G4UniformRand() - 0.5);

        // Set particle position with small variation in X and Y
        fParticleGun->SetParticlePosition(G4ThreeVector(dx, dy, basePosition.z()));

        // Set particle time within the burst duration window
        G4double time = G4UniformRand() * fBurstDuration;
        fParticleGun->SetParticleTime(time);
    }

    // Generate the primary vertex
    fParticleGun->GeneratePrimaryVertex(event);
}

void PrimaryGeneratorAction::SetBurstMode(G4bool mode)
{
    fBurstMode = mode;
}

void PrimaryGeneratorAction::SetBurstDuration(G4double duration)
{
    fBurstDuration = duration;
}
