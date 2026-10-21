# Waypoint: use cases and exact SQL

This is the separate query-reference document required for CSCI-SHU 213 Part 3. All request data is bound through `cursor.execute(sql, params)` in db.py. The following SQL catalog is copied from the actual executable queries.py constants; there is no hand-written alternative SQL path hidden behind the examples.

## Common checks on every protected route

1. Read role/identity from the signed session; load the corresponding user with customer_user, agent_user or staff_user. If absent, clear the session. Role decorators redirect anonymous users or return 403 to another role.
2. Staff load permissions on every request. permission_required independently runs permissions again for each Admin/Operator action. Staff airline is taken from the current database staff row and refreshed in the session.
3. Every POST checks the session CSRF token. Mutation identities, staff airline, fare, commission and booking agent ID are server-controlled. Q names may be selected from a role allowlist; SQL text itself is never assembled from request strings.

## All 27 use cases

### 1. Public search

- Route: `GET /`
- Guard: Public
- Exact query IDs: `search, airports`
- Behavior: Optional source/destination city-or-airport and departure day. Future sellable flights only; remaining seats from ticket count.

### 2. Public flight status

- Route: `GET /status`
- Guard: Public
- Exact query IDs: `status, airports`
- Behavior: Flight number plus departure OR arrival date; optional airline. Shows all five status values.

### 3. Register all roles

- Route: `GET/POST /auth/register`
- Guard: Public + CSRF
- Exact query IDs: `airlines, register_customer / register_agent / register_staff`
- Behavior: Server validation, unique email/agent ID handling; no staff grants or agent assignments on registration.

### 4. Login / home

- Route: `GET/POST /auth/login; GET /customer/home, /agent/home, /staff/home`
- Guard: Credentials + CSRF; home role guard
- Exact query IDs: `customer_user / agent_user / staff_user; permissions; sales; tickets / staff_flights`
- Behavior: hashlib.md5(input) checked with constant-time comparison. Stores username/email, role, staff airline in signed Flask session. Role home links to all authorized use cases and shows flashes.

### 5. Customer My flights

- Route: `GET /customer/flights`
- Guard: Customer
- Exact query IDs: `tickets`
- Behavior: Authenticated customer identity forced in query; upcoming default, past/all and route/date filters.

### 6. Customer purchase

- Route: `GET/POST /customer/purchase`
- Guard: Customer + CSRF
- Exact query IDs: `flight; lock_flight; customer_user; count_sold; insert_ticket; insert_purchase`
- Behavior: Lock first, validate inventory and future sellable status, insert ticket/purchases atomically with agent=NULL and server date.

### 7. Track spending

- Route: `GET /customer/spending`
- Guard: Customer
- Exact query IDs: `sales`
- Behavior: Default past-year total plus last-six-calendar-month chart. Custom month/date range affects total and zero-filled month buckets.

### 8. Customer logout

- Route: `POST /auth/logout; GET /auth/goodbye`
- Guard: CSRF
- Exact query IDs: `No mutation SQL`
- Behavior: Clear signed session and show goodbye. Protected requests recheck identity and role.

### 9. Agent My flights

- Route: `GET /agent/flights`
- Guard: Agent
- Exact query IDs: `tickets`
- Behavior: Only records with the authenticated booking_agent_id; upcoming default and all required filters.

### 10. Agent purchase for customer

- Route: `GET/POST /agent/purchase`
- Guard: Agent + CSRF
- Exact query IDs: `flight; lock_flight; customer_user; agent_assignment; count_sold; insert_ticket; insert_purchase`
- Behavior: Customer must exist; verify agent email assignment server-side. Persist authenticated agent ID, never a hidden-field identity.

### 11. Agent search

- Route: `GET /`
- Guard: Public / Agent
- Exact query IDs: `search, airports`
- Behavior: Shared search; assignment is checked again at purchase time.

### 12. My commission

- Route: `GET /agent/commission`
- Guard: Agent
- Exact query IDs: `sales`
- Behavior: Default last 30 UTC dates total/average commission and sold-ticket count; custom inclusive range.

### 13. Top customers

- Route: `GET /agent/customers`
- Guard: Agent
- Exact query IDs: `top_customers_tickets; top_customers_commission`
- Behavior: Top 5 by six-month ticket count and one-year 10% commission, separate bar charts and accessible tables.

### 14. Agent logout

- Route: `POST /auth/logout`
- Guard: CSRF
- Exact query IDs: `No mutation SQL`
- Behavior: Clears session; redirects to goodbye page.

### 15. Staff schedule and customers

- Route: `GET /staff/flights; GET /staff/flights/<number>/passengers`
- Guard: Staff
- Exact query IDs: `staff_flights; own_flight; passengers`
- Behavior: Own airline from database. Next 30 days default; past/current/upcoming/date/route filters. Foreign-airline manifests denied.

### 16. Create flight

- Route: `GET/POST /staff/flights/new`
- Guard: Staff + Admin + CSRF
- Exact query IDs: `planes; airports; own_plane; airport; create_flight`
- Behavior: Own-airline fleet selector, validated airports/times/fare/status. Composite FK blocks cross-airline aircraft.

### 17. Change flight status

- Route: `POST /staff/flights/status`
- Guard: Staff + Operator + CSRF
- Exact query IDs: `own_flight; status_update`
- Behavior: Status allowlist and own airline. Admin without Operator is denied.

### 18. Add airplane

- Route: `GET/POST /staff/airplanes`
- Guard: Staff + Admin + CSRF
- Exact query IDs: `add_plane; planes`
- Behavior: Owned airline from authentication. Positive ID/capacity; updated confirmation lists complete fleet.

### 19. Add airport

- Route: `GET/POST /staff/airports`
- Guard: Staff + Admin + CSRF
- Exact query IDs: `add_airport; airports`
- Behavior: Adds a global airport under the exact required schema; duplicate names rejected inline.

### 20. Top booking agents

- Route: `GET /staff/agents`
- Guard: Staff
- Exact query IDs: `top_agents_tickets; top_agents_commission`
- Behavior: Own-airline top five monthly/yearly sales and yearly commission.

### 21. Frequent customers / history

- Route: `GET /staff/customers`
- Guard: Staff
- Exact query IDs: `frequent; customer_history`
- Behavior: Past-year Arrived traveler frequency; retain first-place ties. History scoped to own airline.

### 22. Sales reports

- Route: `GET /staff/reports`
- Guard: Staff
- Exact query IDs: `sales`
- Behavior: Fixed rolling month/year totals plus custom count/gross revenue and monthly count chart.

### 23. Direct / agent revenue

- Route: `GET /staff/revenue`
- Guard: Staff
- Exact query IDs: `revenue`
- Behavior: Gross fares grouped by NULL/non-NULL assisting agent, rolling month/year pie/doughnut charts and tables.

### 24. Top destinations

- Route: `GET /staff/destinations`
- Guard: Staff
- Exact query IDs: `destinations`
- Behavior: Top 3 city destinations of Arrived passenger journeys in 3/12 month intervals.

### 25. Grant permissions

- Route: `GET/POST /staff/permissions`
- Guard: Staff + Admin + CSRF
- Exact query IDs: `colleagues; grants; same_airline_staff; grant`
- Behavior: Checkboxes accept Admin/Operator, check target airline, add selected grants; no privilege granted on registration.

### 26. Assign booking agents

- Route: `GET/POST /staff/agent-access`
- Guard: Staff + Admin + CSRF
- Exact query IDs: `agent_user; assign_agent; assigned_agents`
- Behavior: Agent must exist; link only current staff airline. Duplicate assignment is idempotent.

### 27. Staff logout

- Route: `POST /auth/logout`
- Guard: CSRF
- Exact query IDs: `No mutation SQL`
- Behavior: Same clear-session/goodbye component.

## Bound parameters and report shaping

`identity`, `role`, `agent_id`, `airline` come from the authenticated database user. `number`, route filters and dates come from validated form/query fields. `start`/`end` are UTC half-open bounds; blank optional dates are SQL NULL. `now` and `purchase_date` come from the server UTC clock. `ticket_id` is cursor.lastrowid. No request can supply the effective price, permission list or customer identity for a customer purchase.

The sales query returns DECIMAL prices and per-ticket commissions; Python Decimal sums these rows and divides commission by ticket count (zero for no tickets). Calendar month buckets are built in services.buckets with explicit zero-filled months. Chart.js receives only labels and numeric presentation copies. All counts/rankings/commission/revenue queries preserve airline/agent/customer scope. See docs/SCHEMA_AND_CONVENTIONS.md for date and travel-completion conventions.

## Executable SQL catalog

### airlines

Staff registration airline selector.

```sql
SELECT airline_name FROM airline ORDER BY airline_name;
```

### airports

Public airport options and staff flight forms.

```sql
SELECT * FROM airport ORDER BY airport_city,airport_name;
```

### customer_user

Load a customer by email.

```sql
SELECT * FROM customer WHERE email=%(identity)s;
```

### agent_user

Load an agent by email, including agent ID.

```sql
SELECT * FROM booking_agent WHERE email=%(identity)s;
```

### staff_user

Load staff by email and their database airline.

```sql
SELECT * FROM airline_staff WHERE username=%(identity)s;
```

### permissions

Read live staff permissions on every protected request.

```sql
SELECT permission_type FROM permission WHERE username=%(identity)s;
```

### register_customer

Customer registration, hash computed with hashlib.md5.

```sql
INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_expiration,passport_country,date_of_birth)
VALUES(%(email)s,%(name)s,%(password)s,%(building_number)s,%(street)s,%(city)s,%(state)s,%(phone_number)s,%(passport_number)s,%(passport_expiration)s,%(passport_country)s,%(date_of_birth)s);
```

### register_agent

New agent has no airline assignment.

```sql
INSERT INTO booking_agent(email,password,booking_agent_id) VALUES(%(email)s,%(password)s,%(booking_agent_id)s);
```

### register_staff

New staff has no permission rows.

```sql
INSERT INTO airline_staff(username,password,first_name,last_name,date_of_birth,airline_name)
VALUES(%(email)s,%(password)s,%(first_name)s,%(last_name)s,%(date_of_birth)s,%(airline)s);
```

### search

Public future flight search, city OR airport, optional date, with live seat inventory.

```sql
SELECT f.*,d.airport_city AS source_city,a.airport_city AS destination_city,ap.seats,
TIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,
ap.seats-(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining
FROM flight f JOIN airport d ON d.airport_name=f.departure_airport
JOIN airport a ON a.airport_name=f.arrival_airport
JOIN airplane ap ON ap.airline_name=f.airline_name AND ap.airplane_id=f.airplane_id
WHERE f.departure_time>%(now)s AND f.status IN ('Upcoming','Delayed')
AND (%(source)s='' OR LOWER(d.airport_name)=LOWER(%(source)s) OR LOWER(d.airport_city)=LOWER(%(source)s))
AND (%(destination)s='' OR LOWER(a.airport_name)=LOWER(%(destination)s) OR LOWER(a.airport_city)=LOWER(%(destination)s))
AND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))
ORDER BY f.departure_time,f.airline_name,f.flight_num;
```

### status

Public lookup matches arrival OR departure day; optional airline.

```sql
SELECT f.*,d.airport_city AS source_city,a.airport_city AS destination_city,
TIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes
FROM flight f JOIN airport d ON d.airport_name=f.departure_airport JOIN airport a ON a.airport_name=f.arrival_airport
WHERE f.flight_num=%(number)s AND (%(airline)s='' OR f.airline_name=%(airline)s)
AND ((f.departure_time>=%(start)s AND f.departure_time<%(end)s) OR (f.arrival_time>=%(start)s AND f.arrival_time<%(end)s))
ORDER BY f.departure_time;
```

### tickets

Owned customer tickets or tickets purchased by the authenticated agent, with filters.

```sql
SELECT t.ticket_id,t.airline_name,t.flight_num,p.customer_email,c.name AS customer_name,p.purchase_date,
f.departure_airport,f.arrival_airport,f.departure_time,f.arrival_time,f.status,f.price,
CASE WHEN p.booking_agent_id IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission
FROM ticket t JOIN purchases p ON p.ticket_id=t.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
JOIN customer c ON c.email=p.customer_email
WHERE ((%(role)s='customer' AND p.customer_email=%(identity)s) OR (%(role)s='agent' AND p.booking_agent_id=%(agent_id)s))
AND (%(view)s='all' OR (%(view)s='upcoming' AND f.departure_time>%(now)s) OR (%(view)s='past' AND f.departure_time<=%(now)s))
AND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))
AND (%(source)s='' OR f.departure_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(source)s) OR LOWER(airport_city)=LOWER(%(source)s)))
AND (%(destination)s='' OR f.arrival_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(destination)s) OR LOWER(airport_city)=LOWER(%(destination)s)))
ORDER BY f.departure_time,t.ticket_id;
```

### flight

Purchase review for a selected composite flight key.

```sql
SELECT f.*,a.seats,a.seats-(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining,
TIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,
d.airport_city AS source_city,r.airport_city AS destination_city
FROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
JOIN airport d ON d.airport_name=f.departure_airport JOIN airport r ON r.airport_name=f.arrival_airport
WHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s;
```

### lock_flight

First SQL in booking transaction: serialize inventory on selected flight and owned airplane.

```sql
SELECT f.*,a.seats FROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
WHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s FOR UPDATE;
```

### count_sold

Recheck inventory after the flight lock is held.

```sql
SELECT COUNT(*) AS sold FROM ticket WHERE airline_name=%(airline)s AND flight_num=%(number)s;
```

### agent_assignment

Check agent may book the selected airline.

```sql
SELECT email FROM booking_agent_work_for WHERE email=%(identity)s AND airline_name=%(airline)s;
```

### insert_ticket

Allocate ticket ID using MySQL AUTO_INCREMENT.

```sql
INSERT INTO ticket(airline_name,flight_num) VALUES(%(airline)s,%(number)s);
```

### insert_purchase

Record ownership/agent/date atomically with ticket.

```sql
INSERT INTO purchases(ticket_id,customer_email,booking_agent_id,purchase_date) VALUES(%(ticket_id)s,%(customer)s,%(agent_id)s,%(purchase_date)s);
```

### sales

Shared scoped sales data for spending, commissions and staff reports.

```sql
SELECT p.ticket_id,p.customer_email,p.booking_agent_id,p.purchase_date,t.airline_name,t.flight_num,f.price,
CASE WHEN p.booking_agent_id IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
AND ((%(role)s='customer' AND p.customer_email=%(identity)s) OR (%(role)s='agent' AND p.booking_agent_id=%(agent_id)s) OR (%(role)s='staff' AND t.airline_name=%(airline)s))
ORDER BY p.purchase_date,p.ticket_id;
```

### top_customers_tickets

Agent top 5 customers by purchase count in past six months.

```sql
SELECT c.email,c.name,COUNT(*) AS value FROM purchases p JOIN customer c ON c.email=p.customer_email
WHERE p.booking_agent_id=%(agent_id)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5;
```

### top_customers_commission

Agent top 5 customers by commission in past year.

```sql
SELECT c.email,c.name,SUM(ROUND(f.price*0.10,2)) AS value FROM purchases p JOIN customer c ON c.email=p.customer_email
JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.booking_agent_id=%(agent_id)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5;
```

### staff_flights

Staff own-airline schedule with date/route and past/current/future filters.

```sql
SELECT f.*,ap.seats,(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS sold
FROM flight f JOIN airplane ap ON ap.airline_name=f.airline_name AND ap.airplane_id=f.airplane_id
WHERE f.airline_name=%(airline)s AND f.departure_time>=%(start)s AND f.departure_time<%(end)s
AND (%(view)s='all' OR (%(view)s='upcoming' AND f.departure_time>%(now)s) OR (%(view)s='past' AND f.arrival_time<%(now)s) OR (%(view)s='current' AND f.departure_time<=%(now)s AND f.arrival_time>=%(now)s))
AND (%(source)s='' OR f.departure_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(source)s) OR LOWER(airport_city)=LOWER(%(source)s)))
AND (%(destination)s='' OR f.arrival_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(destination)s) OR LOWER(airport_city)=LOWER(%(destination)s)))
ORDER BY f.departure_time,f.flight_num;
```

### own_flight

Verify staff can address a flight only in their airline.

```sql
SELECT * FROM flight WHERE airline_name=%(airline)s AND flight_num=%(number)s;
```

### passengers

Own-airline flight manifest, including booked customer identity and assisting agent.

```sql
SELECT t.ticket_id,c.name,c.email,c.phone_number,p.purchase_date,b.email AS agent_email
FROM ticket t JOIN purchases p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email
LEFT JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id
WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s ORDER BY c.name,t.ticket_id;
```

### planes

Own fleet for create-flight selection and airplane confirmation.

```sql
SELECT * FROM airplane WHERE airline_name=%(airline)s ORDER BY airplane_id;
```

### own_plane

Reject cross-airline plane injection.

```sql
SELECT * FROM airplane WHERE airline_name=%(airline)s AND airplane_id=%(plane)s;
```

### create_flight

Admin creates a flight in their authenticated airline.

```sql
INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)
VALUES(%(airline)s,%(number)s,%(source)s,%(departure)s,%(destination)s,%(arrival)s,%(price)s,%(status)s,%(plane)s);
```

### status_update

Operator status mutation restricted to own airline.

```sql
UPDATE flight SET status=%(status)s WHERE airline_name=%(airline)s AND flight_num=%(number)s;
```

### add_plane

Admin adds own-airline airplane.

```sql
INSERT INTO airplane(airline_name,airplane_id,seats) VALUES(%(airline)s,%(plane)s,%(seats)s);
```

### add_airport

Admin adds an airport (global entity under the required schema).

```sql
INSERT INTO airport(airport_name,airport_city) VALUES(%(name)s,%(city)s);
```

### airport

Validate a referenced airport.

```sql
SELECT * FROM airport WHERE airport_name=%(airport)s;
```

### top_agents_tickets

Own-airline top 5 agents by purchase count in rolling month or year.

```sql
SELECT b.email AS name,COUNT(*) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY b.email ORDER BY value DESC,b.email LIMIT 5;
```

### top_agents_commission

Own-airline top 5 agents by 10% commission in past year.

```sql
SELECT b.email AS name,SUM(ROUND(f.price*0.10,2)) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY b.email ORDER BY value DESC,b.email LIMIT 5;
```

### frequent

Completed-flight frequency in own airline during past year; UI retains first-place ties.

```sql
SELECT c.email,c.name,COUNT(*) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN customer c ON c.email=p.customer_email
WHERE t.airline_name=%(airline)s AND f.status='Arrived' AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email;
```

### customer_history

Completed journeys for the selected customer, only on staff airline.

```sql
SELECT f.flight_num,f.departure_airport,f.departure_time,f.arrival_airport,f.arrival_time,f.status,t.ticket_id
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=%(airline)s AND p.customer_email=%(customer)s AND f.status='Arrived' AND f.arrival_time<=%(now)s
ORDER BY f.departure_time DESC;
```

### revenue

Own-airline direct vs agent gross revenue in rolling month/year.

```sql
SELECT CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END AS name,SUM(f.price) AS value
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END;
```

### destinations

Top three completed passenger journey destination cities in last 3/12 months.

```sql
SELECT a.airport_city AS name,COUNT(*) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN airport a ON a.airport_name=f.arrival_airport
WHERE t.airline_name=%(airline)s AND f.status='Arrived' AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s
GROUP BY a.airport_city ORDER BY value DESC,a.airport_city LIMIT 3;
```

### colleagues

Staff permission management only lists same-airline staff.

```sql
SELECT username,first_name,last_name FROM airline_staff WHERE airline_name=%(airline)s ORDER BY username;
```

### same_airline_staff

Verify permission target belongs to own airline.

```sql
SELECT username FROM airline_staff WHERE username=%(target)s AND airline_name=%(airline)s;
```

### grants

Own-airline permission overview.

```sql
SELECT p.username,p.permission_type FROM permission p JOIN airline_staff s ON s.username=p.username
WHERE s.airline_name=%(airline)s ORDER BY p.username,p.permission_type;
```

### grant

Grant a permission without deleting existing grants.

```sql
INSERT IGNORE INTO permission(username,permission_type) VALUES(%(target)s,%(permission)s);
```

### assign_agent

Allow an existing agent to work for own airline.

```sql
INSERT IGNORE INTO booking_agent_work_for(email,airline_name) VALUES(%(email)s,%(airline)s);
```

### assigned_agents

Own-airline assignment overview.

```sql
SELECT b.email,b.booking_agent_id FROM booking_agent_work_for w JOIN booking_agent b ON b.email=w.email
WHERE w.airline_name=%(airline)s ORDER BY b.email;
```

## Maintenance commands

init-db executes schema.sql statement-by-statement only against the already configured empty database. seed-demo executes seed.sql, including its explicit transaction. They never interpolate web inputs and never drop application tables. check-db executes these fixed integrity checks:

```sql
SELECT VERSION() AS version;
SELECT COUNT(*) AS n FROM ticket t LEFT JOIN purchases p ON p.ticket_id=t.ticket_id WHERE p.ticket_id IS NULL;
SELECT f.airline_name,f.flight_num FROM flight f
JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
JOIN ticket t ON t.airline_name=f.airline_name AND t.flight_num=f.flight_num
GROUP BY f.airline_name,f.flight_num,a.seats HAVING COUNT(*)>a.seats;
```

Test fixtures execute tests/reset_schema.sql only after verifying that the selected test database begins with waypoint_test. They delete/reseed only that isolated schema. The schema and seed files themselves are included verbatim as separate deliverables.
