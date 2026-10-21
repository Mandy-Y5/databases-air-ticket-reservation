"""Static parameterized SQL mapped from the professor Part 1 v1 ER diagram."""
Q={}
NOTES={}
def define(name,note,sql):Q[name]=sql.strip();NOTES[name]=note

define('airlines','Staff registration airline selector.',
    'SELECT name AS airline_name FROM airline ORDER BY name')

define('airports','Public airport options and staff flight forms.',
    'SELECT name AS airport_name,city AS airport_city FROM airport ORDER BY city,name')

define('customer_user','Load a customer by email.',
    'SELECT * FROM customer WHERE email=%(identity)s')

define('agent_user','Teacher v1: email is the agent key; booking_agent_ID is an additional login credential.',
    'SELECT email,password,booking_agent_ID AS booking_agent_id FROM booking_agent WHERE email=%(identity)s')

define('staff_user','Load staff by their unique username (not required to be an email).',
    'SELECT * FROM airline_staff WHERE username=%(identity)s')

define('permissions','Read live staff permissions on every protected request.',
    'SELECT permission AS permission_type FROM staff_permission WHERE username=%(identity)s')

define('register_customer','Customer registration, hash computed with hashlib.md5.',
    'INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_expiration,passport_country,date_of_birth)\nVALUES(%(email)s,%(name)s,%(password)s,%(building_number)s,%(street)s,%(city)s,%(state)s,%(phone_number)s,%(passport_number)s,%(passport_expiration)s,%(passport_country)s,%(date_of_birth)s)')

define('register_agent','Register an email-keyed agent, without an added global UNIQUE constraint on the descriptive ID.',
    'INSERT INTO booking_agent(email,password,booking_agent_ID) VALUES(%(email)s,%(password)s,%(booking_agent_id)s)')

define('register_staff','New staff has no permission rows.',
    'INSERT INTO airline_staff(username,password,first_name,last_name,date_of_birth,airline_name)\nVALUES(%(username)s,%(password)s,%(first_name)s,%(last_name)s,%(date_of_birth)s,%(airline)s)')

define('search','Public future flight search, city OR airport, optional date, with live seat inventory.',
    "SELECT f.*,d.city AS source_city,a.city AS destination_city,ap.seats,\nTIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,\nap.seats-(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining\nFROM flight f JOIN airport d ON d.name=f.departure_airport\nJOIN airport a ON a.name=f.arrival_airport\nJOIN airplane ap ON ap.airline_name=f.airline_name AND ap.id=f.airplane_id\nWHERE f.departure_time>%(now)s AND LOWER(f.status) IN ('upcoming','delayed')\nAND (%(source)s='' OR LOWER(d.name)=LOWER(%(source)s) OR LOWER(d.city)=LOWER(%(source)s))\nAND (%(destination)s='' OR LOWER(a.name)=LOWER(%(destination)s) OR LOWER(a.city)=LOWER(%(destination)s))\nAND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))\nORDER BY f.departure_time,f.airline_name,f.flight_num")

define('status','Teacher Part 1 airline/flight lookup; optional date also supports the Part 3 arrival/departure-day lookup.',
    "SELECT f.*,d.city AS source_city,a.city AS destination_city,\nTIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes\nFROM flight f JOIN airport d ON d.name=f.departure_airport JOIN airport a ON a.name=f.arrival_airport\nWHERE f.flight_num=%(number)s AND (%(airline)s='' OR f.airline_name=%(airline)s)\nAND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s) OR (f.arrival_time>=%(start)s AND f.arrival_time<%(end)s))\nORDER BY f.departure_time")

define('tickets','Owned customer tickets or tickets purchased by the authenticated agent, with filters.',
    "SELECT t.ticket_id,t.airline_name,t.flight_num,t.customer_email,c.name AS customer_name,p.purchase_date,\nf.departure_airport,f.arrival_airport,f.departure_time,f.arrival_time,f.status,f.price,\nCASE WHEN t.booking_agent_email IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission\nFROM ticket t JOIN ticket_purchase p ON p.ticket_id=t.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nJOIN customer c ON c.email=t.customer_email\nWHERE ((%(role)s='customer' AND t.customer_email=%(identity)s) OR (%(role)s='agent' AND t.booking_agent_email=%(identity)s))\nAND (%(view)s='all' OR (%(view)s='upcoming' AND f.departure_time>%(now)s) OR (%(view)s='past' AND f.departure_time<=%(now)s))\nAND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))\nAND (%(source)s='' OR f.departure_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(%(source)s) OR LOWER(city)=LOWER(%(source)s)))\nAND (%(destination)s='' OR f.arrival_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(%(destination)s) OR LOWER(city)=LOWER(%(destination)s)))\nORDER BY f.departure_time,t.ticket_id")

define('flight','Purchase review for a selected composite flight key.',
    'SELECT f.*,a.seats,a.seats-(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining,\nTIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,\nd.city AS source_city,r.city AS destination_city\nFROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.id=f.airplane_id\nJOIN airport d ON d.name=f.departure_airport JOIN airport r ON r.name=f.arrival_airport\nWHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s')

define('lock_flight','First SQL in booking transaction: serialize inventory on selected flight and owned airplane.',
    'SELECT f.*,a.seats FROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.id=f.airplane_id\nWHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s FOR UPDATE')

define('count_sold','Recheck inventory after the flight lock is held.',
    'SELECT COUNT(*) AS sold FROM ticket WHERE airline_name=%(airline)s AND flight_num=%(number)s')

define('agent_assignment','Check agent may book the selected airline.',
    'SELECT booking_agent_email FROM agent_works_for WHERE booking_agent_email=%(identity)s AND airline_name=%(airline)s')

define('insert_ticket','Teacher v1 purchases/assist_by/for mapping: customer and optional assisting agent email belong to ticket.',
    'INSERT INTO ticket(airline_name,flight_num,customer_email,booking_agent_email)\nVALUES(%(airline)s,%(number)s,%(customer)s,%(agent_email)s)')

define('insert_purchase','Part 3 date-only extension, written atomically with the owned ticket.',
    'INSERT INTO ticket_purchase(ticket_id,purchase_date) VALUES(%(ticket_id)s,%(purchase_date)s)')

define('sales','Shared scoped sales data for spending, commissions and staff reports.',
    "SELECT p.ticket_id,t.customer_email,t.booking_agent_email,b.booking_agent_ID AS booking_agent_id,p.purchase_date,t.airline_name,t.flight_num,f.price,\nCASE WHEN t.booking_agent_email IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission\nFROM ticket_purchase p JOIN ticket t ON t.ticket_id=p.ticket_id\nLEFT JOIN booking_agent b ON b.email=t.booking_agent_email\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nAND ((%(role)s='customer' AND t.customer_email=%(identity)s) OR (%(role)s='agent' AND t.booking_agent_email=%(identity)s) OR (%(role)s='staff' AND t.airline_name=%(airline)s))\nORDER BY p.purchase_date,p.ticket_id")

define('top_customers_tickets','Agent top 5 customers by purchase count in past six months.',
    'SELECT c.email,c.name,COUNT(*) AS value FROM ticket t JOIN ticket_purchase p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=t.customer_email\nWHERE t.booking_agent_email=%(identity)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5')

define('top_customers_commission','Agent top 5 customers by commission in past year.',
    'SELECT c.email,c.name,SUM(ROUND(f.price*0.10,2)) AS value FROM ticket t\nJOIN ticket_purchase p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=t.customer_email\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE t.booking_agent_email=%(identity)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5')

define('staff_flights','Staff own-airline schedule with date/route and past/current/future filters.',
    "SELECT f.*,ap.seats,(SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS sold\nFROM flight f JOIN airplane ap ON ap.airline_name=f.airline_name AND ap.id=f.airplane_id\nWHERE f.airline_name=%(airline)s AND f.departure_time>=%(start)s AND f.departure_time<%(end)s\nAND (%(view)s='all' OR (%(view)s='upcoming' AND f.departure_time>%(now)s) OR (%(view)s='past' AND f.arrival_time<%(now)s) OR (%(view)s='current' AND f.departure_time<=%(now)s AND f.arrival_time>=%(now)s))\nAND (%(source)s='' OR f.departure_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(%(source)s) OR LOWER(city)=LOWER(%(source)s)))\nAND (%(destination)s='' OR f.arrival_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(%(destination)s) OR LOWER(city)=LOWER(%(destination)s)))\nORDER BY f.departure_time,f.flight_num")

define('own_flight','Verify staff can address a flight only in their airline.',
    'SELECT * FROM flight WHERE airline_name=%(airline)s AND flight_num=%(number)s')

define('passengers','Own-airline flight manifest, including booked customer identity and assisting agent.',
    'SELECT t.ticket_id,c.name,c.email,c.phone_number,p.purchase_date,b.email AS agent_email\nFROM ticket t JOIN ticket_purchase p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=t.customer_email\nLEFT JOIN booking_agent b ON b.email=t.booking_agent_email\nWHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s ORDER BY c.name,t.ticket_id')

define('planes','Own fleet for create-flight selection and airplane confirmation.',
    'SELECT airline_name,id AS airplane_id,seats FROM airplane WHERE airline_name=%(airline)s ORDER BY id')

define('own_plane','Reject cross-airline plane injection.',
    'SELECT airline_name,id AS airplane_id,seats FROM airplane WHERE airline_name=%(airline)s AND id=%(plane)s')

define('create_flight','Admin creates a flight in their authenticated airline.',
    'INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)\nVALUES(%(airline)s,%(number)s,%(source)s,%(departure)s,%(destination)s,%(arrival)s,%(price)s,%(status)s,%(plane)s)')

define('status_update','Operator status mutation restricted to own airline.',
    'UPDATE flight SET status=%(status)s WHERE airline_name=%(airline)s AND flight_num=%(number)s')

define('add_plane','Admin adds own-airline airplane.',
    'INSERT INTO airplane(airline_name,id,seats) VALUES(%(airline)s,%(plane)s,%(seats)s)')

define('add_airport','Admin adds an airport (global entity under the required schema).',
    'INSERT INTO airport(name,city) VALUES(%(name)s,%(city)s)')

define('airport','Validate a referenced airport.',
    'SELECT name AS airport_name,city AS airport_city FROM airport WHERE name=%(airport)s')

define('top_agents_tickets','Own-airline top 5 agents by purchase count in rolling month or year.',
    'SELECT b.email AS name,COUNT(*) AS value FROM ticket_purchase p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN booking_agent b ON b.email=t.booking_agent_email\nWHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY b.email ORDER BY value DESC,b.email LIMIT 5')

define('top_agents_commission','Own-airline top 5 agents by 10% commission in past year.',
    'SELECT b.email AS name,SUM(ROUND(f.price*0.10,2)) AS value FROM ticket_purchase p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN booking_agent b ON b.email=t.booking_agent_email\nWHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY b.email ORDER BY value DESC,b.email LIMIT 5')

define('frequent','Completed-flight frequency in own airline during past year; UI retains first-place ties.',
    "SELECT c.email,c.name,COUNT(*) AS value FROM ticket_purchase p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN customer c ON c.email=t.customer_email\nWHERE t.airline_name=%(airline)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s\nGROUP BY c.email,c.name ORDER BY value DESC,c.email")

define('customer_history','Completed journeys for the selected customer, only on staff airline.',
    "SELECT f.flight_num,f.departure_airport,f.departure_time,f.arrival_airport,f.arrival_time,f.status,t.ticket_id\nFROM ticket_purchase p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE t.airline_name=%(airline)s AND t.customer_email=%(customer)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time<=%(now)s\nORDER BY f.departure_time DESC")

define('revenue','Own-airline direct vs agent gross revenue in rolling month/year.',
    "SELECT CASE WHEN t.booking_agent_email IS NULL THEN 'Direct' ELSE 'Agent-assisted' END AS name,SUM(f.price) AS value\nFROM ticket_purchase p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY CASE WHEN t.booking_agent_email IS NULL THEN 'Direct' ELSE 'Agent-assisted' END")

define('destinations','Top three completed passenger journey destination cities in last 3/12 months.',
    "SELECT a.city AS name,COUNT(*) AS value FROM ticket_purchase p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN airport a ON a.name=f.arrival_airport\nWHERE t.airline_name=%(airline)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s\nGROUP BY a.city ORDER BY value DESC,a.city LIMIT 3")

define('colleagues','Staff permission management only lists same-airline staff.',
    'SELECT username,first_name,last_name FROM airline_staff WHERE airline_name=%(airline)s ORDER BY username')

define('same_airline_staff','Verify permission target belongs to own airline.',
    'SELECT username FROM airline_staff WHERE username=%(target)s AND airline_name=%(airline)s')

define('grants','Own-airline permission overview.',
    'SELECT p.username,p.permission AS permission_type FROM staff_permission p JOIN airline_staff s ON s.username=p.username\nWHERE s.airline_name=%(airline)s ORDER BY p.username,p.permission')

define('grant','Grant a permission without deleting existing grants.',
    'INSERT IGNORE INTO staff_permission(username,permission) VALUES(%(target)s,%(permission)s)')

define('assign_agent','Allow an existing agent to work for own airline.',
    'INSERT IGNORE INTO agent_works_for(booking_agent_email,airline_name) VALUES(%(email)s,%(airline)s)')

define('assigned_agents','Own-airline assignment overview.',
    'SELECT b.email,b.booking_agent_ID AS booking_agent_id FROM agent_works_for w JOIN booking_agent b ON b.email=w.booking_agent_email\nWHERE w.airline_name=%(airline)s ORDER BY b.email')

define('status_counts','Teacher Part 1 staff query: counts of delayed/on-time and other flight statuses in own airline.',
    'SELECT status AS name,COUNT(*) AS value FROM flight\nWHERE airline_name=%(airline)s AND departure_time>=%(start)s AND departure_time<%(end)s\nGROUP BY status ORDER BY status')
