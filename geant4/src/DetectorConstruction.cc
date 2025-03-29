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
      fMagFieldStrength(15.0 * tesla * 1e-6) // 10 μT as specified in the requirements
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

    // Get elements from NIST database for creating materials directly
    G4Element *elN = nist->FindOrBuildElement("N");
    G4Element *elO = nist->FindOrBuildElement("O");
    G4Element *elC = nist->FindOrBuildElement("C");
    G4Element *elH = nist->FindOrBuildElement("H");

    // Define early Earth atmosphere with 80% N₂, 15% CO₂, and 5% CH₄
    // Pressure: 0.1 atm (≈1.01×10⁴ Pa)
    // Temperature: ~230 K
    // Density: ~1.5×10⁻⁴ g/cm³
    G4double density = 1.5e-4 * g / cm3;
    G4double temperature = 230.0 * kelvin;
    G4double pressure = 0.1 * atmosphere;

    // Calculate proper number of molecules for desired volume ratios
    G4double numN2 = 0.80;  // 80% Nitrogen by volume
    G4double numCO2 = 0.15; // 15% Carbon Dioxide by volume
    G4double numCH4 = 0.05; // 5% Methane by volume
    G4double totalNum = numN2 + numCO2 + numCH4;

    // Create the atmosphere material directly using elements
    fEarlyAtmo = new G4Material("PrebioticAir", density, 3, kStateGas, temperature, pressure);

    // Create individual gas materials first
    G4Material *n2Gas = new G4Material("N2Gas", 1.25053 * g / L, 1, kStateGas, temperature, pressure);
    n2Gas->AddElement(elN, 2);

    G4Material *co2Gas = new G4Material("CO2Gas", 1.977 * g / L, 2, kStateGas, temperature, pressure);
    co2Gas->AddElement(elC, 1);
    co2Gas->AddElement(elO, 2);

    G4Material *ch4Gas = new G4Material("CH4Gas", 0.717 * g / L, 2, kStateGas, temperature, pressure);
    ch4Gas->AddElement(elC, 1);
    ch4Gas->AddElement(elH, 4);

    // Calculate mass fractions from the number of atoms
    G4double massN2 = numN2 * n2Gas->GetDensity();
    G4double massCO2 = numCO2 * co2Gas->GetDensity();
    G4double massCH4 = numCH4 * ch4Gas->GetDensity();
    G4double totalMass = massN2 + massCO2 + massCH4;

    // Add materials with correct mass fractions
    fEarlyAtmo->AddMaterial(n2Gas, massN2 / totalMass);
    fEarlyAtmo->AddMaterial(co2Gas, massCO2 / totalMass);
    fEarlyAtmo->AddMaterial(ch4Gas, massCH4 / totalMass);

    // Store these for later use
    fN2 = n2Gas;
    fCO2 = co2Gas;
    fCH4 = ch4Gas;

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
