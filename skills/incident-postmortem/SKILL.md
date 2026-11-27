# Incident Postmortem

## Goal
Create a useful, blameless record of an incident and the work that will reduce the chance or impact of a recurrence.

## Procedure
1. Gather the service, start and resolution times, raw timeline entries, and impact description.
2. Reconstruct events in time order, keeping stated times and distinguishing confirmed events from uncertain ones.
3. Separate the immediate trigger from the underlying conditions that allowed the incident to affect users.
4. Describe decisions and system behavior without assigning personal blame.
5. Turn lessons into concrete action items; every item must have an owner and a high, medium, or low priority.
6. Include practices that helped detect, contain, or resolve the incident.

## Output
Return exactly the declared object: a concise summary, impact, root cause, ordered timeline, owned and prioritized action items, and what went well.

## Failure behaviour
If required incident details are missing or the timeline cannot be ordered reliably, request clarification. Preserve uncertainty and do not invent times, causes, impact, owners, or completed actions.
