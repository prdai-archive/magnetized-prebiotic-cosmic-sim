#include "DetectorConstruction.hh"

#include "G4NistManager.hh"
#include "G4Box.hh"
#include "G4LogicalVolume.hh"
#include "G4PVPlacement.hh"
#include "G4SystemOfUnits.hh"
#include "G4UniformMagField.hh"
#include "G4FieldManager.hh"
#include "G4TransportationManager.hh"
#include "G4ChordFinder.hh"
#include "G4Element.hh"
#include "G4UnitsTable.hh" // Added for G4BestUnit

DetectorConstruction::DetectorConstruction(G4bool enableMagField)
    : G4VUserDetectorConstruction(),
      fN2(nullptr),
      fCO2(nullptr),
      fCH4(nullptr),
      fEarlyAtmo(nullptr),
      fFieldMgr(nullptr),
      fMagField(nullptr),
      fEnableMagField(enableMagField),
      fMagFieldStrength(10.0 * tesla * 1e-6) // 10 μT as specified in the requirements
{
    DefineMaterials();
}

DetectorConstruction::~DetectorConstruction()
{
    delete fMagField;
    delete fFieldMgr;
}

void DetectorConstruction::DefineMaterials()
{
    G4NistManager *nist = G4NistManager::Instance();

    // Get materials from NIST database
    fN2 = nist->FindOrBuildMaterial("G4_NITROGEN");
    fCO2 = nist->FindOrBuildMaterial("G4_CARBON_DIOXIDE");
    fCH4 = nist->FindOrBuildMaterial("G4_METHANE");

    // Define early Earth atmosphere with 80% N₂, 15% CO₂, and 5% CH₄
    // Pressure: 0.1 atm (≈1.01×10⁴ Pa)
    // Temperature: ~230 K
    // Density: ~1.5×10⁻⁴ g/cm³
    G4double density = 1.5e-4 * g / cm3;
    G4double temperature = 230.0 * kelvin;
    G4double pressure = 0.1 * atmosphere;

    fEarlyAtmo = new G4Material("PrebioticAir", density, 3, kStateGas, temperature, pressure);
    fEarlyAtmo->AddMaterial(fN2, 0.80);  // 80% Nitrogen by volume
    fEarlyAtmo->AddMaterial(fCO2, 0.15); // 15% Carbon Dioxide by volume
    fEarlyAtmo->AddMaterial(fCH4, 0.05); // 5% Methane by volume

    // Print material information
    G4cout << "Created early Earth atmosphere material:" << G4endl;
    G4cout << "  " << fEarlyAtmo->GetName()
           << ", density: " << G4BestUnit(fEarlyAtmo->GetDensity(), "Volumic Mass")
           << ", temperature: " << G4BestUnit(temperature, "Temperature")
           << ", pressure: " << G4BestUnit(pressure, "Pressure") << G4endl;
}

G4VPhysicalVolume *DetectorConstruction::Construct()
{
    // Create the world volume
    return ConstructAtmosphere();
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
        // Define a uniform magnetic field along Z axis (vertical upward)
        // This matches the revised plan with field along +z and protons along -z
        G4ThreeVector fieldVector(0.0, 0.0, fMagFieldStrength);
        fMagField = new G4UniformMagField(fieldVector);

        // Create field manager with appropriate integrator for accurate field navigation
        fFieldMgr = new G4FieldManager(fMagField);

        // Add a chord finder with appropriate parameters
        G4double minStep = 0.01 * mm; // Minimum step for integration
        G4ChordFinder *chordFinder = new G4ChordFinder(fMagField, minStep);
        fFieldMgr->SetChordFinder(chordFinder);

        // Associate the field manager with the logical volume
        worldLV->SetFieldManager(fFieldMgr, true);

        G4cout << "Magnetic field enabled: " << fMagFieldStrength / (tesla * 1e-6)
               << " μT along +Z axis (upward)" << G4endl;
    }
    else
    {
        G4cout << "Magnetic field disabled" << G4endl;
    }

    return worldPV;
}
