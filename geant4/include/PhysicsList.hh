#ifndef PhysicsList_h
#define PhysicsList_h 1

#include "G4VModularPhysicsList.hh"
#include "globals.hh"

class PhysicsList : public G4VModularPhysicsList
{
public:
    PhysicsList();
    virtual ~PhysicsList();
    
    // Set production cuts - overriding parent method
    virtual void SetCuts();

private:
    G4int verboseLevel;
};

#endif
