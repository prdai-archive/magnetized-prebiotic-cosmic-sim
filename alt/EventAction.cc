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
    // Initialize any per-event data structures
    G4int eventID = event->GetEventID();

    // For large runs, print status messages occasionally
    if (eventID % 100 == 0)
    {
        G4cout << "Starting event: " << eventID << G4endl;
    }
}

void EventAction::EndOfEventAction(const G4Event *event)
{
    // Get analysis manager
    auto analysisManager = G4AnalysisManager::Instance();

    // Print progress for large runs
    G4int eventID = event->GetEventID();
    if (eventID % 100 == 0)
    {
        G4cout << "End of event: " << eventID << G4endl;

        // Ensure data is written to the ROOT file periodically
        // This helps prevent data loss if the simulation crashes
        if (eventID > 0 && eventID % 1000 == 0)
        {
            analysisManager->Write();
            G4cout << "Intermediate data write completed at event " << eventID << G4endl;
        }
    }

    // Force an immediate write to disk every N events to ensure data is saved
    // This helps prevent empty ROOT files by flushing data to disk periodically
    if (eventID > 0 && eventID % 1000 == 0)
    {
        analysisManager->Write();
    }
}
