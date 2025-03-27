#ifndef DetectorConstruction_h
#define DetectorConstruction_h 1

#include "G4VUserDetectorConstruction.hh"
#include "globals.hh"

class G4VPhysicalVolume;
class G4LogicalVolume;
class G4Material;
class G4FieldManager;
class G4UniformMagField;

class DetectorConstruction : public G4VUserDetectorConstruction
{
public:
    DetectorConstruction(G4bool enableMagField = true);
    virtual ~DetectorConstruction();

    virtual G4VPhysicalVolume *Construct();
    void SetMagField(G4bool enable) { fEnableMagField = enable; }
    G4bool GetMagField() const { return fEnableMagField; }

private:
    void DefineMaterials();
    G4VPhysicalVolume *ConstructAtmosphere();

    G4Material *fN2;
    G4Material *fCO2;
    G4Material *fCH4;
    G4Material *fEarlyAtmo;

    G4FieldManager *fFieldMgr;
    G4UniformMagField *fMagField;
    G4bool fEnableMagField;
    G4double fMagFieldStrength;
};

#endif
