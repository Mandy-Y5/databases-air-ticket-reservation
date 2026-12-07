# Waypoint - Databases CSCI-SHU 213 Project 3

A runnable Flask/MySQL Air Ticket Reservation System with Customer, Booking Agent and Airline Staff roles. The frontend is responsive Jinja/CSS/Chart.js; all writes, roles and airline scope are validated by the backend.

## December live review

[中英文功能清单与七项新增功能演示 / Bilingual feature inventory and seven live demos](docs/FEATURE_GUIDE_ZH_EN.md)

Use the [12-minute demo card](docs/DECEMBER_DEMO_ZH.md) for the five required accounts, live actions, bonus discussion and Brightspace deadline.

## Current schema baseline

The user-supplied **professor official Part 2 answer** is retained in reference/Professor_Part2_Official.sql. The application uses its eleven core table names, column lists, primary keys and foreign keys, including INT flight numbers and the separate ticket / purchases model. Small compatibility differences and two mapping tables are explicitly documented in docs/OFFICIAL_SCHEMA_ALIGNMENT.md. The earlier student Project 2 files and professor Project 1 PDFs are supporting/historical references.

No old deployment is modified in place. Migrate into a new database; do not run the new schema on an existing v1 database. SHA-256 credentials, international phone values, decimal fares and unknown historical purchase dates are preserved rather than truncated or invented.

## Local setup (MySQL 8 or compatible MariaDB)

Create a NEW empty database and an account with access to it. Example database SQL:

```sql
CREATE DATABASE waypoint_official CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

From the project folder on macOS/Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_NAME=waypoint_official
export DB_USER=YOUR_LOCAL_DB_USER
export DB_PASSWORD='YOUR_LOCAL_DB_PASSWORD'
python -m flask --app app init-db
python -m flask --app app seed-demo
python -m flask --app app check-db
python app.py
```

On Windows use py -3 -m venv .venv, activate .venv\Scripts\activate, and set DB_HOST/DB_NAME/DB_USER/DB_PASSWORD in your terminal before the same Python commands. start.bat can launch after setup. On macOS/Linux start.sh similarly checks the configured schema before starting. DB_SOCKET may be set for a local Unix socket. PORT defaults to 5001; open http://127.0.0.1:5001/. Environment values in .env.example are examples, not automatically loaded. A random session signing secret is persisted in instance/ if SECRET_KEY is not set. Never commit runtime secrets or local databases.

Initialize and seed only once into an empty database. Later launches only need the environment settings and python app.py. For HTTPS hosting set COOKIE_SECURE=1 and a stable SECRET_KEY, and use a WSGI server. The course allows a local demo; GitHub does not itself host Flask or MySQL.

## Flight tools for the live demo

Sold-out search results link to customer waitlists and a 72-hour alternative-flight comparison. Staff manifests show demand and timestamped status changes. Aircraft scheduling checks overlapping assignments inside a transaction. See the December demo card for a linked walkthrough.

For an existing official-schema installation, point the environment at that database and run `python -m flask --app app upgrade-flight-tools` followed by `python -m flask --app app check-db` before restarting the site. Fresh installations receive the additions through init-db. Use MySQL 8.0.29+ or the tested MariaDB 10.4.28 and an installer account with table creation and TRIGGER privileges. Status history starts at installation.

## Trip and operations planners

Weekend roulette finds live round trips departing Friday or later and returning by the selected Sunday cutoff in UTC. Both flights must have seats and fit the combined budget. The page shuffles up to twelve qualifying low-fare pairs and reveals flight details on demand. Each leg has its own booking confirmation.

Open a staff passenger manifest to access Connection impact. It uses aggregate counts for the next booked flight within 24 hours, at the same arrival airport, and a 60-minute classroom transfer threshold. Admins can use Compare aircraft capacity to model waitlist demand against available aircraft. Both previews are read-only.

After seed-demo, optionally run `python -m flask --app app seed-planner-demo` once in your rehearsal database. This adds two planes, four future flights, two tickets and one waitlist entry in one transaction. It prints the Friday to select for the weekend example. See the [classroom demo card](docs/DECEMBER_DEMO_ZH.md).

The classic illustrated layout uses frosted buttons, DM Sans and Bricolage Grotesque. Both fonts ship locally with their licenses.



## Demo logins

All rolling-demo passwords: **password123**.

| Role | Email / username | Agent ID |
|---|---|---|
| Customer | alice@example.com | - |
| Customer | bob@example.com | - |
| Assigned agent, China Eastern | agent@example.com | 1001 |
| Assigned agent, Waypoint Air | global@example.com | 1002 |
| Unassigned agent | newagent@example.com | 1003 |
| Staff Admin + Operator, China Eastern | admin@ce.example | - |
| Staff Operator only | operator@ce.example | - |
| Staff no management permissions | staff@ce.example | - |
| Staff Admin + Operator, Waypoint Air | admin@wa.example | - |

Choose the account type first. Staff use usernames; agents require email, password and numeric ID. Admin and Operator are independent grants. New agents start unassigned; new staff start without permissions.

Fresh seed-demo creates 2 airlines, 5 airports, 6 airplanes, 24 flights and 60 purchases with dates relative to the day it runs. Numeric demo flights 101/102/103 belong to China Eastern; 201/202/203 to Waypoint Air. Flights 103/203 have only one spare seat initially. Preserved old databases may have no future departures: create a future flight as staff instead of deleting old data.

## Original student dataset or previous deployment

Choose **one** workflow on each empty target:

- seed-demo: rolling fictional data for future buying and monthly reports.
- seed-project2: translate the preserved student Part 2 seed. It imports 5 historical flights and 6 purchases, preserving SHA-256 passwords and unknown purchase dates. Original files are unchanged. Numeric flight numbers become 587...591; legacy MU587... links are mapped.
- migrate_legacy.py: copy the previous v1/pasted-schema database while retaining all rows and credentials. See docs/OFFICIAL_SCHEMA_ALIGNMENT.md for the read-only source and atomic destination workflow.

Original student passwords: alice.chen@example.com / AliceDemo123!; brian.wang@example.com / BrianDemo123!; agent@example.com / AgentDemo123! with ID 1001; staff01 / StaffDemo123! (Admin + Operator); staff02 / StaffDemo456! (no elevated grants). These accounts belong in a separate database from the rolling demo, because the same agent email has different seed credentials.

Teacher-format INSERTs for the eleven core tables can run against an initialized application schema. Official purchases with unique numeric agent IDs resolve without extra mapping rows. check-db reports ambiguous numeric IDs rather than exposing another agent's orders; link-purchase-agent permits explicit verified resolution. Unsold tickets are valid and are reused by the purchase transaction.

## Features and implementation

Browse all upcoming departures at /. Filter by origin, destination and UTC departure date together. Status requires a flight number and UTC departure or arrival date. Airline is optional. Personal itinerary and staff schedule filters remain independent.

Logout clears the signed session and stores a revocation digest under the private Flask instance directory until the cookie can no longer be valid. Use one persistent instance directory per deployment, shared across its workers. Never distribute runtime instance files.

Public city/airport/day search and status; three registration/login/logout flows; customer ticket purchase/history/spending; agent authorized customer booking, commission and rankings; staff own-airline schedules/manifests, Admin flight/fleet/airport creation, Operator status updates, top agents/customers/destinations, sales/revenue charts, permission grants and agent assignment. Default staff schedule and the create form show upcoming departures for the next 30 days.

Parameterized requests use server-side SQL PREPARE / EXECUTE USING with bound values. Shared transactions serialize the last seat; ticket, purchase and exact assisting-agent annotation commit or roll back together. Values such as customer identity, assisting agent, fare and staff airline come from the server. Session cookies are signed, not encrypted; permissions are re-read from the database. MD5 follows the course registration convention; original SHA-256 imports remain compatible, neither is presented as a modern production password scheme.

## Tests

Create a dedicated waypoint_test-prefixed database, give your test account access, then run:

```sh
export TEST_DB_NAME=waypoint_test_official
python -m pytest tests -q -p no:cacheprovider
```

Tests DROP/recreate only the deliberately guarded test database. Do not use a database containing wanted data. Latest results: **62 passed on MySQL 8.0.46; 62 passed on MariaDB 10.4.28**. Cases cover all role pages, negative authorization, date boundaries, original dataset, exact report totals, real server PREPARE, official unsold inventory, duplicate numeric agent IDs, migration collision/truncation and both last-seat paths.

## Submission and collaboration documents

- FILES.md: every delivered file and responsibility.
- USE_CASES.md: required use cases, guards, exact query catalog and view/parameter explanations.
- docs/PROJECT3_CHECKLIST.md: requirement review and remaining instructor-defined interpretation boundaries.
- docs/OFFICIAL_SCHEMA_ALIGNMENT.md: exact teacher reference, compatibility changes and migration.
- docs/CONTRIBUTIONS.md and docs/COLLABORATION_ZH.md: truthful history, proposed two-person workflow and fields to complete with actual contributions.
- docs/ACCEPTANCE_STUDY_GUIDE_ZH.pdf, CODE_QA_ZH.md, DEMO_GUIDE_ZH.md: updated Chinese rehearsal and source-based code explanations.
- docs/TEST_RESULTS.txt: executed verification evidence.

GitHub repository: https://github.com/Mandy-Y5/databases-air-ticket-reservation . It stays private; classmates need collaborator access and their own local database. Current team participation/invitation state is on GitHub. Update the actual two-person plan and evaluation before submission; do not invent teammate or AI-free authorship claims.

### Registration checks (December 6)

Install the updated requirements, including phonenumberslite. Existing accounts can still sign in. New passwords need 8–16 characters with an ASCII letter and digit. The classroom passport format allows 5–15 ASCII letters/digits and expiry strictly after today in UTC. Neither rule authenticates a document. Phone numbering plans default to mainland China. Use +country code elsewhere. No SMS is sent.

The offline country/territory selector and city–region pairs use [GeoNames](https://download.geonames.org/export/dump/) countryInfo, cities500 and admin1CodesASCII (December 2026 download), adapted with selected aliases, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Coverage and spellings are incomplete. Passport country is independent of residence.

The default street check uses a small teaching list. Manual confirmation accepts a self-reported address. Explicit online selection sends only public street, locality and region information to [OpenStreetMap Nominatim](https://operations.osmfoundation.org/policies/nominatim/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. A miss or outage produces an error. No building number, account or passport fields are sent. Keep personal information out of map fields. This is a registration check, not a persistent verified-address flag. For classroom use run a single process to share the rate limiter and cache. Set WAYPOINT_GEOCODER to a compatible private search endpoint for larger deployments, or an empty string to disable online checks.

### Local account recovery demo

For an existing official installation run `python -m flask --app app upgrade-accounts` with the same database settings as the website. This adds a unique customer index on (passport_country, passport_number). It stops on existing duplicates without deleting data. Fresh init-db already includes it. Different issuing countries may reuse the same number.

Run `python -m flask --app app enable-demo-inbox` in the same environment as the server. It creates or displays the private presenter key. The inbox is disabled by default. Keep the key off screen and out of Git. The key grants access to **all** active demo recovery messages. Use only fictitious accounts on localhost. No email leaves this computer. Staff messages are addressed to usernames. Do not expose this classroom mailbox through a proxy or use it for real accounts.

Select the role on Sign in, choose Forgot password, submit the identifier, open the local inbox, unlock it, and select Reset password. JavaScript transfers the token from the link fragment into the form. Only the latest link works, once, within 15 minutes. Choose a different 8–16 character password with letters and digits and confirm it. A reset ends existing sessions for that account. Five consecutive failed credential checks block that role/account for five minutes. Successful login or reset clears failures. Password visibility buttons also work at registration and login.

The application still uses MySQL for reservation and account data. A private per-database SQLite file under instance/security stores temporary simulated messages (including usable tokens), cooldowns and session generations. Keep this directory private and persistent. Expired messages are removed on subsequent security access. Delete demo-inbox.key to disable local recovery unless WAYPOINT_MAILBOX_PIN is set. Never distribute the instance directory. Reset mail and MySQL updates are local classroom operations, without distributed crash recovery.

## Passenger booking checks

We block duplicate tickets for the same passenger across both booking channels. A different flight with overlapping times triggers a warning. We check availability again before issuing the ticket. The application locks the flight and customer before checking existing purchases. Imported or earlier orders remain unchanged. Cancelled flights and touching intervals do not trigger warnings. No transfer buffer is assumed. Agents see details only for assigned airlines. Confirmation expires after ten minutes or a changed conflict list.

On a new two-seat flight, book for Alice, retry directly and via agent (both rejected). Open checkout as Clara before an agent buys the last seat for Bob. Submit as Clara and verify sold out and exactly two passengers. On a separate overlapping flight verify Go back leaves inventory unchanged and Book anyway issues one ticket.

## Agent Overview

The dashboard lists the airlines that have authorized this agent. We load the list from booking_agent_work_for and check authorization again at checkout. Refresh Overview after an administrator grants access. See the [December rehearsal card](docs/DEMO_QUICK_REFERENCE.html) for the demo sequence.

## Flight categories and the demo clock

All three roles use the same flight categories. On refresh, the demo advances flights using scheduled UTC times. Cancelled flights stay cancelled. The history distinguishes automatic changes from operator updates.

Upcoming includes Delayed until scheduled departure. In progress ends at scheduled arrival. Past flights includes Arrived and legacy Completed. Cancelled is separate. All respects the same ownership and airline limits. Staff Upcoming defaults to the next 30 UTC calendar days.

This is a timetable simulation. Delayed does not change timestamps. There is no live feed or background timer. Public and role pages catch up overdue records on request, including imported schedules. Refresh an idle page to see changes. A missed interval goes directly to the due state. The history trigger records the write time and Automatic (UTC). Operators can still cancel or report an early transition. Expired states are rejected. To inspect original imported statuses, run the original queries before opening the site.

### Customer trip tools

My flights → Flight calendar groups all owned reservations by UTC departure day, including agent bookings. Select a day for details. Compare prices on a flight or upcoming ticket lists other bookable departures with identical airports and departure timestamp, cheapest first. The separate alternatives search covers the next 72 hours.

Cancel ticket requires confirmation and at least 24 hours before scheduled departure (inclusive, UTC, Upcoming or Delayed). The transaction removes the owned purchase and agent attribution. A shared imported ticket stays occupied until its last owner cancels. Reports reflect remaining sales. No cancellation history, real refund or automatic waitlist promotion is provided. Airline cancellations remain separate.

[Three customer demos with step-by-step Chinese instructions and English speaking notes](docs/CUSTOMER_DEMO_ZH_EN.pdf)
