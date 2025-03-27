#include "EventAction.hh"
#include "RunAction.hh"

#include "G4Event.hh"
#include "G4RunManager.hh"
#include "G4AnalysisManager.hh"

EventAction::EventAction(RunAction *runAction)
    : G4UserEventAction(),
      fRunAction(runAction)
{
}

EventAction::~EventAction()
{
}

void EventAction::BeginOfEventAction(const G4Event *event)
{
    // Nothing special needed at the beginning of each event
}

void EventAction::EndOfEventAction(const G4Event *event)
{
    // Print progress for large runs
    G4int eventID = event->GetEventID();
    if (eventID % 100 == 0)
    {
        G4cout << "End of event: " << eventID << G4endl;
    }
}
