# Alignment with Project 1 and the full-mark Project 2 submission

## Current authoritative baseline (October 21, 2026)

The user supplied their full-mark Project 2 submission: all four unmodified originals are in reference/project2_submission/. The PDF was visually reviewed and all ten CREATE TABLE definitions were compared against schema.sql. They match exactly after adding AUTO_INCREMENT to ticket_id. The application therefore now has a concrete submitted Part 2 baseline, rather than relying only on a derived conversion. This is the user's full-mark work; it is not presented as professor-authored Part 2 SQL.

The original insert script is supported by seed-project2 on an initialized empty target. It preserves SHA-256 hashes, original status strings, ticket IDs, foreign keys, permission rows and all timestamps. No records are merged into the existing rolling demo: its agent@example.com account already exists with a different password. The two independent databases prevent identity and ticket-ID collisions.

SHA-256 and original completed/in-progress/upcoming/delayed statuses are supported without rewriting the supplied rows. New registrations and the older demo retain the prior Part 3 MD5 convention. Completed is treated as Arrived in journey reports and chip styling. Staff can still choose the existing five UI status labels when intentionally changing a flight status.

The only missing information in the source data is historical purchase dates. The date-only extension permits NULL for imported tickets, rendered Unknown. Date-based reports exclude them; all six still count toward flight capacity and appear in ticket lists/manifests. New purchases record the real UTC date. Original flight timestamps are historical as of this revision, so future search is intentionally empty in the original dataset. See README for accounts, date filters and setup.

Regression checks reproduce all four supplied query results, validate all three role logins, staff permission denial, completed history, unknown-date handling, future purchases using original lowercase status, safe refusal on nonempty import, atomic rollback, and exact core DDL matching. Existing authorization and last-seat tests continue to pass.

The remaining sections record the earlier Project 1 alignment and legacy migration for reference.

## Earlier Project 1 alignment

## Sources checked

- `reference/Project_1.pdf`: original written assignment. It explicitly requires unique email for agents, email/password/agent-ID sign-in, 10% commission, airline-limited agents, composite owned-airplane/flight identity, arbitrary unique staff usernames, independent Admin/Operator permissions, capacity enforcement and staff status counts.
- `reference/Professor_Part1_v1.pdf`: professor's actual ER solution supplied by the user. Visually inspected again for this revision. Agent **email** is underlined; ticket purchases points to customer, optional assist_by points to agent, and for points to flight. Airline/airport use name, airplane uses airline ownership plus local ID, and staff permission is multivalued.
- `reference/part2_v1_derived.sql`: earlier final relational conversion from the user's prior chat. It is a derived artifact, not a professor-authored Part 2 SQL file. The ten core CREATE TABLE definitions are preserved, with ticket AUTO_INCREMENT added only for safe allocation.

No claim is made that a separate professor Part 2 SQL solution was retrieved. The latest instruction to follow the professor's Project 1 supersedes the incompatible schema in the earlier pasted Waypoint prompt.

## What changed

| Area | Previous pasted-schema build | Professor-v1-aligned build |
|---|---|---|
| Airline / airport | airline_name / airport_name / airport_city | name / name / city, with presentation aliases where useful |
| Airplane identity | airplane_id | (airline_name, id); flight retains its airplane_id reference |
| Agent key | email plus globally UNIQUE numeric ID | email primary key; ID not given an unsupported UNIQUE constraint |
| Agent login | Email and password only | Email, password and agent ID |
| Agent-airline assignment | booking_agent_work_for(email, airline_name) | agent_works_for(booking_agent_email, airline_name) |
| Ticket ownership | Separate purchases table | customer_email and nullable booking_agent_email in ticket, mapping the v1 relationships |
| Purchase date | Alongside identity/agent in purchases | Separate date-only ticket_purchase extension for Part 3 reports |
| Staff identity | Email-only registration/login | Unique username, with or without email formatting |
| Staff permissions | permission / permission_type | staff_permission / permission; Admin and Operator remain independent |
| Public status | Date required | Airline + flight number accepted; optional day-based lookup retained |
| Staff status totals | Not implemented | Own-airline flight counts grouped by status and selected departure dates |

The written assignment describes a ticket's assisting booking_agent_ID. In the professor ER, the assisting entity is identified by email. The relational implementation therefore stores that email FK and obtains its ID through a join. Direct tickets join to no agent and show NULL agent ID. Numeric IDs are still required at agent login. This avoids introducing a foreign key to an attribute the ER does not identify as unique.

## Small Part 3 additions

The v1 ER has no purchase date. Spending, monthly sales and 30-day commissions cannot be computed honestly from flight departure dates. `ticket_purchase(ticket_id, purchase_date)` therefore records only the real purchase date; ticket owns all original relationships. The Part 3 assignment permits small additions for supporting features. AUTO_INCREMENT is an operational detail on the original unique integer ticket key. Neither addition is presented as a professor-drawn attribute or relationship.

The existing Waypoint front-end design, static parameterized SQL, CSRF, sessions, role checks, same-airline authorization, fixed prices and transactional last-seat protection remain functional.

## Data-preserving migration

The live old database was backed up and retained. Its data was copied into a new independent professor-v1 database using `migrate_legacy.py`. All ten corresponding row sets were compared after mapping: 2 airlines, 5 airports, 6 airplanes, 6 customers, 3 agents, 6 staff, 6 permission rows, 2 agent assignments, 24 flights and all 60 tickets/dates matched exactly.

The migration preserves ticket IDs, customer and agent linkage, original purchase dates, fare/status/timestamps and all account credentials. No source rows are deleted or updated. If a ticket lacks a valid owner/date/agent, or a staff username would be truncated, the entire destination transaction is rolled back. Re-running against a nonempty target is refused.

To migrate a previous pasted-schema deployment:

1. Back up the source and create a new database, e.g. waypoint_v1.
2. Configure credentials with read access to source and create/write access to destination on the same MySQL server.
3. Initialize only the empty destination with the new schema.sql (`DB_NAME=waypoint_v1 flask --app app init-db`). Do not seed it.
4. Run `python migrate_legacy.py --source-db YOUR_OLD_DATABASE --target-db waypoint_v1`.
5. Set DB_NAME to waypoint_v1 and run `flask --app app check-db`; verify data before switching the web server.
6. Use a fresh session secret or instance directory for the switchover so existing agents must sign in with all three credentials.

Keep the source backup/database until the new version has been reviewed. The adapter is for the immediately preceding pasted-schema Waypoint build, not an arbitrary unknown database.

## Final Project 3 default-view correction

The default /staff/flights view is upcoming, not all. Its default interval is [today UTC, today UTC + 30 days), with the existing query also requiring departure_time > current UTC time. Delayed future departures remain upcoming in the temporal sense. Other views and custom route/date filters remain available. The create-flight GET and validation-error render both execute staff_flights with the same default upcoming window and authenticated airline. The new partial is presentation-only, with no embedded write forms or client-side access controls. New regression tests exercise past/current/foreign/over-30-day exclusions and successful new-row visibility. See PROJECT3_CHECKLIST.md.
