# Waypoint — Team Contributions

## Overall contributions

Our estimated split for the project as a whole is **Mandy 60% and Terry 40%**. We shared responsibility for the bonus features equally.

**Mandy — architecture and core implementation.** Mandy established the Flask application structure for customers, booking agents and airline staff. She integrated the application with the instructor’s Part 2 schema, including the eleven core tables, integer flight numbers and separate ticket and purchase records. This gave the three roles a common booking workflow and allowed both direct and agent-assisted sales to feed the airline reports. 

**Terry — code review, bug fixing and acceptance testing.** Terry’s primary responsibilities were reviewing code, fixing bugs and checking behavior across roles. His acceptance work followed one two-seat flight from checkout to the staff reports. He checked that Alice’s direct booking and Bob’s agent-assisted booking produced two passengers, that Clara’s waitlist entry added no sale, and that the two $600 fares increased direct and agent-assisted revenue by $600 each. The agent’s commission increased by $60. He also checked that ordinary staff were denied access to airport creation while an administrator could complete it.

## Shared bonus work

The bonus inventory contains 22 team features. The table proposes an even allocation for **feature review and demonstration**, with 11 items per person. The individual assignments can be confirmed by both teammates before submission.

| Area | Feature and behavior | Proposed lead |
|---|---|---|
| Interface and visualization | Responsive design — shared controls and layouts across the three roles, including narrow screens. | Mandy |
| Interface and visualization | Flight calendar — select a UTC departure date to see all customer tickets, including agent bookings. | Terry |
| Interface and visualization | Navigation continuity — return from a detail page with filters and scroll position preserved on supported pages. | Mandy |
| Security | CSRF protection — validate a session-bound token when a form is submitted. | Terry |
| Security | Session revocation — invalidate the previous session on the server when a user signs out. | Terry |
| Database trigger | Flight history trigger — record the old status, new status and timestamp when a flight status changes. | Mandy |
| Travel tools | Flight waitlist — join or leave the queue for a sold-out flight and check queue position. | Terry |
| Travel tools | Alternative departures — find available flights on the same route departing within the next 72 hours. | Terry |
| Travel tools | Same-time fare comparison — compare fares and price differences for available flights with the same airports and departure time. | Terry |
| Travel tools | Ticket cancellation — cancel an eligible ticket at least 24 hours before departure and update availability and reports. | Mandy |
| Travel tools | Post-booking choice — after booking a replacement, let the customer keep both tickets or explicitly cancel an eligible original ticket. | Terry |
| Travel tools | Duplicate prevention — block a second booking for the same passenger and flight across direct and agent sales. | Terry |
| Travel tools | Schedule warning — show overlapping passenger itineraries and ask the buyer whether to continue. | Terry |
| Travel tools | Weekend roulette — find a round trip with seats on both legs that fits the traveler’s budget and return deadline. | Terry |
| Airline operations | Connection impact preview — estimate how many passengers would fall below the transfer-time threshold after a hypothetical delay. | Mandy |
| Airline operations | Aircraft capacity preview — check a candidate aircraft’s schedule and capacity to estimate how many waitlisted passengers could fit. | Mandy |
| Airline operations | Aircraft scheduling check — block overlapping flight assignments for the same aircraft. | Mandy |
| Airline operations | Authorized airline list — show agents which airlines have authorized them to sell tickets. | Mandy |
| Accounts and registration | Password recovery — send a single-use reset link to the local demonstration inbox. | Mandy |
| Accounts and registration | Registration checks — validate passwords and confirmation, phone format, passport format and expiry. | Terry |
| Accounts and registration | Location checks — list passport issuing countries and territories and validate residential city–region pairs with GeoNames. | Mandy |
| Accounts and registration | Street lookup — offer an offline sample, an opt-in OpenStreetMap lookup or manual spelling confirmation. | Mandy |

## Tool assistance

We used Codex for implementation support, schema adaptation, data migration, fictional test fixtures, testing, browser verification and documentation.
