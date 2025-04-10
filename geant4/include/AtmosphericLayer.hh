#ifndef AtmosphericLayer_hh
#define AtmosphericLayer_hh

#include "G4Types.hh"
#include "G4Material.hh"

struct AtmosphericLayer {
    G4double density;
    G4double temperature;
    G4double pressure;
    G4double thickness;
    G4double zCenter;
    G4double minAltitude;
    G4double maxAltitude;
    G4Material* material;
};

#endif
