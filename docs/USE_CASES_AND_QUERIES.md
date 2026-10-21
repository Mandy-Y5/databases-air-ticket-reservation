# Use cases and executed queries

This separate hand-in document maps every required public, customer, agent and staff use case to its routes, authorization and SQL. SQL parameters are bound with sqlite3 named parameters or converted to PyMySQL named placeholders; request strings never become SQL identifiers. The executable business-query catalog is `airticket/queries.py`. Authentication and small management lookups live in `auth.py` / `web.py`.

## Common authorization and parameters

`:identity`, `:role`, and staff `:airline` come from a live database-backed session and user row. Public search airline/flight inputs are allowed only for reads; booking airline/number are selected inputs subject to existence, availability and assignment checks. Customer identity, sale price and commission are server controlled. CSRF tokens are required on every POST. Registration and login rotate/validate sessions; logout deletes the server token.

Dates are computed in Python in UTC and passed as half-open start/end bounds. Custom end days include the entire selected day. SQL sales rows are summed with Python Decimal, grouped by purchase month, and zero-filled for charts. Ticket-count aggregation is per row; average commission is total divided by ticket count (zero when no tickets). See SCHEMA.md for precise month/year and completed-travel conventions.

## Full required use-case mapping

### P1. Public flight search

- Route: `GET /`
- Authorization: None
- Queries: `search`
- Behavior: Match city or airport, optional departure date; future departures with sellable status.

### P2. Public status

- Route: `GET /status`
- Authorization: None
- Queries: `status`
- Behavior: Flight number plus arrival OR departure date. Optional airline disambiguates duplicate numbers.

### A1. Register

- Route: `GET/POST /register`
- Authorization: Public; CSRF
- Queries: `register_customer, register_agent, register_staff`
- Behavior: Each role inserts into its own table. Public registration never adds staff_permission or agent_works_for.

### A2. Login / homepage

- Route: `GET/POST /login; GET /dashboard`
- Authorization: Credentials; agent ID
- Queries: `login_customer, login_agent, login_staff, start_session, authenticate_session, permissions`
- Behavior: Passwords checked in the host language; MD5 imported credentials accepted then upgraded to scrypt. Home page links to authorized use cases.

### C1. Customer flights

- Route: `GET /my-flights`
- Authorization: Customer session
- Queries: `my_tickets`
- Behavior: role=customer and identity from session. Default upcoming; past/all/date/route options.

### C2. Customer purchase

- Route: `GET/POST /purchase`
- Authorization: Customer; CSRF
- Queries: `purchase_flight, sold, insert_ticket, insert_sale, counter`
- Behavior: Customer identity forced to session identity. Flight price and zero commission set by server. Atomic inventory validation.

### C3. Customer search

- Route: `GET /`
- Authorization: Public / Customer
- Queries: `search`
- Behavior: Same shared public component.

### C4. Track spending

- Route: `GET /reports`
- Authorization: Customer session
- Queries: `sales`
- Behavior: Past-year total; current plus five previous months bar chart by purchase month; custom inclusive date ranges and zero-filled buckets.

### C5. Customer logout

- Route: `POST /logout`
- Authorization: CSRF
- Queries: `end_session`
- Behavior: Delete database session and clear cookie session.

### B1. Agent flights

- Route: `GET /my-flights`
- Authorization: Agent session
- Queries: `my_tickets`
- Behavior: role=agent; only agent-assisted purchases made by this agent. Upcoming default.

### B2. Agent purchase

- Route: `GET/POST /purchase`
- Authorization: Agent; CSRF
- Queries: `purchase_flight, agent_authorized, sold, insert_ticket, insert_sale, counter, existing_customer`
- Behavior: Registered customer email required. Airline must appear in agent_works_for. Fixed 10% commission snapshot.

### B3. Agent search

- Route: `GET /`
- Authorization: Public / Agent
- Queries: `search`
- Behavior: Search all airlines; purchasing separately enforces assignment.

### B4. Agent commission

- Route: `GET /reports`
- Authorization: Agent session
- Queries: `sales`
- Behavior: Default past 30 days: total commission, average commission per ticket, ticket count. Custom date range supported.

### B5. Top customers

- Route: `GET /reports`
- Authorization: Agent session
- Queries: `top_customers_count, top_customers_commission`
- Behavior: Two top-five lists/charts: count over six months; commission over one year.

### B6. Agent logout

- Route: `POST /logout`
- Authorization: CSRF
- Queries: `end_session`
- Behavior: Same session invalidation component.

### S1. Staff flights / customers

- Route: `GET /staff/flights; GET /staff/passengers/<number>`
- Authorization: Staff session
- Queries: `staff_flights, passengers, owns_flight`
- Behavior: Own airline only. Default next 30 days. Dates/routes support past/current/future; passenger manifest checked against own flight.

### S2. Create flight

- Route: `POST /staff/manage action=flight`
- Authorization: Staff + Admin; CSRF
- Queries: `insert_flight, owns_plane`
- Behavior: Own airline from database, owned plane, airports exist, price valid, future departure and ordered times. Defaults/status upcoming.

### S3. Change status

- Route: `POST /staff/status`
- Authorization: Staff + Operator; CSRF
- Queries: `change_status, owns_flight`
- Behavior: Own-airline update only; allowed statuses upcoming/in-progress/delayed/completed/cancelled.

### S4. Add airplane

- Route: `POST /staff/manage action=plane`
- Authorization: Staff + Admin; CSRF
- Queries: `insert_plane, own_planes`
- Behavior: Positive integer ID/capacity. Confirmation returns to updated own-airline fleet list.

### S5. Add airport

- Route: `POST /staff/manage action=airport`
- Authorization: Staff + Admin; CSRF
- Queries: `airport_exists, insert_airport, airport_link, own_airports`
- Behavior: Global airport row plus own-airline association. Reuse same-name/same-city airport without duplicate row.

### S6. Booking agent rankings

- Route: `GET /reports`
- Authorization: Staff session
- Queries: `top_agents_count, top_agents_commission`
- Behavior: Own-airline top five ticket sellers in last month/year; commission ranking in last year.

### S7. Frequent customer / history

- Route: `GET /reports; GET /staff/customer`
- Authorization: Staff session
- Queries: `frequent_customers, customer_history`
- Behavior: Most completed journeys last year, retain all first-place ties. A customer history lists only completed flights on this airline.

### S8. Sales reports

- Route: `GET /reports`
- Authorization: Staff session
- Queries: `sales`
- Behavior: Custom and rolling month/year ticket totals; month-by-month count chart. No cross-airline rows.

### S9. Direct / indirect revenue

- Route: `GET /reports`
- Authorization: Staff session
- Queries: `revenue`
- Behavior: Gross price snapshots grouped by whether assisting agent is NULL. Pie chart and accessible table for last month/year.

### S10. Top destinations

- Route: `GET /reports`
- Authorization: Staff session
- Queries: `destinations`
- Behavior: Top three city destinations by completed passenger journey count in last 3 months/year.

### S11. Grant permissions

- Route: `POST /staff/manage action=grant`
- Authorization: Staff + Admin; CSRF
- Queries: `same_airline_staff, permission_exists, grant`
- Behavior: Target must work for the current airline; permission allowlist Admin/Operator. Existing grants are idempotent.

### S12. Add agent

- Route: `POST /staff/manage action=agent`
- Authorization: Staff + Admin; CSRF
- Queries: `existing_agent, assigned_agent, assign_agent`
- Behavior: Agent must exist; authenticated staff airline controls target assignment. Existing assignment is idempotent.

### S13. Staff logout

- Route: `POST /logout`
- Authorization: CSRF
- Queries: `end_session`
- Behavior: Same session invalidation component.

## Named business SQL catalog

### search

Public upcoming flights; source/destination match city OR airport; optional departure day.

```sql
SELECT f.*, d.city AS source_city, a.city AS destination_city, p.seats,
 (SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS sold
FROM flight f JOIN airport d ON d.name=f.departure_airport
JOIN airport a ON a.name=f.arrival_airport
JOIN airplane p ON p.airline_name=f.airline_name AND p.id=f.airplane_id
WHERE f.departure_time>:now AND f.status IN ('upcoming','delayed')
AND (:source='' OR LOWER(d.name)=LOWER(:source) OR LOWER(d.city)=LOWER(:source))
AND (:destination='' OR LOWER(a.name)=LOWER(:destination) OR LOWER(a.city)=LOWER(:destination))
AND (:start='' OR (f.departure_time>=:start AND f.departure_time<:end))
ORDER BY f.departure_time, f.airline_name, f.flight_num;
```

### status

Public flight status by flight number and arrival or departure day.

```sql
SELECT * FROM flight WHERE flight_num=:number
AND (:airline='' OR airline_name=:airline)
AND ((departure_time>=:start AND departure_time<:end) OR
     (arrival_time>=:start AND arrival_time<:end))
ORDER BY departure_time;
```

### my_tickets

Customer owns tickets; agent sees only tickets sold by that agent. Upcoming is default.

```sql
SELECT t.*, f.departure_airport, f.arrival_airport, f.departure_time, f.arrival_time, f.status,
s.paid_price, s.purchased_at
FROM ticket t JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE ((:role='customer' AND t.customer_email=:identity) OR
       (:role='agent' AND t.booking_agent_email=:identity))
AND (:view='all' OR (:view='upcoming' AND f.departure_time>:now) OR
     (:view='past' AND f.arrival_time<=:now))
AND (:start='' OR (f.departure_time>=:start AND f.departure_time<:end))
AND (:source='' OR f.departure_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(:source) OR LOWER(city)=LOWER(:source)))
AND (:destination='' OR f.arrival_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(:destination) OR LOWER(city)=LOWER(:destination)))
ORDER BY f.departure_time;
```

### staff_flights

Staff flights always restricted to their own airline; default next 30 days.

```sql
SELECT * FROM flight WHERE airline_name=:airline AND departure_time>=:start AND departure_time<:end
AND (:source='' OR departure_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(:source) OR LOWER(city)=LOWER(:source)))
AND (:destination='' OR arrival_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(:destination) OR LOWER(city)=LOWER(:destination)))
ORDER BY departure_time;
```

### passengers

Passenger manifest restricted to the staff airline and selected flight.

```sql
SELECT t.ticket_id,c.email,c.name,c.phone_number,t.booking_agent_email
FROM ticket t JOIN customer c ON c.email=t.customer_email
WHERE t.airline_name=:airline AND t.flight_num=:number ORDER BY c.name,t.ticket_id;
```

### sales

Scoped sales in a half-open purchase date range, used for spending, commission, and airline reports.

```sql
SELECT t.ticket_id,t.customer_email,t.booking_agent_email,t.airline_name,t.flight_num,
s.paid_price,s.commission,s.purchased_at
FROM ticket t JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE s.purchased_at>=:start AND s.purchased_at<:end
AND ((:role='customer' AND t.customer_email=:identity) OR
(:role='agent' AND t.booking_agent_email=:identity) OR (:role='staff' AND t.airline_name=:airline))
ORDER BY s.purchased_at;
```

### top_customers_count

Agent top five customers by ticket count in the last six calendar months.

```sql
SELECT c.email,c.name,COUNT(*) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id JOIN customer c ON c.email=t.customer_email
WHERE t.booking_agent_email=:identity AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5;
```

### top_customers_commission

Agent top five customers by commission in the last year.

```sql
SELECT c.email,c.name,SUM(s.commission) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id JOIN customer c ON c.email=t.customer_email
WHERE t.booking_agent_email=:identity AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5;
```

### top_agents_count

Staff top five agents by sales for this airline over the selected month/year.

```sql
SELECT t.booking_agent_email AS name,COUNT(*) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE t.airline_name=:airline AND t.booking_agent_email IS NOT NULL
AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY t.booking_agent_email ORDER BY value DESC,name LIMIT 5;
```

### top_agents_commission

Staff top five agents by commission from this airline in the last year.

```sql
SELECT t.booking_agent_email AS name,SUM(s.commission) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE t.airline_name=:airline AND t.booking_agent_email IS NOT NULL
AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY t.booking_agent_email ORDER BY value DESC,name LIMIT 5;
```

### frequent_customers

Most frequent customer(s), measured by completed flights taken on this airline in the past year. UI retains ties.

```sql
SELECT c.email,c.name,COUNT(*) AS value FROM ticket t
JOIN customer c ON c.email=t.customer_email
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=:airline AND f.arrival_time>=:start AND f.arrival_time<:end
AND f.status='completed' GROUP BY c.email,c.name ORDER BY value DESC,c.email;
```

### customer_history

Flights a named customer has taken, only on the staff airline.

```sql
SELECT f.*,t.ticket_id FROM ticket t JOIN flight f
ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=:airline AND t.customer_email=:customer AND f.arrival_time<=:now
AND f.status='completed' ORDER BY f.departure_time DESC;
```

### destinations

Top three destination cities by completed passenger journeys in the last three months/year.

```sql
SELECT a.city AS name,COUNT(*) AS value FROM ticket t JOIN flight f
ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
JOIN airport a ON a.name=f.arrival_airport
WHERE t.airline_name=:airline AND f.arrival_time>=:start AND f.arrival_time<:end
AND f.status='completed' GROUP BY a.city ORDER BY value DESC,a.city LIMIT 3;
```

### revenue

Direct versus agent-assisted gross ticket revenue, scoped to the staff airline and purchase dates.

```sql
SELECT CASE WHEN t.booking_agent_email IS NULL THEN 'Direct' ELSE 'Indirect' END AS name,
SUM(s.paid_price) AS value FROM ticket t JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE t.airline_name=:airline AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY CASE WHEN t.booking_agent_email IS NULL THEN 'Direct' ELSE 'Indirect' END;
```

### purchase_flight

Purchase checks: lock selected flight to serialize seat inventory checks.

```sql
SELECT f.*,p.seats FROM flight f JOIN airplane p ON p.airline_name=f.airline_name AND p.id=f.airplane_id
WHERE f.airline_name=:airline AND f.flight_num=:number;
```

### sold

Count sold tickets under the purchase flight lock; reject capacity overflow.

```sql
SELECT COUNT(*) AS n FROM ticket WHERE airline_name=:airline AND flight_num=:number;
```

### agent_authorized

Check agent has been assigned to the selected airline by an Admin.

```sql
SELECT * FROM agent_works_for WHERE booking_agent_email=:identity AND airline_name=:airline;
```

### insert_ticket

Insert ticket ownership and nullable assisting agent in one booking transaction.

```sql
INSERT INTO ticket(ticket_id,airline_name,flight_num,customer_email,booking_agent_email)
VALUES (:ticket,:airline,:number,:customer,:agent);
```

### insert_sale

Persist sale date, price snapshot, fixed 10% commission in the same transaction.

```sql
INSERT INTO ticket_sale(ticket_id,purchased_at,paid_price,commission)
VALUES (:ticket,:now,:price,:commission);
```

### insert_flight

Admin-only create. Airline is taken from authenticated database staff record.

```sql
INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)
VALUES (:airline,:number,:source,:departure,:destination,:arrival,:price,'upcoming',:plane);
```

### change_status

Operator-only update scoped to authenticated staff airline.

```sql
UPDATE flight SET status=:status WHERE airline_name=:airline AND flight_num=:number;
```

### insert_plane

Admin-only insert into the authenticated staff airline.

```sql
INSERT INTO airplane(airline_name,id,seats) VALUES (:airline,:id,:seats);
```

### insert_airport

Admin adds a globally named airport, consistent with v1 airport key.

```sql
INSERT INTO airport(name,city) VALUES (:name,:city);
```

### airport_link

Admin associates new/existing airport with their own airline.

```sql
INSERT INTO airline_airport(airline_name,airport_name) VALUES (:airline,:name);
```

### grant

Admin permission grant, after same-airline target check.

```sql
INSERT INTO staff_permission(username,permission) VALUES (:username,:permission);
```

### assign_agent

Admin associates an existing agent with their own airline.

```sql
INSERT INTO agent_works_for(booking_agent_email,airline_name) VALUES (:email,:airline);
```

## Authentication and supporting SQL

Registration column order follows a validated dictionary in code; the equivalent expanded statements below list all actual fields. Auth table and key names are selected from the fixed ROLES allowlist, never arbitrary text. Successful login upgrades a legacy MD5 hash by updating that role table.

### login_customer

Lookup customer; identity comes from posted email. Password checked in Python.

```sql
SELECT * FROM customer WHERE email=:identity;
```

### login_agent

Lookup agent by email; password and booking_agent_ID checked in Python.

```sql
SELECT * FROM booking_agent WHERE email=:identity;
```

### login_staff

Lookup staff by username; no Person table is introduced because v1 has separate roles.

```sql
SELECT * FROM airline_staff WHERE username=:identity;
```

### register_customer

Password is a salted scrypt hash; fields validated on server.

```sql
INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_country,date_of_birth,passport_expiration)
VALUES(:email,:name,:password,:building_number,:street,:city,:state,:phone_number,:passport_number,:passport_country,:date_of_birth,:passport_expiration);
```

### register_agent

Register with no airline assignment.

```sql
INSERT INTO booking_agent(password,email,booking_agent_ID) VALUES(:password,:email,:booking_agent_ID);
```

### register_staff

Register with no permission rows.

```sql
INSERT INTO airline_staff(password,username,first_name,last_name,date_of_birth,airline_name) VALUES(:password,:username,:first_name,:last_name,:date_of_birth,:airline_name);
```

### start_session

After credential verification, store random server session with UTC expiry.

```sql
INSERT INTO app_session(token,role,identity,expires_at) VALUES(:token,:role,:identity,:expiry);
```

### authenticate_session

Every request rechecks expiry and reloads the user from the relevant role table.

```sql
SELECT * FROM app_session WHERE token=:token AND expires_at>:now;
```

### permissions

Every staff request reads current grants from database, not request/cookie fields.

```sql
SELECT permission FROM staff_permission WHERE username=:u;
```

### end_session

Logout and login rotation invalidate the old random token.

```sql
DELETE FROM app_session WHERE token=:token;
```

### counter

Within one purchase transaction, lock first, allocate ID then advance. Append FOR UPDATE on MySQL to the SELECT.

```sql
SELECT next_ticket FROM app_lock WHERE id=1;
UPDATE app_lock SET next_ticket=:n WHERE id=1;
```

### existing_customer

Validate agent customer exists.

```sql
SELECT email FROM customer WHERE email=:c;
```

### owns_flight

Staff airline comes from authenticated staff row. Append FOR UPDATE for a status mutation.

```sql
SELECT flight_num FROM flight WHERE airline_name=:airline AND flight_num=:number;
```

### owns_plane

Create only with an airplane owned by the current airline.

```sql
SELECT id FROM airplane WHERE airline_name=:airline AND id=:plane;
```

### own_planes

Admin confirmation shows all owned airplanes.

```sql
SELECT * FROM airplane WHERE airline_name=:airline ORDER BY id;
```

### airport_exists

Prevent same global name with conflicting city.

```sql
SELECT * FROM airport WHERE name=:name;
```

### own_airports

Confirm airline associations.

```sql
SELECT airport_name FROM airline_airport WHERE airline_name=:airline ORDER BY airport_name;
```

### same_airline_staff

A forged cross-airline target is denied.

```sql
SELECT username FROM airline_staff WHERE username=:username AND airline_name=:airline;
```

### permission_exists

Avoid duplicate grants.

```sql
SELECT username FROM staff_permission WHERE username=:username AND permission=:permission;
```

### existing_agent

Only registered agents may be assigned.

```sql
SELECT email FROM booking_agent WHERE email=:email;
```

### assigned_agent

Check duplicate own-airline assignment.

```sql
SELECT * FROM agent_works_for WHERE booking_agent_email=:email AND airline_name=:airline;
```

### all_airlines

Populate public staff registration airline selector; never creates an airline.

```sql
SELECT name FROM airline ORDER BY name;
```

### all_airports

Populate global airport selector for new flights.

```sql
SELECT * FROM airport ORDER BY name;
```

### own_staff

Admin grant selector only lists own-airline colleagues.

```sql
SELECT username FROM airline_staff WHERE airline_name=:airline ORDER BY username;
```

### own_agents

Admin shows own-airline agents.

```sql
SELECT booking_agent_email FROM agent_works_for WHERE airline_name=:airline ORDER BY booking_agent_email;
```

### own_permissions

Admin permission confirmation scoped by join to own airline.

```sql
SELECT p.username,p.permission FROM staff_permission p JOIN airline_staff s ON p.username=s.username WHERE s.airline_name=:airline ORDER BY p.username,p.permission;
```

### password_upgrade

Executed after successful legacy MD5 verification; table/key selected from a fixed server allowlist.

```sql
UPDATE customer SET password=:password WHERE email=:identity;
-- For agent: UPDATE booking_agent ... WHERE email=:identity
-- For staff: UPDATE airline_staff ... WHERE username=:identity;
```

## Import and initialization operations

`init-db` executes the chosen complete schema file on an empty database, including indexes and the initial app_lock row. `seed-demo` inserts fictional airline, airport, customer, agent, staff, permission, assignment, flight, ticket and sale records in one transaction. Demo records are fixtures, not reservation use cases.

`import-sales` locks app_lock, validates each existing ticket and absence of sale metadata, inserts factual sales and advances the counter to at least MAX(ticket_id)+1. `check-db` checks that all tickets have metadata and the counter is ahead of imported keys. These are controlled database-maintenance commands, not public endpoints.

```sql
SELECT COUNT(*) AS n FROM ticket t LEFT JOIN ticket_sale s ON s.ticket_id=t.ticket_id WHERE s.ticket_id IS NULL;
SELECT COALESCE(MAX(ticket_id),0) AS n FROM ticket;
SELECT next_ticket FROM app_lock WHERE id=1;
SELECT * FROM ticket WHERE ticket_id=:t;
SELECT ticket_id FROM ticket_sale WHERE ticket_id=:t;
INSERT INTO ticket_sale VALUES(:t,:d,:p,:c);
UPDATE app_lock SET next_ticket=:n WHERE id=1;
```

The SQL files are the authoritative executable DDL for this current build. Base table provenance remains qualified as stated in SCHEMA.md. No professor Part 2 DDL comparison has been claimed.