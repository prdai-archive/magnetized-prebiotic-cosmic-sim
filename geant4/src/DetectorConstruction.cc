#include "DetectorConstruction.hh"

#include "G4RunManager.hh"
#include "G4NistManager.hh"
#include "G4Box.hh"
#include "G4LogicalVolume.hh"
#include "G4PVPlacement.hh"
#include "G4SystemOfUnits.hh"
#include "G4UniformMagField.hh"
#include "G4FieldManager.hh"
#include "G4TransportationManager.hh"
#include "G4SDManager.hh"

DetectorConstruction::DetectorConstruction(G4bool enableMagField)
    : G4VUserDetectorConstruction(),
      fN2(nullptr),
      fCO2(nullptr),
      fCH4(nullptr),
      fEarlyAtmo(nullptr),
      fFieldMgr(nullptr),
      fMagField(nullptr),
      fEnableMagField(enableMagField),
      fMagFieldStrength(10.0 * tesla * 1e-6) // Use tesla with conversion instead of microtesla
{
}

DetectorConstruction::~DetectorConstruction()
{
    delete fMagField;
    delete fFieldMgr;
}

G4VPhysicalVolume *DetectorConstruction::Construct()
{
    DefineMaterials();
    return ConstructAtmosphere();
}

void DetectorConstruction::DefineMaterials()
{
    // Get materials from NIST database
    G4NistManager *nist = G4NistManager::Instance();

    // Define the three main gases in our prebiotic atmosphere
    fN2 = nist->FindOrBuildMaterial("G4_NITROGEN");
    fCO2 = nist->FindOrBuildMaterial("G4_CARBON_DIOXIDE");
    fCH4 = nist->FindOrBuildMaterial("G4_METHANE");

    // Define the prebiotic atmosphere composition
    // Using a density representing ~0.1 atm at around 30km altitude
    G4double density = 1.5e-4 * g / cm3;
    fEarlyAtmo = new G4Material("PrebioticAir", density, 3);
    fEarlyAtmo->AddMaterial(fN2, 0.80);  // 80% Nitrogen
    fEarlyAtmo->AddMaterial(fCO2, 0.15); // 15% Carbon Dioxide
    fEarlyAtmo->AddMaterial(fCH4, 0.05); // 5% Methane
}

G4VPhysicalVolume *DetectorConstruction::ConstructAtmosphere()
{
    // Create a 10x10x10 km cube representing the atmosphere at ~0.1 atm
    G4Box *worldBox = new G4Box("World", 5 * km, 5 * km, 5 * km);
    G4LogicalVolume *worldLV = new G4LogicalVolume(worldBox, fEarlyAtmo, "WorldLV");

    // Create the physical volume placement (no rotation, at origin)
    G4VPhysicalVolume *worldPV =
        new G4PVPlacement(nullptr,         // no rotation
                          G4ThreeVector(), // at (0,0,0)
                          worldLV,         // its logical volume
                          "World",         // its name
                          nullptr,         // its mother volume
                          false,           // no boolean operation
                          0,               // copy number
                          true);           // checking overlaps

    // Add magnetic field if enabled
    if (fEnableMagField)
    {
        // Define a uniform magnetic field along Z axis (vertical)
        G4ThreeVector fieldVector(0.0, 0.0, fMagFieldStrength);
        fMagField = new G4UniformMagField(fieldVector);

        // Create field manager and associate it with the logical volume
        fFieldMgr = new G4FieldManager(fMagField);
        worldLV->SetFieldManager(fFieldMgr, true);

        G4cout << "Magnetic field enabled: " << fMagFieldStrength / (tesla * 1e-6)
               << " μT along Z axis" << G4endl;
    }
    else
    {
        G4cout << "Magnetic field disabled" << G4endl;
    }

    return worldPV;
}
