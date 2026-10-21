# Schema, authorization and report conventions

## Professor Project 1 v1 baseline

The current authoritative relational baseline is the user-supplied full-mark Project 2 submission in reference/project2_submission; its ten core CREATE TABLE statements match schema.sql except AUTO_INCREMENT. Supporting references are the professor's written Project_1.pdf and actual part 1_solution_v1 ER diagram, both in reference/. The earlier final Part 2 conversion is retained as a derived reference, not a claimed professor-authored Part 2 SQL solution. The latest instruction to follow Project 1 supersedes the incompatible pasted schema from the preceding build. See TEACHER_ALIGNMENT.md for the exact comparison and migration.

The ten core tables are airline, airport, customer, booking_agent, airplane, airline_staff, staff_permission, agent_works_for, flight and ticket. Their CREATE TABLE definitions match reference/part2_v1_derived.sql except the documented ticket_id AUTO_INCREMENT allocator. Original primary keys and all 12 core foreign keys remain intact. Agent email is the key; the descriptive booking_agent_ID is not made globally unique. Plane and flight keys include airline_name. The owned-airplane composite foreign key prevents using another airline's aircraft.

Ticket contains its customer email and nullable assisting agent email, representing v1's purchases and assist_by relationships. A direct ticket has no agent. Booking agent ID is obtained through an email join, never treated as an ambiguous identity or FK. Staff's single airline is in airline_staff, its multivalued permissions in staff_permission, and the many-to-many agent assignments in agent_works_for. Airports remain global entities with no invented airline association.

The only reporting extension is ticket_purchase(ticket_id, purchase_date), one-to-one with ticket. A real purchase date is necessary for Part 3 monthly/30-day reports and is absent from the ER. It is explicitly documented as a small Part 3 addition, not a professor-drawn field. The core ticket PK's AUTO_INCREMENT is an allocation mechanism, not a change in key semantics. Original SHA-256 credentials and MD5 credentials remain supported per the course login requirement; core password columns retain the original conversion's VARCHAR(255) domain.

## Booking transaction and concurrency

1. Authenticate the current database user and CSRF token.
2. Begin a MySQL transaction. Its first read locks the selected flight and owned airplane with SELECT FOR UPDATE.
3. Check future departure and a sellable status, customer existence, agent email assignment when applicable and sold tickets below airplane capacity.
4. INSERT ticket with authenticated customer or validated agent customer and authenticated assisting agent email or NULL. Obtain cursor.lastrowid.
5. INSERT the date-only ticket_purchase record using the same ticket and actual UTC date.
6. Commit both writes. Any validation or write error rolls back both; AUTO_INCREMENT gaps are normal.

All reservation paths follow this order. Concurrent buyers of the last seat cannot both succeed. Operators update the same flight row and coordinate with held booking locks. Customer, agent, fare and staff airline cannot be forged through hidden fields. Raw SQL outside the application can bypass application constraints; check-db detects missing extension rows and overbooked flights after controlled imports.

## Authentication and authorization

Customers log in using email/password. Agents must supply email/password/booking_agent_ID, as required in the written Project 1. Because the email identifies the entity, two accounts with the same descriptive ID remain isolated in sales, assignments and commission. Staff log in/register with a unique username (up to the selected conversion's 50 characters), which need not be email-shaped.

Flask's signed session stores identity/username/email and role; staff airline is refreshed from its database row on every request. Each protected endpoint checks role. Every staff request reads staff_permission, and every Admin/Operator action rechecks the permission table in its decorator. New staff have no permissions; new agents have no airline assignments. Admin does not imply Operator. Granting permissions to an existing session takes effect at the next request.

Sessions use a persistent random signing secret, HttpOnly, SameSite=Lax and a 12-hour lifetime. POST logout with CSRF clears the session and shows goodbye. A fresh secret/instance directory is used at migration so prior agents must supply all three credentials. The exact core model has no server-side session-revocation registry. For HTTPS hosting, configure SECRET_KEY and COOKIE_SECURE=1. MD5 follows the classroom contract rather than being offered as a production password-hashing recommendation.

All request-provided values are bound through cursor.execute(sql, params). SQL text is static. No identifiers are constructed from request strings. Jinja autoescaping remains on, all mutations are POST, and forms display validation inline. Friendly 403 pages enforce role/permission boundaries even when clients forge a request.

## Dates, reports and prices

- All flight timestamps and purchase dates are UTC; all displayed prices are USD.
- Flight price is fixed in the application, as Project 1 requests. Commission is 10% rounded per assisted ticket; direct tickets have zero commission. There is no edit-price endpoint or invented historical price snapshot.
- Custom date ranges include the whole end day using a half-open bound. A month selector covers a calendar month when explicit date bounds are blank.
- Agent commission defaults to today plus the preceding 29 UTC dates. Rolling month/year reports include the current UTC day. Fixed rankings retain their own labeled periods.
- Customer default total covers the past year; its chart covers the current plus previous five calendar months. Custom windows update both total and chart and fill missing months with zero.
- Sales, spending, commission and gross direct/agent revenue use ticket_purchase.purchase_date. Commission averages are zero when there are no tickets. Decimal is used for monetary aggregation; charts receive numeric presentation copies only.
- Frequent customers and destinations count Arrived passenger bookings by arrival date, scoped to staff airline. Customer history contains only arrived journeys on that airline. Cities combine airports; first-place traveler ties are retained and other ranking ties use deterministic email/city order.
- Upcoming customer/agent lists mean a future departure; Past means already departed. Staff also has a current/in-the-air filter. Ticket holders retain visibility of changed/cancelled statuses.
- Public status accepts airline + flight number with no date (Project 1) or flight number plus an arrival/departure day (Part 3). Source/destination city and airport filters are exact, case-insensitive matches.
- Staff Sales reports additionally groups own-airline flights by status, using selected departure-date bounds, to answer Project 1's delayed/on-time/etc counts. These are flight counts, separately labeled from purchase-date ticket sales.

## Scope and migration

All prior Part 3 use cases remain, plus Project 1's agent-login, arbitrary-staff-username, public airline/flight status and status-count behavior. No real payment, refunds, seat maps, aircraft scheduling conflict checks, external identity service or airline inventory connection is included.

migrate_legacy.py copies the immediately preceding pasted-schema build into an initialized empty v1 target, using separate database-selected connections and parameterized INSERTs. The source is read-only; account data, flight data, ticket IDs, ownership/agent links and actual dates are preserved. Invalid or truncating source records abort the complete target transaction. It refuses a nonempty target and never creates/drops the source database. See TEACHER_ALIGNMENT.md for steps.

Chart.js and fonts use the requested CDNs; tables remain usable offline. This is a local application against real MySQL, not a claim of a public production deployment. The supplied full-mark student Part 2 schema, seed and query results are now verified; they are not represented as a professor-authored Part 2 solution.

Imported Part 2 purchase dates remain NULL. Date-based reports exclude unknown dates; capacity, ticket lists and completed-journey reports include those tickets. Original status and historical flight timestamps remain unchanged. See README and TEACHER_ALIGNMENT.md for the independent dataset workflow.

Staff default schedule and create-flight preview use upcoming departures in [today UTC, today UTC + 30 days), also requiring departure_time > now. The create preview ignores user-supplied airline/route/date query parameters; the airline is always the authenticated staff record. Schedule/current/past filters on the separate operations page remain explicit alternatives. See PROJECT3_CHECKLIST.md for requirement mapping and the unchanged statistics interpretations.
