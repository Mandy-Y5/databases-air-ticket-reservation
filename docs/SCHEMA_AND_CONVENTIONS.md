# Schema, authorization and report conventions

## Provenance and exact structure

The latest pasted user request explicitly supplied the relational schema. This revision follows that schema rather than the earlier professor-v1-derived conversion. A separate professor-authored Part 2 SQL file has still not been retrieved or verified, and this revision does not claim otherwise. If another authoritative schema is supplied later, it must be mapped and retested.

There are exactly eleven application tables. Names, columns, composite flight/airplane keys, unique booking_agent_id, permission ENUM and the purchases relationship match the request. ticket_id uses MySQL AUTO_INCREMENT. Base-field NOT NULL, positive capacity, ordered timestamps and allowed status constraints protect valid records. No additional data, session, sales or lock tables are introduced. Airports are global entities in this exact schema; Admin-only creation adds an airport to the shared directory. There is no airline-airport relationship to infer or invent.

The original implementation remains in Git history and in the earlier downloadable AirTicket package. The new schema and rolling seed are meant for a fresh database. No in-place destructive migration is performed on the earlier demo database. The original schema/seed files contain no DROP commands; only the explicitly isolated test schema reset drops test tables.

## Booking transaction and concurrency

1. Authenticate the role using a current database user record; validate CSRF.
2. Begin a MySQL transaction.
3. As the first transactional query, SELECT the flight and its owned airplane FOR UPDATE. The composite key prevents aircraft from another airline.
4. Check departure is still in the future and status is Upcoming or Delayed. Validate the customer exists. For agents, verify booking_agent_work_for using the authenticated email and requested airline.
5. Count sold ticket rows under the held lock and reject if count >= airplane.seats.
6. INSERT ticket; obtain cursor.lastrowid. INSERT purchases with that ticket, registered customer, authenticated agent ID or NULL, and UTC purchase date.
7. Commit both writes. Any error rolls back both. AUTO_INCREMENT gaps after rollback are normal and do not imply a missing reservation.

All application purchase paths use this order. Two simultaneous buyers for one remaining seat result in one success and one sold-out response; both real engines are tested. Operators update the same flight row, so status writes coordinate with booking row locks. Direct SQL writes made outside the application can bypass its capacity rule; use the application for reservations and run check-db after controlled imports.

A customer cannot forge another customer, price or agent identity. A staff member cannot choose the mutation's airline via a hidden field. Agents may search all airlines but can only book assigned ones. New registrations do not create permissions or assignments. Permissions are additive, not implicitly inherited: Admin and Operator are distinct.

## Sessions and access control

Login stores email/username, identity and role in Flask's signed session; staff airline_name is refreshed from the staff table on every request. Each protected route has a role decorator. Every staff request reads the permission table, and each privileged route's permission decorator rechecks that table. Existing sessions immediately pick up database grant changes. Logout is POST with CSRF and clears the session, then shows a goodbye page.

Sessions use a random persistent signing secret, HttpOnly, SameSite=Lax and a 12-hour permanent lifetime. A production HTTPS deployment should set COOKIE_SECURE=1 and a deployment-managed SECRET_KEY. The exact schema has no session revocation registry; these are Flask signed-cookie sessions. Passwords follow the explicitly requested MD5 contract, with constant-time verification of md5(input). MD5 is retained for course compatibility rather than offered as a production password-hashing recommendation.

Every request-provided value is passed in cursor.execute(sql, params). All application SQL text is static in queries.py or fixed maintenance statements. No table/column names are selected from free-form input. Jinja autoescaping remains on; no untrusted HTML is marked safe. All changes are POST and CSRF-validated. Friendly 403 pages explain missing access; registration and management forms retain non-password input and show inline field errors.

## Date windows and monetary rules

- All flight timestamps and purchase dates use UTC; all prices are USD. No currency conversion or airport-local timezone inference is performed.
- Price is the flight.price DECIMAL in the requested schema. Commission is 10%, rounded to two decimals per ticket. Direct sales have zero commission. The application has no edit-price endpoint, so historical fare changes cannot be introduced through the UI.
- The exact requested schema does not store a purchase-price snapshot. External SQL price changes would consequently change reports for that flight. This is a limitation of the specified schema, not concealed by adding columns.
- Custom ranges are inclusive of the end day: start <= DATE/DATETIME < day_after(end). Month selection uses the whole calendar month when explicit start/end dates are both blank.
- A 30-day commission window includes today and the preceding 29 UTC dates. Last month/year uses a rolling calendar-month/year cutoff through the current UTC date. Fixed-period rankings remain labeled and separate from custom report windows.
- Customer default spending total covers the past year. Its default bar chart covers the current calendar month and preceding five calendar months. Custom windows update both total and chart; missing months are zero-filled.
- Commission totals/averages use all tickets the agent sold in the selected purchase-date interval. No-ticket averages are zero. Price math uses Decimal and MySQL DECIMAL; Chart.js receives numeric copies solely for presentation.
- Sales reports and direct/agent revenue use purchase_date. Revenue is gross flight fare, not net of agent commission. Rankings are limited to the authenticated staff airline.
- Frequent travelers and top destinations count arrived passenger bookings by arrival_time in the specified interval. Customer history contains Arrived flights whose arrival time has passed, restricted to the staff airline. Destination cities combine airports in the same city. First-place frequent-traveler ties are retained; other rankings use deterministic email/city tie breakers.
- Upcoming customer/agent lists mean departure still in the future; Past means departure already occurred. Staff has a separate current/in-the-air filter. Changed/cancelled statuses remain visible on owned reservations.
- Source and destination queries accept exact case-insensitive city or airport names, with blank values meaning no filter. Public status lookup accepts either the flight's departure or arrival date; airline can disambiguate repeated numbers.

## Scope boundaries

All 27 requested use cases are implemented. This course system records reservations but has no payment processor, refunds, per-seat assignment, connecting itinerary or identity-verification service. It does not resolve overlapping aircraft schedules. Public customer/staff/agent registration follows the assignment's data fields. Initial airlines and Admins are provisioned via seed/database administration, not a public privilege-escalation form.

Chart.js and Google Fonts use the requested CDNs. Report tables remain fully usable when those services are offline. This task runs the application locally against real MySQL; it does not claim an externally hosted production deployment or real airline inventory integration.
