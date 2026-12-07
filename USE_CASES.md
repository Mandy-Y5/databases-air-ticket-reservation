# Waypoint: use cases and exact SQL

This is the separate query-reference document required for CSCI-SHU 213 Part 3. All request values pass through db.execute, which uses server SQL PREPARE / EXECUTE USING with driver-bound session variables. The following SQL catalog is copied from the actual executable queries.py constants; there is no hand-written alternative SQL path hidden behind the examples.

## Common checks on every protected route

1. Read role/identity from the signed session; load the corresponding user with customer_user, agent_user or staff_user. If absent, clear the session. Role decorators redirect anonymous users or return 403 to another role.
2. Staff load permissions on every request. permission_required independently runs permissions again for each Admin/Operator action. Staff airline is taken from the current database staff row and refreshed in the session.
3. Every POST checks the session CSRF token. Mutation identities, staff airline, fare, commission and assisting agent email are server-controlled. Q names may be selected from a role allowlist; SQL text itself is never assembled from request strings.

## All Part 3 use cases and Project 1 additions

### 1. Public search

- Route: `GET /`
- Guard: Public
- Exact query IDs: `search, airports`
- Behavior: Bare GET / lists all future Upcoming or Delayed flights, including sold-out flights. A filtered request requires both cities/airports and a UTC departure day. Invalid requests skip the flight query.

### 2. Public flight status

- Route: `GET /status`
- Guard: Public
- Exact query IDs: `status, airports`
- Behavior: Flight number and departure/arrival day, optionally narrowed by airline. Shows all five status values.

### 3. Register all roles

Before insertion, registration.py checks mixed passwords and customer phone, passport and geographic fields. The optional map check requires explicit selection. Manual confirmation is self-reported. See README for coverage.

- Route: `GET/POST /auth/register`
- Guard: Public + CSRF
- Exact query IDs: `airlines, register_customer / register_agent / register_staff`
- Behavior: Server validation, unique email handling; agent ID is a descriptive extra credential; no staff grants or agent assignments on registration.

### 4. Login / home

- Route: `GET/POST /auth/login; GET /customer/home, /agent/home, /staff/home`
- Guard: Credentials + CSRF; home role guard
- Exact query IDs: `customer_user / agent_user / staff_user; permissions; sales; tickets / staff_flights`
- Behavior: Stored SHA-256 (original Part 2) or MD5 (Part 3 registration/demo) hashes checked with constant-time comparison; agents must also supply their registered ID and staff use arbitrary unique usernames. Stores username/email, role, staff airline in signed Flask session. Role home links to all authorized use cases and shows flashes.

### 5. Customer My flights

- Route: `GET /customer/flights`
- Guard: Customer
- Exact query IDs: `tickets`
- Behavior: Authenticated customer identity forced in query; upcoming default, current/past/cancelled/all and route/date filters.

### 6. Customer purchase

- Route: `GET/POST /customer/purchase`
- Guard: Customer + CSRF
- Exact query IDs: `flight; lock_flight; customer_user; count_sold; available_ticket; insert_ticket; insert_purchase; insert_agent_identity (agent only)`
- Behavior: Lock first, validate sold-seat capacity and future status, reuse an unsold official ticket or allocate one, and write purchases atomically with numeric agent ID=NULL and the real UTC date.

### 7. Track spending

- Route: `GET /customer/spending`
- Guard: Customer
- Exact query IDs: `sales`
- Behavior: Default past-year total plus last-six-calendar-month chart. Custom month/date range affects total and zero-filled month buckets.

### 8. Customer logout

- Route: `POST /auth/logout; GET /auth/goodbye`
- Guard: CSRF
- Exact query IDs: `No mutation SQL`
- Behavior: Revoke the login token in the private instance directory, clear the signed session and show goodbye. Protected requests recheck identity and role.

### 9. Agent My flights

- Route: `GET /agent/flights`
- Guard: Agent
- Exact query IDs: `tickets`
- Behavior: Only tickets whose booking_agent_email matches the authenticated agent email; upcoming default and all required filters.

### 10. Agent purchase for customer

- Route: `GET/POST /agent/purchase`
- Guard: Agent + CSRF
- Exact query IDs: `flight; lock_flight; customer_user; agent_assignment; count_sold; available_ticket; insert_ticket; insert_purchase; insert_agent_identity (agent only)`
- Behavior: Customer must exist; verify agent email assignment server-side. Persist the official numeric agent ID and the exact authenticated email annotation in one transaction, never a hidden-field identity.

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
- Behavior: Own airline from database. Upcoming departures in the next 30 days by default; past/current/upcoming/cancelled/all/date/route filters. Foreign-airline manifests denied.

### 16. Create flight

- Route: `GET/POST /staff/flights/new`
- Guard: Staff + Admin + CSRF
- Exact query IDs: `planes; airports; staff_flights; own_plane; airport; create_flight`
- Behavior: Own-airline future-departure list for the next 30 days appears below the form on initial display and after validation errors. Own-airline fleet selector, validated airports/times/fare/status. Composite FK blocks cross-airline aircraft.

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

### 28. Project 1 flight status counts

- Route: `GET /staff/reports`
- Guard: Staff
- Exact query IDs: `status_counts`
- Behavior: Own-airline flight counts grouped by status in the selected departure-date window.

## Bound parameters and report shaping

`identity`, `role`, `airline` come from the authenticated database user. `number`, route filters and dates come from validated form/query fields. `start`/`end` are UTC half-open bounds; blank optional dates are SQL NULL. `now` and `purchase_date` come from the server UTC clock. `ticket_id` is an existing unsold ID or cursor.lastrowid. No request can supply the effective price, permission list or customer identity for a customer purchase.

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
SELECT airport_name,airport_city FROM airport ORDER BY airport_city,airport_name;
```

### customer_user

Load a customer by email.

```sql
SELECT * FROM customer WHERE email=%(identity)s;
```

### agent_user

Email is the official primary key; booking_agent_id remains an extra credential.

```sql
SELECT email,password,booking_agent_id FROM booking_agent WHERE email=%(identity)s;
```

### staff_user

Load staff by their unique username (not required to be an email).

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

Register an email-keyed agent, without an added global UNIQUE constraint on the descriptive ID.

```sql
INSERT INTO booking_agent(email,password,booking_agent_id) VALUES(%(email)s,%(password)s,%(booking_agent_id)s);
```

### register_staff

New staff has no permission rows.

```sql
INSERT INTO airline_staff(username,password,first_name,last_name,date_of_birth,airline_name)
VALUES(%(username)s,%(password)s,%(first_name)s,%(last_name)s,%(date_of_birth)s,%(airline)s);
```

### search

Browse all future departures or search by both endpoints and UTC departure date.

```sql
SELECT f.*,d.airport_city AS source_city,a.airport_city AS destination_city,ap.seats,
TIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,
ap.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases sold ON sold.ticket_id=t.ticket_id WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining
FROM flight f JOIN airport d ON d.airport_name=f.departure_airport
JOIN airport a ON a.airport_name=f.arrival_airport
JOIN airplane ap ON ap.airline_name=f.airline_name AND ap.airplane_id=f.airplane_id
WHERE f.departure_time>%(now)s AND LOWER(f.status) IN ('upcoming','delayed')
AND (%(source)s='' OR LOWER(d.airport_name)=LOWER(%(source)s) OR LOWER(d.airport_city)=LOWER(%(source)s))
AND (%(destination)s='' OR LOWER(a.airport_name)=LOWER(%(destination)s) OR LOWER(a.airport_city)=LOWER(%(destination)s))
AND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))
ORDER BY f.departure_time,f.airline_name,f.flight_num;
```

### status

Flight number and UTC arrival or departure date are required. Airline is optional.

```sql
SELECT f.*,d.airport_city AS source_city,a.airport_city AS destination_city,
TIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes
FROM flight f JOIN airport d ON d.airport_name=f.departure_airport JOIN airport a ON a.airport_name=f.arrival_airport
WHERE f.flight_num=%(number)s AND (%(airline)s='' OR f.airline_name=%(airline)s)
AND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s) OR (f.arrival_time>=%(start)s AND f.arrival_time<%(end)s))
ORDER BY f.departure_time;
```

### tickets

Owned customer tickets or tickets purchased by the authenticated agent, with filters.

```sql
SELECT t.ticket_id,t.airline_name,t.flight_num,p.customer_email,c.name AS customer_name,p.purchase_date,
f.departure_airport,f.arrival_airport,f.departure_time,f.arrival_time,f.status,f.price,
CASE WHEN p.booking_agent_id IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission
FROM ticket t JOIN purchase_details p ON p.ticket_id=t.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
JOIN customer c ON c.email=p.customer_email
WHERE ((%(role)s='customer' AND p.customer_email=%(identity)s) OR (%(role)s='agent' AND p.booking_agent_email=%(identity)s))
AND (%(view)s='all'
 OR (%(view)s='upcoming' AND LOWER(f.status) IN ('upcoming','delayed'))
 OR (%(view)s='current' AND LOWER(f.status)='in progress')
 OR (%(view)s='past' AND LOWER(f.status) IN ('arrived','completed'))
 OR (%(view)s='cancelled' AND LOWER(f.status)='cancelled'))
AND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))
AND (%(source)s='' OR f.departure_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(source)s) OR LOWER(airport_city)=LOWER(%(source)s)))
AND (%(destination)s='' OR f.arrival_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(destination)s) OR LOWER(airport_city)=LOWER(%(destination)s)))
ORDER BY f.departure_time,t.ticket_id;
```

### flight

Purchase review for a selected composite flight key.

```sql
SELECT f.*,a.seats,a.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases sold ON sold.ticket_id=t.ticket_id WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining,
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
SELECT COUNT(DISTINCT t.ticket_id) AS sold FROM ticket t JOIN purchases p ON p.ticket_id=t.ticket_id WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s;
```

### agent_assignment

Check agent may book the selected airline.

```sql
SELECT email FROM booking_agent_work_for WHERE email=%(identity)s AND airline_name=%(airline)s;
```

### insert_ticket

Allocate the official ticket record; customer and assisting agent belong only in purchases.

```sql
INSERT INTO ticket(airline_name,flight_num) VALUES(%(airline)s,%(number)s);
```

### insert_purchase

Write the official purchases relationship with the real UTC date and numeric agent ID.

```sql
INSERT INTO purchases(ticket_id,customer_email,booking_agent_id,purchase_date)
VALUES(%(ticket_id)s,%(customer)s,%(agent_id)s,%(purchase_date)s);
```

### sales

Shared scoped sales data for spending, commissions and staff reports.

```sql
SELECT p.ticket_id,p.customer_email,p.booking_agent_email,p.booking_agent_id AS booking_agent_id,p.purchase_date,t.airline_name,t.flight_num,f.price,
CASE WHEN p.booking_agent_id IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission
FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id
LEFT JOIN booking_agent b ON b.email=p.booking_agent_email
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
AND ((%(role)s='customer' AND p.customer_email=%(identity)s) OR (%(role)s='agent' AND p.booking_agent_email=%(identity)s) OR (%(role)s='staff' AND t.airline_name=%(airline)s))
ORDER BY p.purchase_date,p.ticket_id;
```

### top_customers_tickets

Agent top 5 customers by purchase count in past six months.

```sql
SELECT c.email,c.name,COUNT(*) AS value FROM ticket t JOIN purchase_details p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email
WHERE p.booking_agent_email=%(identity)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5;
```

### top_customers_commission

Agent top 5 customers by commission in past year.

```sql
SELECT c.email,c.name,SUM(ROUND(f.price*0.10,2)) AS value FROM ticket t
JOIN purchase_details p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.booking_agent_email=%(identity)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5;
```

### staff_flights

Staff own-airline schedule with date/route and past/current/future filters.

```sql
SELECT f.*,ap.seats,(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases sold ON sold.ticket_id=t.ticket_id WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS sold
FROM flight f JOIN airplane ap ON ap.airline_name=f.airline_name AND ap.airplane_id=f.airplane_id
WHERE f.airline_name=%(airline)s AND (%(start)s IS NULL OR f.departure_time>=%(start)s) AND (%(end)s IS NULL OR f.departure_time<%(end)s)
AND (%(view)s='all'
 OR (%(view)s='upcoming' AND LOWER(f.status) IN ('upcoming','delayed'))
 OR (%(view)s='current' AND LOWER(f.status)='in progress')
 OR (%(view)s='past' AND LOWER(f.status) IN ('arrived','completed'))
 OR (%(view)s='cancelled' AND LOWER(f.status)='cancelled'))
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
FROM ticket t JOIN purchase_details p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email
LEFT JOIN booking_agent b ON b.email=p.booking_agent_email
WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s ORDER BY c.name,t.ticket_id;
```

### planes

Own fleet for create-flight selection and airplane confirmation.

```sql
SELECT airline_name,airplane_id,seats FROM airplane WHERE airline_name=%(airline)s ORDER BY airplane_id;
```

### own_plane

Reject cross-airline plane injection.

```sql
SELECT airline_name,airplane_id,seats FROM airplane WHERE airline_name=%(airline)s AND airplane_id=%(plane)s;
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
SELECT airport_name,airport_city FROM airport WHERE airport_name=%(airport)s;
```

### top_agents_tickets

Own-airline top 5 agents by purchase count in rolling month or year.

```sql
SELECT b.email AS name,COUNT(*) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN booking_agent b ON b.email=p.booking_agent_email
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY b.email ORDER BY value DESC,b.email LIMIT 5;
```

### top_agents_commission

Own-airline top 5 agents by 10% commission in past year.

```sql
SELECT b.email AS name,SUM(ROUND(f.price*0.10,2)) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN booking_agent b ON b.email=p.booking_agent_email
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY b.email ORDER BY value DESC,b.email LIMIT 5;
```

### frequent

Completed-flight frequency in own airline during past year; UI retains first-place ties.

```sql
SELECT c.email,c.name,COUNT(*) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN customer c ON c.email=p.customer_email
WHERE t.airline_name=%(airline)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email;
```

### customer_history

Completed journeys for the selected customer, only on staff airline.

```sql
SELECT f.flight_num,f.departure_airport,f.departure_time,f.arrival_airport,f.arrival_time,f.status,t.ticket_id
FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=%(airline)s AND p.customer_email=%(customer)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time<=%(now)s
ORDER BY f.departure_time DESC;
```

### revenue

Own-airline direct vs agent gross revenue in rolling month/year.

```sql
SELECT CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END AS name,SUM(f.price) AS value
FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END;
```

### destinations

Top three completed passenger journey destination cities in last 3/12 months.

```sql
SELECT a.airport_city AS name,COUNT(*) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN airport a ON a.airport_name=f.arrival_airport
WHERE t.airline_name=%(airline)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s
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

### status_counts

Teacher Part 1 staff query: counts of delayed/on-time and other flight statuses in own airline.

```sql
SELECT status AS name,COUNT(*) AS value FROM flight
WHERE airline_name=%(airline)s AND departure_time>=%(start)s AND departure_time<%(end)s
GROUP BY status ORDER BY status;
```

### available_ticket

Reuse an unsold teacher ticket under the held flight lock before allocating another.

```sql
SELECT t.ticket_id FROM ticket t LEFT JOIN purchases p ON p.ticket_id=t.ticket_id
WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s AND p.ticket_id IS NULL ORDER BY t.ticket_id LIMIT 1 FOR UPDATE;
```

### insert_agent_identity

Persist exact agent email without changing the professor numeric-ID purchase field.

```sql
INSERT INTO purchase_agent_identity(ticket_id,customer_email,agent_email)
VALUES(%(ticket_id)s,%(customer)s,%(agent_email)s);
```

### legacy_number

Read-only lookup of a migrated alphanumeric flight identifier.

```sql
SELECT airline_name,flight_num FROM legacy_flight_number WHERE legacy_flight_num=%(number)s AND (%(airline)s='' OR airline_name=%(airline)s);
```

## Maintenance commands

init-db executes schema.sql statement-by-statement only against the already configured empty database. seed-demo executes seed.sql, including its explicit transaction. They never interpolate web inputs and never drop application tables. check-db executes these fixed integrity checks:

```sql
SELECT VERSION() AS version;
SELECT COUNT(*) AS n FROM purchase_details WHERE booking_agent_id IS NOT NULL AND booking_agent_email IS NULL;
SELECT ticket_id FROM purchases GROUP BY ticket_id HAVING COUNT(*)>1;
SELECT f.airline_name,f.flight_num FROM flight f
JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
JOIN ticket t ON t.airline_name=f.airline_name AND t.flight_num=f.flight_num
JOIN purchases p ON p.ticket_id=t.ticket_id
GROUP BY f.airline_name,f.flight_num,a.seats HAVING COUNT(DISTINCT t.ticket_id)>a.seats;
```

Test fixtures execute tests/reset_schema.sql only after verifying that the selected test database begins with waypoint_test. They delete/reseed only that isolated schema. The schema and seed files themselves are included verbatim as separate deliverables.

## Official purchases view and schema

The professor reference is reference/Professor_Part2_Official.sql. Core ticket stores only inventory/flight identity; purchases stores customer, numeric agent ID and purchase date. Exact compatibility differences are in docs/OFFICIAL_SCHEMA_ALIGNMENT.md. The current read-only view is:

```sql
CREATE VIEW purchase_details AS
SELECT p.*, CASE WHEN p.booking_agent_id IS NULL THEN NULL
    WHEN i.ticket_id IS NOT NULL THEN explicit_agent.email
    ELSE unique_agent.email END AS booking_agent_email
FROM purchases p
LEFT JOIN purchase_agent_identity i ON i.ticket_id=p.ticket_id AND i.customer_email=p.customer_email
LEFT JOIN booking_agent explicit_agent ON explicit_agent.email=i.agent_email AND explicit_agent.booking_agent_id=p.booking_agent_id
LEFT JOIN (SELECT booking_agent_id,MIN(email) AS email FROM booking_agent
           GROUP BY booking_agent_id HAVING COUNT(*)=1) unique_agent
    ON unique_agent.booking_agent_id=p.booking_agent_id;
```

When db.execute sees named placeholders it prepares the fixed template on the server with ? markers, binds driver-escaped values into session variables, executes USING those variables, captures rows/lastrowid, then deallocates the statement. Static schema/seed SQL executes directly. Data and SQL structure are never concatenated from request strings. Unsold ticket inventory is valid; only purchases reduce remaining seat capacity.

## December flight tools

Customer join/leave locks the flight, checks future departure, status, capacity and existing ownership. The customer dashboard lists their entries. Staff see the count within the own-airline manifest. Comparison uses the selected flight as its fare and route baseline. Creation and reactivation check the aircraft schedule. The Operator route binds the authenticated username to the transaction before updating flight status. The trigger in schema.sql records actual transitions.

### waitlist_position

Queue position for the signed-in customer.

```sql
SELECT COUNT(earlier.entry_id) AS position FROM flight_waitlist mine
    JOIN flight_waitlist earlier ON earlier.airline_name=mine.airline_name
        AND earlier.flight_num=mine.flight_num AND earlier.entry_id<=mine.entry_id
    WHERE mine.airline_name=%(airline)s AND mine.flight_num=%(number)s
        AND mine.customer_email=%(identity)s GROUP BY mine.entry_id
```

### waitlist_join

Keep the original place on repeat submissions.

```sql
INSERT INTO flight_waitlist (airline_name,flight_num,customer_email)
    VALUES (%(airline)s,%(number)s,%(identity)s)
    ON DUPLICATE KEY UPDATE entry_id=entry_id
```

### waitlist_leave

Remove only the selected customer from this queue.

```sql
DELETE FROM flight_waitlist WHERE airline_name=%(airline)s
    AND flight_num=%(number)s AND customer_email=%(identity)s
```

### already_booked

Check whether the traveler already has this flight.

```sql
SELECT 1 FROM ticket t JOIN purchases p USING(ticket_id)
    WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s
        AND p.customer_email=%(identity)s LIMIT 1
```

### waitlist_count

Staff manifest count for one flight.

```sql
SELECT COUNT(*) AS n FROM flight_waitlist
    WHERE airline_name=%(airline)s AND flight_num=%(number)s
```

### my_waitlist

Show the signed-in traveler their saved waitlist entries.

```sql
SELECT f.airline_name,f.flight_num,f.departure_time,f.status FROM flight_waitlist w
    JOIN flight f ON f.airline_name=w.airline_name AND f.flight_num=w.flight_num
    WHERE w.customer_email=%(identity)s ORDER BY f.departure_time DESC
```

### alternatives

Available same-airport departures within 72 hours of the selected departure.

```sql
SELECT f.airline_name,f.flight_num,f.departure_time,f.arrival_time,f.price, f.price-original.price AS difference,
        a.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases p USING(ticket_id)
                 WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining
    FROM flight original JOIN flight f ON f.departure_airport=original.departure_airport
        AND f.arrival_airport=original.arrival_airport
    JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
    WHERE original.airline_name=%(airline)s AND original.flight_num=%(number)s
      AND (f.airline_name<>original.airline_name OR f.flight_num<>original.flight_num)
      AND f.departure_time>%(now)s AND f.departure_time>=original.departure_time
      AND TIMESTAMPDIFF(SECOND,original.departure_time,f.departure_time)<=259200
      AND f.status IN ('Upcoming','Delayed')
      AND (%(agent)s IS NULL OR EXISTS (SELECT 1 FROM booking_agent_work_for w
          WHERE w.email=%(agent)s AND w.airline_name=f.airline_name))
    HAVING remaining>0 ORDER BY f.departure_time,f.price,f.airline_name,f.flight_num
```

### lock_plane

Serialize schedule writes on the owned airplane.

```sql
SELECT seats FROM airplane WHERE airline_name=%(airline)s AND airplane_id=%(plane)s FOR UPDATE
```

### schedule_conflict

Find an overlapping active assignment for this airplane.

```sql
SELECT flight_num FROM flight WHERE airline_name=%(airline)s AND airplane_id=%(plane)s
    AND flight_num<>%(number)s AND status<>'Cancelled' AND departure_time<%(arrival)s
    AND arrival_time>%(departure)s ORDER BY departure_time LIMIT 1
```

### status_history

Status changes for one airline flight.

```sql
SELECT old_status,new_status,changed_by,changed_at FROM flight_status_history
    WHERE airline_name=%(airline)s AND flight_num=%(number)s ORDER BY change_id DESC
```

## Travel and operations planning

The weekend planner executes weekend_pairs with the departure city/airport, Friday start, Sunday time limit, fare cap and optional assigned agent identity. Inventory counts completed purchases. The delay preview first uses own_flight and then connection_impact. For each distinct traveler it selects the next noncancelled segment before checking the connecting airport. The route subtracts the trial delay from the scheduled transfer time and groups travelers anonymously. The capacity preview uses flight, planes, waitlist_count and schedule_conflict for the authenticated airline. With an eligible plane, the number accommodated is the smaller of queue size and candidate seats less confirmed sales. A conflict or insufficient capacity for existing bookings rules out that aircraft.

### weekend_pairs

```sql
WITH available AS (
        SELECT f.*, a.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t
            JOIN purchases p USING(ticket_id)
            WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining
        FROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
        WHERE f.departure_time>%(now)s AND f.departure_time>=%(start)s AND f.arrival_time<=%(end)s
        AND f.status IN ('Upcoming','Delayed')
        AND (%(agent)s IS NULL OR EXISTS (SELECT 1 FROM booking_agent_work_for w
            WHERE w.airline_name=f.airline_name AND w.email=%(agent)s))
    )
    SELECT o.airline_name AS outbound_airline, o.flight_num AS outbound_number,
        r.airline_name AS return_airline, r.flight_num AS return_number,
        o.departure_airport AS origin, o.arrival_airport AS destination, dest.airport_city AS city,
        o.departure_time AS depart, r.arrival_time AS home_at, o.price+r.price AS total,
        TIMESTAMPDIFF(MINUTE,o.arrival_time,r.departure_time) AS stay_minutes
    FROM available o JOIN available r ON r.departure_airport=o.arrival_airport
        AND r.arrival_airport=o.departure_airport AND r.departure_time>o.arrival_time
    JOIN airport orig ON orig.airport_name=o.departure_airport
    JOIN airport dest ON dest.airport_name=o.arrival_airport
    WHERE (orig.airport_name=%(origin)s OR orig.airport_city=%(origin)s)
        AND o.departure_airport<>o.arrival_airport AND o.remaining>0 AND r.remaining>0
        AND o.price+r.price<=%(budget)s
    ORDER BY total, stay_minutes DESC, depart, outbound_airline, outbound_number, return_airline, return_number
    LIMIT 12
```

### connection_impact

```sql
WITH travelers AS (
        SELECT DISTINCT p.customer_email FROM ticket t JOIN purchases p USING(ticket_id)
        WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s
    ), segments AS (
        SELECT DISTINCT p.customer_email, f.airline_name, f.flight_num, f.departure_airport, f.departure_time
        FROM travelers v JOIN purchases p ON p.customer_email=v.customer_email
        JOIN ticket t ON t.ticket_id=p.ticket_id
        JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
        WHERE f.departure_time >= %(arrival)s AND f.departure_time <= DATE_ADD(%(arrival)s, INTERVAL 1 DAY)
        AND f.status <> 'Cancelled'
    ), ranked AS (
        SELECT segments.*, ROW_NUMBER() OVER (
            PARTITION BY customer_email ORDER BY departure_time,airline_name,flight_num
        ) AS sequence_num FROM segments
    )
    SELECT TIMESTAMPDIFF(MINUTE,%(arrival)s,departure_time) AS scheduled_minutes, COUNT(*) AS travelers
    FROM ranked WHERE sequence_num=1 AND departure_airport=%(destination)s
    GROUP BY departure_time ORDER BY departure_time
```

### Account recovery and login protection

POST /auth/forgot looks up the selected role using customer_user, agent_user or staff_user. The response is identical for unknown accounts. Only the newest 15-minute message remains. POST /auth/demo-inbox requires loopback access and the separate presenter key. POST /auth/reset takes its role and identity from the matching message. The three fixed password updates are:

```sql
UPDATE customer SET password=%(password)s WHERE email=%(identity)s
UPDATE booking_agent SET password=%(password)s WHERE email=%(identity)s
UPDATE airline_staff SET password=%(password)s WHERE username=%(identity)s
```

The private local SQLite store serializes reset and login attempts using BEGIN IMMEDIATE. Its accounts table tracks failures, cooldown and session generation by role and canonical identity. Its mail table is the simulated inbox. Exact parameterized statements are in account_security.py and blueprints/auth_routes.py. Successful reset consumes the message, clears the cooldown and increments the generation checked on protected requests. Registration verifies password confirmation before insertion. The customer unique index rejects duplicate issuing-country and passport-number pairs.

### lock_customer

Serialize purchases across channels before taking an inventory snapshot.

```sql
SELECT email FROM customer WHERE email=%(identity)s FOR UPDATE
```

### booking_conflicts

Check exact duplicates and active overlapping intervals across airlines.

```sql
SELECT DISTINCT f.airline_name,f.flight_num,f.departure_time,f.arrival_time,
       (f.airline_name=%(airline)s AND f.flight_num=%(number)s) AS same_flight
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.customer_email=%(customer)s AND f.status <> 'Cancelled'
AND ((f.airline_name=%(airline)s AND f.flight_num=%(number)s)
 OR (f.departure_time < %(arrival)s AND f.arrival_time > %(departure)s))
ORDER BY same_flight DESC,f.departure_time,f.airline_name,f.flight_num
```

### authorized_airlines

Agent Overview reads the signed-in email on every visit. Checkout independently verifies the selected airline.

```sql
SELECT airline_name FROM booking_agent_work_for WHERE email=%(identity)s ORDER BY airline_name
```

### due_flights

```sql
SELECT airline_name,flight_num FROM flight WHERE ((arrival_time<=%(at)s AND LOWER(status) IN ('upcoming','delayed','in progress'))
 OR (departure_time<=%(at)s AND LOWER(status) IN ('upcoming','delayed')))
```

### advance_flight

```sql
UPDATE flight SET status=CASE WHEN arrival_time<=%(at)s THEN 'Arrived' ELSE 'In progress' END
WHERE airline_name=%(airline_name)s AND flight_num=%(flight_num)s AND ((arrival_time<=%(at)s AND LOWER(status) IN ('upcoming','delayed','in progress'))
 OR (departure_time<=%(at)s AND LOWER(status) IN ('upcoming','delayed')))
```

### owned_trip

Review one reservation belonging to the signed-in customer.

```sql
SELECT f.*,t.ticket_id FROM purchases p JOIN ticket t USING(ticket_id)
JOIN flight f USING(airline_name,flight_num)
WHERE p.customer_email=%(identity)s AND t.ticket_id=%(id)s
```

### locked_trip

Recheck ownership under the inventory lock.

```sql
SELECT f.*,t.ticket_id FROM purchases p JOIN ticket t USING(ticket_id)
JOIN flight f USING(airline_name,flight_num)
WHERE p.customer_email=%(identity)s AND t.ticket_id=%(id)s FOR UPDATE
```

### unlink_agent

Remove attribution for this purchase only.

```sql
DELETE FROM purchase_agent_identity WHERE ticket_id=%(id)s AND customer_email=%(identity)s
```

### cancel_trip

Remove the confirmed purchase.

```sql
DELETE FROM purchases WHERE ticket_id=%(id)s AND customer_email=%(identity)s
```

### release_ticket

Keep shared imported tickets while any owner remains.

```sql
DELETE FROM ticket WHERE ticket_id=%(id)s AND NOT EXISTS (SELECT 1 FROM purchases WHERE ticket_id=%(id)s)
```

### same_time

Compare available fares at the identical UTC departure.

```sql
SELECT f.airline_name,f.flight_num,f.departure_time,f.arrival_time,f.price, f.price-original.price AS difference,
        a.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases p USING(ticket_id)
                 WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining
    FROM flight original JOIN flight f ON f.departure_airport=original.departure_airport
        AND f.arrival_airport=original.arrival_airport
    JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
    WHERE original.airline_name=%(airline)s AND original.flight_num=%(number)s
      AND (f.airline_name<>original.airline_name OR f.flight_num<>original.flight_num)
      AND f.departure_time>%(now)s AND f.departure_time=original.departure_time
      AND f.status IN ('Upcoming','Delayed')
      AND (%(agent)s IS NULL OR EXISTS (SELECT 1 FROM booking_agent_work_for w
          WHERE w.email=%(agent)s AND w.airline_name=f.airline_name))
    HAVING remaining>0 ORDER BY f.departure_time,f.price,f.airline_name,f.flight_num
```
