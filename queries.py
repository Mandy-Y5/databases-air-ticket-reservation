"""Complete executable SQL catalog. SQL text never contains request interpolation."""
Q={}
NOTES={}
def define(name,note,sql):Q[name]=sql.strip();NOTES[name]=note

define('airlines','Staff registration airline selector.','SELECT airline_name FROM airline ORDER BY airline_name')
define('airports','Public airport options and staff flight forms.','SELECT * FROM airport ORDER BY airport_city,airport_name')
define('customer_user','Load a customer by email.','SELECT * FROM customer WHERE email=%(identity)s')
define('agent_user','Load an agent by email, including agent ID.','SELECT * FROM booking_agent WHERE email=%(identity)s')
define('staff_user','Load staff by email and their database airline.','SELECT * FROM airline_staff WHERE username=%(identity)s')
define('permissions','Read live staff permissions on every protected request.','SELECT permission_type FROM permission WHERE username=%(identity)s')
define('register_customer','Customer registration, hash computed with hashlib.md5.', '''
INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_expiration,passport_country,date_of_birth)
VALUES(%(email)s,%(name)s,%(password)s,%(building_number)s,%(street)s,%(city)s,%(state)s,%(phone_number)s,%(passport_number)s,%(passport_expiration)s,%(passport_country)s,%(date_of_birth)s)''')
define('register_agent','New agent has no airline assignment.','INSERT INTO booking_agent(email,password,booking_agent_id) VALUES(%(email)s,%(password)s,%(booking_agent_id)s)')
define('register_staff','New staff has no permission rows.', '''INSERT INTO airline_staff(username,password,first_name,last_name,date_of_birth,airline_name)
VALUES(%(email)s,%(password)s,%(first_name)s,%(last_name)s,%(date_of_birth)s,%(airline)s)''')
define('search','Public future flight search, city OR airport, optional date, with live seat inventory.', '''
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
ORDER BY f.departure_time,f.airline_name,f.flight_num''')
define('status','Public lookup matches arrival OR departure day; optional airline.', '''
SELECT f.*,d.airport_city AS source_city,a.airport_city AS destination_city,
TIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes
FROM flight f JOIN airport d ON d.airport_name=f.departure_airport JOIN airport a ON a.airport_name=f.arrival_airport
WHERE f.flight_num=%(number)s AND (%(airline)s='' OR f.airline_name=%(airline)s)
AND ((f.departure_time>=%(start)s AND f.departure_time<%(end)s) OR (f.arrival_time>=%(start)s AND f.arrival_time<%(end)s))
ORDER BY f.departure_time''')
define('tickets','Owned customer tickets or tickets purchased by the authenticated agent, with filters.', '''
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
ORDER BY f.departure_time,t.ticket_id''')
define('flight','Purchase review for a selected composite flight key.', '''
SELECT f.*,a.seats,a.seats-(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining,
TIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,
d.airport_city AS source_city,r.airport_city AS destination_city
FROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
JOIN airport d ON d.airport_name=f.departure_airport JOIN airport r ON r.airport_name=f.arrival_airport
WHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s''')
define('lock_flight','First SQL in booking transaction: serialize inventory on selected flight and owned airplane.', '''
SELECT f.*,a.seats FROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
WHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s FOR UPDATE''')
define('count_sold','Recheck inventory after the flight lock is held.','SELECT COUNT(*) AS sold FROM ticket WHERE airline_name=%(airline)s AND flight_num=%(number)s')
define('agent_assignment','Check agent may book the selected airline.','SELECT email FROM booking_agent_work_for WHERE email=%(identity)s AND airline_name=%(airline)s')
define('insert_ticket','Allocate ticket ID using MySQL AUTO_INCREMENT.','INSERT INTO ticket(airline_name,flight_num) VALUES(%(airline)s,%(number)s)')
define('insert_purchase','Record ownership/agent/date atomically with ticket.','INSERT INTO purchases(ticket_id,customer_email,booking_agent_id,purchase_date) VALUES(%(ticket_id)s,%(customer)s,%(agent_id)s,%(purchase_date)s)')
define('sales','Shared scoped sales data for spending, commissions and staff reports.', '''
SELECT p.ticket_id,p.customer_email,p.booking_agent_id,p.purchase_date,t.airline_name,t.flight_num,f.price,
CASE WHEN p.booking_agent_id IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
AND ((%(role)s='customer' AND p.customer_email=%(identity)s) OR (%(role)s='agent' AND p.booking_agent_id=%(agent_id)s) OR (%(role)s='staff' AND t.airline_name=%(airline)s))
ORDER BY p.purchase_date,p.ticket_id''')
define('top_customers_tickets','Agent top 5 customers by purchase count in past six months.', '''
SELECT c.email,c.name,COUNT(*) AS value FROM purchases p JOIN customer c ON c.email=p.customer_email
WHERE p.booking_agent_id=%(agent_id)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5''')
define('top_customers_commission','Agent top 5 customers by commission in past year.', '''
SELECT c.email,c.name,SUM(ROUND(f.price*0.10,2)) AS value FROM purchases p JOIN customer c ON c.email=p.customer_email
JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.booking_agent_id=%(agent_id)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5''')
define('staff_flights','Staff own-airline schedule with date/route and past/current/future filters.', '''
SELECT f.*,ap.seats,(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS sold
FROM flight f JOIN airplane ap ON ap.airline_name=f.airline_name AND ap.airplane_id=f.airplane_id
WHERE f.airline_name=%(airline)s AND f.departure_time>=%(start)s AND f.departure_time<%(end)s
AND (%(view)s='all' OR (%(view)s='upcoming' AND f.departure_time>%(now)s) OR (%(view)s='past' AND f.arrival_time<%(now)s) OR (%(view)s='current' AND f.departure_time<=%(now)s AND f.arrival_time>=%(now)s))
AND (%(source)s='' OR f.departure_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(source)s) OR LOWER(airport_city)=LOWER(%(source)s)))
AND (%(destination)s='' OR f.arrival_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(destination)s) OR LOWER(airport_city)=LOWER(%(destination)s)))
ORDER BY f.departure_time,f.flight_num''')
define('own_flight','Verify staff can address a flight only in their airline.','SELECT * FROM flight WHERE airline_name=%(airline)s AND flight_num=%(number)s')
define('passengers','Own-airline flight manifest, including booked customer identity and assisting agent.', '''
SELECT t.ticket_id,c.name,c.email,c.phone_number,p.purchase_date,b.email AS agent_email
FROM ticket t JOIN purchases p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email
LEFT JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id
WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s ORDER BY c.name,t.ticket_id''')
define('planes','Own fleet for create-flight selection and airplane confirmation.','SELECT * FROM airplane WHERE airline_name=%(airline)s ORDER BY airplane_id')
define('own_plane','Reject cross-airline plane injection.','SELECT * FROM airplane WHERE airline_name=%(airline)s AND airplane_id=%(plane)s')
define('create_flight','Admin creates a flight in their authenticated airline.', '''
INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)
VALUES(%(airline)s,%(number)s,%(source)s,%(departure)s,%(destination)s,%(arrival)s,%(price)s,%(status)s,%(plane)s)''')
define('status_update','Operator status mutation restricted to own airline.','UPDATE flight SET status=%(status)s WHERE airline_name=%(airline)s AND flight_num=%(number)s')
define('add_plane','Admin adds own-airline airplane.','INSERT INTO airplane(airline_name,airplane_id,seats) VALUES(%(airline)s,%(plane)s,%(seats)s)')
define('add_airport','Admin adds an airport (global entity under the required schema).','INSERT INTO airport(airport_name,airport_city) VALUES(%(name)s,%(city)s)')
define('airport','Validate a referenced airport.','SELECT * FROM airport WHERE airport_name=%(airport)s')
define('top_agents_tickets','Own-airline top 5 agents by purchase count in rolling month or year.', '''
SELECT b.email AS name,COUNT(*) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY b.email ORDER BY value DESC,b.email LIMIT 5''')
define('top_agents_commission','Own-airline top 5 agents by 10% commission in past year.', '''
SELECT b.email AS name,SUM(ROUND(f.price*0.10,2)) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY b.email ORDER BY value DESC,b.email LIMIT 5''')
define('frequent','Completed-flight frequency in own airline during past year; UI retains first-place ties.', '''
SELECT c.email,c.name,COUNT(*) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN customer c ON c.email=p.customer_email
WHERE t.airline_name=%(airline)s AND f.status='Arrived' AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s
GROUP BY c.email,c.name ORDER BY value DESC,c.email''')
define('customer_history','Completed journeys for the selected customer, only on staff airline.', '''
SELECT f.flight_num,f.departure_airport,f.departure_time,f.arrival_airport,f.arrival_time,f.status,t.ticket_id
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=%(airline)s AND p.customer_email=%(customer)s AND f.status='Arrived' AND f.arrival_time<=%(now)s
ORDER BY f.departure_time DESC''')
define('revenue','Own-airline direct vs agent gross revenue in rolling month/year.', '''
SELECT CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END AS name,SUM(f.price) AS value
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s
GROUP BY CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END''')
define('destinations','Top three completed passenger journey destination cities in last 3/12 months.', '''
SELECT a.airport_city AS name,COUNT(*) AS value FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN airport a ON a.airport_name=f.arrival_airport
WHERE t.airline_name=%(airline)s AND f.status='Arrived' AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s
GROUP BY a.airport_city ORDER BY value DESC,a.airport_city LIMIT 3''')
define('colleagues','Staff permission management only lists same-airline staff.','SELECT username,first_name,last_name FROM airline_staff WHERE airline_name=%(airline)s ORDER BY username')
define('same_airline_staff','Verify permission target belongs to own airline.','SELECT username FROM airline_staff WHERE username=%(target)s AND airline_name=%(airline)s')
define('grants','Own-airline permission overview.', '''SELECT p.username,p.permission_type FROM permission p JOIN airline_staff s ON s.username=p.username
WHERE s.airline_name=%(airline)s ORDER BY p.username,p.permission_type''')
define('grant','Grant a permission without deleting existing grants.','INSERT IGNORE INTO permission(username,permission_type) VALUES(%(target)s,%(permission)s)')
define('assign_agent','Allow an existing agent to work for own airline.','INSERT IGNORE INTO booking_agent_work_for(email,airline_name) VALUES(%(email)s,%(airline)s)')
define('assigned_agents','Own-airline assignment overview.', '''SELECT b.email,b.booking_agent_id FROM booking_agent_work_for w JOIN booking_agent b ON b.email=w.email
WHERE w.airline_name=%(airline)s ORDER BY b.email''')
