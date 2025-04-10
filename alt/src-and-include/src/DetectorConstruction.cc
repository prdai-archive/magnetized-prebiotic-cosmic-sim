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
#include "G4Region.hh"     // Added for region-based physics
#include "G4UserLimits.hh" // Added for step limits in regions
#include "G4Tubs.hh"       // For cylindrical volumes

DetectorConstruction::DetectorConstruction(G4bool enableMagField)
    : G4VUserDetectorConstruction(),
      fN2(nullptr),
      fCO2(nullptr),
      fCH4(nullptr),
      fEarlyAtmo(nullptr),
      fFieldMgr(nullptr),
      fMagField(nullptr),
      fEnableMagField(enableMagField),
      fMagFieldStrength(15.0 * tesla * 1e-6),
      fWorldSizeXY(5.0 * km),
      fWorldSizeZ(10.0 * km)
{
    DefineMaterials();
    DefineAtmosphericLayers();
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

    // Create individual gas materials first for use in atmospheric layers
    fN2 = new G4Material("N2Gas", 1.25053 * g / L, 1, kStateGas, temperature, pressure);
    fN2->AddElement(elN, 2);

    fCO2 = new G4Material("CO2Gas", 1.977 * g / L, 2, kStateGas, temperature, pressure);
    fCO2->AddElement(elC, 1);
    fCO2->AddElement(elO, 2);

    fCH4 = new G4Material("CH4Gas", 0.717 * g / L, 2, kStateGas, temperature, pressure);
    fCH4->AddElement(elC, 1);
    fCH4->AddElement(elH, 4);

    // Create default atmosphere material for backwards compatibility
    fEarlyAtmo = CreateAtmosphericMaterial("PrebioticAir", density, temperature, pressure, 0.80, 0.15, 0.05);

    // Print material information
    G4cout << "Created base materials for atmospheric layers:" << G4endl;
    G4cout << "  " << fN2->GetName() << ", density: " << G4BestUnit(fN2->GetDensity(), "Volumic Mass") << G4endl;
    G4cout << "  " << fCO2->GetName() << ", density: " << G4BestUnit(fCO2->GetDensity(), "Volumic Mass") << G4endl;
    G4cout << "  " << fCH4->GetName() << ", density: " << G4BestUnit(fCH4->GetDensity(), "Volumic Mass") << G4endl;
    G4cout << "  " << fEarlyAtmo->GetName() << ", density: " << G4BestUnit(fEarlyAtmo->GetDensity(), "Volumic Mass") << G4endl;
}

G4Material *DetectorConstruction::CreateAtmosphericMaterial(const G4String &name, G4double density,
                                                            G4double temperature, G4double pressure,
                                                            G4double n2Frac, G4double co2Frac, G4double ch4Frac)
{
    // Calculate mass fractions from the volume fractions
    G4double totalVolume = n2Frac + co2Frac + ch4Frac;
    G4double volumeN2 = n2Frac / totalVolume;
    G4double volumeCO2 = co2Frac / totalVolume;
    G4double volumeCH4 = ch4Frac / totalVolume;

    // Calculate mass fractions
    G4double massN2 = volumeN2 * fN2->GetDensity();
    G4double massCO2 = volumeCO2 * fCO2->GetDensity();
    G4double massCH4 = volumeCH4 * fCH4->GetDensity();
    G4double totalMass = massN2 + massCO2 + massCH4;

    // Create the mixed material
    G4Material *material = new G4Material(name, density, 3, kStateGas, temperature, pressure);
    material->AddMaterial(fN2, massN2 / totalMass);
    material->AddMaterial(fCO2, massCO2 / totalMass);
    material->AddMaterial(fCH4, massCH4 / totalMass);

    // Store the material in the map for later reference
    fMaterialsMap[name] = material;

    return material;
}

void DetectorConstruction::DefineAtmosphericLayers()
{
    // Clear any existing layers
    fAtmosphericLayers.clear();

    // Define 20 atmospheric layers from -10 km to +10 km, with properties changing with altitude
    // The central region (altitude = 0) is prebiotic Earth surface

    const G4int numLayers = 20;
    const G4double minAlt = -10.0 * km; // Bottom of simulation
    const G4double maxAlt = +10.0 * km; // Top of simulation
    const G4double layerHeight = (maxAlt - minAlt) / numLayers;

    // Base parameters at surface (altitude = 0)
    const G4double baseDensity = 1.5e-4 * g / cm3; // at altitude 0
    const G4double baseTemp = 230.0 * kelvin;      // at altitude 0
    const G4double basePress = 0.1 * atmosphere;   // at altitude 0

    G4cout << "Creating atmospheric layers:" << G4endl;

    // Create layers with properties that vary with altitude
    for (G4int i = 0; i < numLayers; i++)
    {
        G4double layerMin = minAlt + i * layerHeight;
        G4double layerMax = layerMin + layerHeight;
        G4double midAlt = (layerMin + layerMax) / 2.0; // midpoint altitude

        // Calculate altitude-dependent properties
        // Density decreases exponentially with altitude (atmospheric scale height ~8km)
        G4double altitudeKm = midAlt / km;
        G4double densityFactor = std::exp(-altitudeKm / 8.0);
        G4double layerDensity = baseDensity * densityFactor;

        // Temperature decreases with altitude in troposphere (lapse rate ~6.5K/km)
        // Above tropopause (~10km), temperature remains constant
        G4double layerTemp = baseTemp - std::min(altitudeKm, 10.0) * 6.5 * kelvin;

        // Pressure decreases with altitude according to barometric formula
        G4double layerPress = basePress * densityFactor;

        // Create material name for this layer
        std::ostringstream matName;
        matName << "AtmoLayer_" << i << "_" << altitudeKm << "km";

        // Create material with altitude-dependent composition
        // Lower altitudes have more CO2, higher altitudes have more N2
        G4double n2Fraction = 0.80 + 0.01 * altitudeKm;   // N2 increases with altitude
        G4double co2Fraction = 0.15 - 0.005 * altitudeKm; // CO2 decreases with altitude
        G4double ch4Fraction = 0.05 - 0.005 * altitudeKm; // CH4 decreases with altitude

        // Ensure fractions are in valid range
        n2Fraction = std::max(0.70, std::min(n2Fraction, 0.95));
        co2Fraction = std::max(0.03, std::min(co2Fraction, 0.20));
        ch4Fraction = std::max(0.02, std::min(ch4Fraction, 0.10));

        // Normalize to ensure they sum to 1.0
        G4double total = n2Fraction + co2Fraction + ch4Fraction;
        n2Fraction /= total;
        co2Fraction /= total;
        ch4Fraction /= total;

        // Create the material for this layer
        G4Material *layerMaterial = CreateAtmosphericMaterial(
            matName.str(), layerDensity, layerTemp, layerPress,
            n2Fraction, co2Fraction, ch4Fraction);

        // Create and store the atmospheric layer
        AtmosphericLayer layer;
        layer.minAltitude = layerMin / km; // Store in km for easier access
        layer.maxAltitude = layerMax / km; // Store in km for easier access
        layer.density = layerDensity / (g / cm3);
        layer.temperature = layerTemp / kelvin;
        layer.pressure = layerPress / atmosphere;
        layer.material = layerMaterial;

        fAtmosphericLayers.push_back(layer);

        // Print layer information
        G4cout << "  Layer " << i << ": "
               << layer.minAltitude << " to " << layer.maxAltitude << " km, "
               << "ρ=" << G4BestUnit(layerDensity, "Volumic Mass") << ", "
               << "T=" << G4BestUnit(layerTemp, "Temperature") << ", "
               << "P=" << G4BestUnit(layerPress, "Pressure") << ", "
               << "N2=" << n2Fraction * 100 << "%, "
               << "CO2=" << co2Fraction * 100 << "%, "
               << "CH4=" << ch4Fraction * 100 << "%"
               << G4endl;
    }

    G4cout << "Created " << fAtmosphericLayers.size() << " atmospheric layers" << G4endl;
}

G4Material *DetectorConstruction::GetAtmosphericMaterial(G4double altitude) const
{
    // Convert altitude to km if needed
    G4double altKm = altitude / km;

    // Find the layer containing this altitude
    for (const auto &layer : fAtmosphericLayers)
    {
        if (altKm >= layer.minAltitude && altKm < layer.maxAltitude)
        {
            return layer.material;
        }
    }

    // If outside all defined layers, return the default atmosphere
    return fEarlyAtmo;
}

G4double DetectorConstruction::GetAtmosphericDensity(G4double altitude) const
{
    // Convert altitude to km if needed
    G4double altKm = altitude / km;

    // Find the layer containing this altitude
    for (const auto &layer : fAtmosphericLayers)
    {
        if (altKm >= layer.minAltitude && altKm < layer.maxAltitude)
        {
            return layer.density * (g / cm3);
        }
    }

    // If outside all defined layers, return the default density
    return fEarlyAtmo->GetDensity();
}

G4VPhysicalVolume *DetectorConstruction::Construct()
{
    // Create the world volume
    return ConstructAtmosphere();
}

G4VPhysicalVolume *DetectorConstruction::ConstructAtmosphere()
{
    // Create a world box large enough to contain all atmospheric layers
    G4Box *worldBox = new G4Box("World", fWorldSizeXY, fWorldSizeXY, fWorldSizeZ);

    // Use vacuum as the world material
    G4NistManager *nist = G4NistManager::Instance();
    G4Material *vacuum = nist->FindOrBuildMaterial("G4_Galactic");

    G4LogicalVolume *worldLV = new G4LogicalVolume(worldBox, vacuum, "WorldLV");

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

    // Now place each atmospheric layer as a slab
    G4double layerThickness = 2.0 * fWorldSizeZ / fAtmosphericLayers.size();
    G4double currentZ = -fWorldSizeZ + layerThickness / 2.0; // Start at bottom of world

    for (size_t i = 0; i < fAtmosphericLayers.size(); i++)
    {
        const auto &layer = fAtmosphericLayers[i];
        G4Material *material = layer.material;

        // Create a box for this layer
        std::ostringstream name;
        name << "AtmoLayer_" << i;

        G4Box *layerBox = new G4Box(name.str(),
                                    fWorldSizeXY,
                                    fWorldSizeXY,
                                    layerThickness / 2.0);

        G4LogicalVolume *layerLV = new G4LogicalVolume(
            layerBox, material, name.str() + "_LV");

        // Place the layer at the correct z position
        new G4PVPlacement(nullptr,
                          G4ThreeVector(0, 0, currentZ),
                          layerLV,
                          name.str() + "_PV",
                          worldLV,
                          false,
                          i,
                          true);

        // Create a region for this layer for specialized physics cuts
        G4Region *layerRegion = new G4Region(name.str() + "_Region");
        layerLV->SetRegion(layerRegion);
        layerRegion->AddRootLogicalVolume(layerLV);

        // Set production cuts specific to this layer's density
        // Lower cuts (more detailed tracking) in higher density regions
        G4double densityFactor = layer.density / (1.5e-4); // relative to base density
        G4double cutValue = 0.1 * mm / densityFactor;      // scale inversely with density

        // Set step limits based on layer properties
        G4UserLimits *stepLimits = new G4UserLimits(cutValue);
        layerLV->SetUserLimits(stepLimits);

        // Move to next layer position
        currentZ += layerThickness;
    }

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
