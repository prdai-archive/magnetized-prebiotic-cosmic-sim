#ifndef DetectorConstruction_h
#define DetectorConstruction_h 1

#include "G4VUserDetectorConstruction.hh"
#include "globals.hh"
#include <vector>
#include <map>

class G4VPhysicalVolume;
class G4LogicalVolume;
class G4Material;
class G4FieldManager;
class G4UniformMagField;

// Structure to hold atmospheric layer parameters
struct AtmosphericLayer
{
    G4double minAltitude; // Lower boundary in km
    G4double maxAltitude; // Upper boundary in km
    G4double density;     // Density in g/cm³
    G4double temperature; // Temperature in Kelvin
    G4double pressure;    // Pressure in atmosphere units
    G4Material *material; // Material pointer
};

class DetectorConstruction : public G4VUserDetectorConstruction
{
public:
    DetectorConstruction(G4bool enableMagField = true);
    virtual ~DetectorConstruction();

    virtual G4VPhysicalVolume *Construct();

    void SetMagField(G4bool enable) { fEnableMagField = enable; }
    G4bool GetMagField() const { return fEnableMagField; }

    // Methods to access atmospheric profile information
    const std::vector<AtmosphericLayer> &GetAtmosphericProfile() const { return fAtmosphericLayers; }
    G4Material *GetAtmosphericMaterial(G4double altitude) const;
    G4double GetAtmosphericDensity(G4double altitude) const;

private:
    void DefineMaterials();
    G4VPhysicalVolume *ConstructAtmosphere();
    G4Material *CreateAtmosphericMaterial(const G4String &name, G4double density,
                                          G4double temperature, G4double pressure,
                                          G4double n2Frac, G4double co2Frac, G4double ch4Frac);
    void DefineAtmosphericLayers();

    G4Material *fN2;
    G4Material *fCO2;
    G4Material *fCH4;
    G4Material *fEarlyAtmo; // Default atmosphere (for backwards compatibility)

    G4FieldManager *fFieldMgr;
    G4UniformMagField *fMagField;
    G4bool fEnableMagField;
    G4double fMagFieldStrength;

    // Atmospheric profile data
    std::vector<AtmosphericLayer> fAtmosphericLayers;
    std::map<G4String, G4Material *> fMaterialsMap;

    // Simulation volume settings
    G4double fWorldSizeXY;
    G4double fWorldSizeZ;
};

#endif
