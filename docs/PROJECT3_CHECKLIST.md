# Project 3 final requirements review

Updated 2026-12-06 against the supplied original reference/Project_3.pdf, current code and regression evidence. This is an implementation review, not a promise of a course grade or verification of undisclosed instructor tests.

## December 6 verification

The following checks use the supplied Part 3 specification and the final-class demo announcement. The required search fields are a product choice. The PDF specifies supported criteria without prescribing mandatory fields.

| Area | Verification and expected outcome |
|---|---|
| Public (p. 2) | Bare home lists future Upcoming and Delayed departures. Every incomplete filter combination is rejected. Full city/airport/day search narrows results. Status matches either UTC day, including overnight arrivals and historical flights. Airline is optional. |
| Session (pp. 2–3, 7) | Wrong credentials fail. Logout invalidates a copied cookie while another independent login remains valid. Invalid CSRF requests fail. Authenticated responses use no-store. |
| Customer (p. 3) | Own itinerary and spending, failed purchase rollback, preissued ticket reuse, last-seat concurrency and historical filters are covered by tests/test_waypoint.py. |
| Agent (p. 4) | Assignment and existing customer required. Seed aggregate regression checks 19 sales and USD 1,242 commission over the full fixture period. Duplicate numeric IDs remain isolated by email. |
| Staff (pp. 4–6) | Cross-airline requests and unauthorized Admin/Operator actions fail. The 30-day list excludes cancellations. Cancelled and All retain them. Seed revenue checks USD 7,565 direct and USD 12,420 assisted over the full fixture period. |
| Live demo | test_final_demo_two_seats_shared_by_customer_and_agent exercises the staff denial, admin setup, both buyer roles and a rejected third purchase. See DECEMBER_DEMO_ZH.md for rehearsal. |
| Submission (pp. 8–9) | All 62 registered query templates appear in USE_CASES.md. The team statement is in [CONTRIBUTIONS_1207.md](CONTRIBUTIONS_1207.md). |

121 tests passed independently on MySQL and MariaDB. Desktop and mobile browser checks covered required fields, reset, historical status and three role workspaces. Older counts and screenshots below describe earlier revisions. These checks cannot predict hidden grading cases.

## Required features

| PDF pages | Requirement | Implementation / evidence |
|---|---|---|
| 2 | Public upcoming search by origin/destination city or airport and date | public.home / search query; shared with customer and agent search |
| 2 | Public status by flight number and arrival/departure date | public.status / status query; number and day required, airline optional |
| 2 | Three role registration forms | auth_routes.register; fresh staff have no permissions and agents no airline assignments |
| 2-3 | POST login, hashed password, identity session, failure message and home navigation | auth_routes.login / auth.py; MD5 for new Part 3 accounts, SHA-256 compatibility for supplied Part 2 accounts; signed session and role home |
| 3 | Customer upcoming tickets by default, purchase and search | customer.flights/purchase and shared public.home; ownership enforced by server |
| 3 | Customer past-year spending and six-month breakdown, custom dates | customer.spending / sales; date-based reports and zero-filled month buckets |
| 3 | Customer logout | CSRF-protected POST clears session; goodbye page |
| 4 | Agent own assisted tickets by default, purchase for customers, airline restriction and search | agent.flights/purchase; authenticated email FK; agent_assignment checked server-side |
| 4 | Agent 30-day total/average commission and count, custom dates | agent.commission / sales; 10% commission |
| 4 | Agent top five by six-month tickets and yearly commission | agent.customers; two rankings with chart/table output |
| 4 | Agent logout | Shared session-clear flow |
| 4 | Staff default own-airline upcoming flights for next 30 days; date/route/current/past views; passengers | staff.flights now defaults to upcoming; staff.passengers scopes composite flight key to own airline; regression verifies exclusions and optional views |
| 5 | Admin flight creation with next-30-day upcoming list | staff.create_flight; partials/upcoming_schedule.html below the form on GET and validation errors; successful POST redirects to default upcoming list |
| 5 | Operator-only status updates | staff.status; fresh DB permission and own-airline checks |
| 5 | Admin adds airplane; confirmation lists all owned airplanes | staff.airplanes / planes; airline forced by authentication |
| 5 | Admin adds airports | staff.airports; Admin gate and global airport entity from authoritative schema |
| 5 | Top five agents by monthly/yearly sales and yearly commission | staff.agents; three rankings, own-airline scope |
| 5 | Most frequent yearly customer and own-airline flown history | staff.customers; arrived/completed journeys, retains first-place ties |
| 5 | Date/month/year sales counts and monthly breakdown | staff.reports; table/chart and custom range |
| 5 | Monthly/yearly direct versus agent revenue pie chart | staff.revenue; two doughnut charts and tables |
| 5 | Top three destinations over 3/12 months | staff.destinations; completed passenger arrivals grouped by city |
| 5 | Admin grants same-airline permissions; initial Admin; new staff unprivileged | staff.permissions; initial demo/original seed grants; fresh-session permission tests |
| 6 | Admin assigns registered agents to own airline; unassigned agents cannot buy | staff.agent_access; assignment rechecked during transaction |
| 6 | Staff logout | Shared session-clear flow |
| 7 | Server-side role/permission/session checks and SQL injection prevention | decorators and load_identity; static SQL with SQL-level server PREPARE / EXECUTE USING and driver-bound values, no request SQL concatenation; negative tests |
| 7 | Usable web application; local host at demo or remote hosting | Flask/MySQL localhost, responsive UI; local demo route satisfies allowed option |

## Required hand-in materials (pages 8-9)

| Required item | Delivered / remaining human step |
|---|---|
| Source code | All Flask/Python, templates, assets, SQL, setup files and tests in package |
| Application file descriptions | FILES.md |
| Separate use-case/query document with brief explanations | USE_CASES.md; executable SQL catalog matches queries.py |
| Team contributions | See [the team statement](CONTRIBUTIONS_1207.md) for reported work, proposed demo assignments and tool assistance. |
| Team work plan and evaluation if working as two people | Project 3, page 9, specifies a team work plan and an individual end-of-project evaluation. Submit code to Brightspace before your scheduled demo, by Dec 10 at the latest. |
| Sign up and demonstrate/explain code | Student must arrange the instructor's slot and perform the demo; no formal presentation required by PDF |

## Schema and data provenance

The authoritative professor Part 2 answer is now supplied and normalized in reference/Professor_Part2_Official.sql. The current eleven core table names, column lists, PKs and FKs match that answer, including integer flight numbers and separate purchases. Small compatibility differences, identity/legacy mapping tables and migration are fully documented in OFFICIAL_SCHEMA_ALIGNMENT.md. This resolves the prior missing-official-DDL uncertainty, without claiming byte-identical types/encoding.

Original six purchases retain NULL unknown dates and historical flights. Both the old 60-sale demo and 6-sale original data were copied to independent official-schema targets and compared row-for-row after explicit flight-number conversion. Fresh rolling seed data supports current future-flight demonstrations. No original credentials, monetary cents or historical dates were silently changed.

## Explicit interpretations, not guaranteed instructor test conventions

- Airport remains a shared entity: only an authenticated airline Admin can add one. The Part 2 model has no airline-airport ownership relationship, so no unsupported ownership restriction is invented.
- Upcoming means a future departure, including a delayed flight that has not departed. Default window ends at UTC midnight 30 days after today; current/past are selected explicitly.
- Frequent customers and destinations count completed passenger journeys by arrival date; destinations combine airports in one city. The PDF does not fully define these aggregation choices. These rules are documented for review and may need adjustment if instructor tests prescribe a different interpretation.
- Part 3 accounts use MD5 as the assignment requests. The original supplied SHA-256 hashes also authenticate without altering the source fixture. Staff usernames follow the actual staff key rather than requiring email formatting; agent ID remains an additional Project 1 credential.
- Actions normally redirect to the relevant result page with shared home navigation and messages; login goes to the role home. Errors can remain next to the affected form for correction.

## Earlier verification (November, historical counts)

54 tests passed on MySQL 8.0.46 and 54 on MariaDB 10.4.28. Coverage includes original query results and SHA-256 logins, all role pages, defaults and date windows, own-airline permissions, unassigned agents, forged input, SQL parameter binding, last-seat concurrency and atomic rollback. Actual browser review verified the fixed default and create-flight list. Logs: TEST_RESULTS.txt; current screenshots: images/official-customer.png, official-agent.png and official-staff.png.

The two explicit default-view discrepancies found in the preceding review are resolved. The source-data limitations, documented small compatibility modifications and ambiguous aggregation conventions above remain disclosed; passing tests does not resolve those external uncertainties.

The prepared-statement requirement now uses actual server SQL PREPARE, not merely PyMySQL client interpolation. New tests cover precreated unsold ticket inventory, duplicate numeric agent IDs and explicit disambiguation, unchanged official composite keys, migration collisions/truncation and real preparation counters. No new required role feature was found missing in this review; instructor test definitions, course policy, actual team work records and oral demonstration remain external assessment factors.
