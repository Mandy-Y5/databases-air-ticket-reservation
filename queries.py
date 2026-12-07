"""Static parameterized SQL for the professor official Part 2 schema."""
# Both reservations and staff schedules use the same persisted lifecycle state.
FLIGHT_VIEW="""(%(view)s='all'
 OR (%(view)s='upcoming' AND LOWER(f.status) IN ('upcoming','delayed'))
 OR (%(view)s='current' AND LOWER(f.status)='in progress')
 OR (%(view)s='past' AND LOWER(f.status) IN ('arrived','completed'))
 OR (%(view)s='cancelled' AND LOWER(f.status)='cancelled'))"""
Q={}
NOTES={}
def define(name,note,sql):Q[name]=sql.strip();NOTES[name]=note

define('airlines','Staff registration airline selector.',
    'SELECT airline_name FROM airline ORDER BY airline_name')

define('airports','Public airport options and staff flight forms.',
    'SELECT airport_name,airport_city FROM airport ORDER BY airport_city,airport_name')

define('customer_user','Load a customer by email.',
    'SELECT * FROM customer WHERE email=%(identity)s')

define('agent_user','Email is the official primary key; booking_agent_id remains an extra credential.',
    'SELECT email,password,booking_agent_id FROM booking_agent WHERE email=%(identity)s')

define('staff_user','Load staff by their unique username (not required to be an email).',
    'SELECT * FROM airline_staff WHERE username=%(identity)s')

define('permissions','Read live staff permissions on every protected request.',
    'SELECT permission_type FROM permission WHERE username=%(identity)s')

define('register_customer','Customer registration, hash computed with hashlib.md5.',
    'INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_expiration,passport_country,date_of_birth)\nVALUES(%(email)s,%(name)s,%(password)s,%(building_number)s,%(street)s,%(city)s,%(state)s,%(phone_number)s,%(passport_number)s,%(passport_expiration)s,%(passport_country)s,%(date_of_birth)s)')

define('register_agent','Register an email-keyed agent, without an added global UNIQUE constraint on the descriptive ID.',
    'INSERT INTO booking_agent(email,password,booking_agent_id) VALUES(%(email)s,%(password)s,%(booking_agent_id)s)')

define('register_staff','New staff has no permission rows.',
    'INSERT INTO airline_staff(username,password,first_name,last_name,date_of_birth,airline_name)\nVALUES(%(username)s,%(password)s,%(first_name)s,%(last_name)s,%(date_of_birth)s,%(airline)s)')

define('search','Browse all future departures or search by both endpoints and UTC departure date.',
    "SELECT f.*,d.airport_city AS source_city,a.airport_city AS destination_city,ap.seats,\nTIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,\nap.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases sold ON sold.ticket_id=t.ticket_id WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining\nFROM flight f JOIN airport d ON d.airport_name=f.departure_airport\nJOIN airport a ON a.airport_name=f.arrival_airport\nJOIN airplane ap ON ap.airline_name=f.airline_name AND ap.airplane_id=f.airplane_id\nWHERE f.departure_time>%(now)s AND LOWER(f.status) IN ('upcoming','delayed')\nAND (%(source)s='' OR LOWER(d.airport_name)=LOWER(%(source)s) OR LOWER(d.airport_city)=LOWER(%(source)s))\nAND (%(destination)s='' OR LOWER(a.airport_name)=LOWER(%(destination)s) OR LOWER(a.airport_city)=LOWER(%(destination)s))\nAND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))\nORDER BY f.departure_time,f.airline_name,f.flight_num")

define('status','Flight number and UTC arrival or departure date are required. Airline is optional.',
    "SELECT f.*,d.airport_city AS source_city,a.airport_city AS destination_city,\nTIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes\nFROM flight f JOIN airport d ON d.airport_name=f.departure_airport JOIN airport a ON a.airport_name=f.arrival_airport\nWHERE f.flight_num=%(number)s AND (%(airline)s='' OR f.airline_name=%(airline)s)\nAND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s) OR (f.arrival_time>=%(start)s AND f.arrival_time<%(end)s))\nORDER BY f.departure_time")

define('tickets','Owned customer tickets or tickets purchased by the authenticated agent, with filters.',
    "SELECT t.ticket_id,t.airline_name,t.flight_num,p.customer_email,c.name AS customer_name,p.purchase_date,\nf.departure_airport,f.arrival_airport,f.departure_time,f.arrival_time,f.status,f.price,\nCASE WHEN p.booking_agent_id IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission\nFROM ticket t JOIN purchase_details p ON p.ticket_id=t.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nJOIN customer c ON c.email=p.customer_email\nWHERE ((%(role)s='customer' AND p.customer_email=%(identity)s) OR (%(role)s='agent' AND p.booking_agent_email=%(identity)s))\nAND " + FLIGHT_VIEW + "\nAND (%(start)s IS NULL OR (f.departure_time>=%(start)s AND f.departure_time<%(end)s))\nAND (%(source)s='' OR f.departure_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(source)s) OR LOWER(airport_city)=LOWER(%(source)s)))\nAND (%(destination)s='' OR f.arrival_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(destination)s) OR LOWER(airport_city)=LOWER(%(destination)s)))\nORDER BY f.departure_time,t.ticket_id")

define('flight','Purchase review for a selected composite flight key.',
    'SELECT f.*,a.seats,a.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases sold ON sold.ticket_id=t.ticket_id WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining,\nTIMESTAMPDIFF(MINUTE,f.departure_time,f.arrival_time) AS duration_minutes,\nd.airport_city AS source_city,r.airport_city AS destination_city\nFROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id\nJOIN airport d ON d.airport_name=f.departure_airport JOIN airport r ON r.airport_name=f.arrival_airport\nWHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s')

define('lock_flight','First SQL in booking transaction: serialize inventory on selected flight and owned airplane.',
    'SELECT f.*,a.seats FROM flight f JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id\nWHERE f.airline_name=%(airline)s AND f.flight_num=%(number)s FOR UPDATE')

define('count_sold','Recheck inventory after the flight lock is held.',
    'SELECT COUNT(DISTINCT t.ticket_id) AS sold FROM ticket t JOIN purchases p ON p.ticket_id=t.ticket_id WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s')

define('agent_assignment','Check agent may book the selected airline.',
    'SELECT email FROM booking_agent_work_for WHERE email=%(identity)s AND airline_name=%(airline)s')

define('insert_ticket','Allocate the official ticket record; customer and assisting agent belong only in purchases.',
    'INSERT INTO ticket(airline_name,flight_num) VALUES(%(airline)s,%(number)s)')

define('insert_purchase','Write the official purchases relationship with the real UTC date and numeric agent ID.',
    'INSERT INTO purchases(ticket_id,customer_email,booking_agent_id,purchase_date)\nVALUES(%(ticket_id)s,%(customer)s,%(agent_id)s,%(purchase_date)s)')

define('sales','Shared scoped sales data for spending, commissions and staff reports.',
    "SELECT p.ticket_id,p.customer_email,p.booking_agent_email,p.booking_agent_id AS booking_agent_id,p.purchase_date,t.airline_name,t.flight_num,f.price,\nCASE WHEN p.booking_agent_id IS NULL THEN 0 ELSE ROUND(f.price*0.10,2) END AS commission\nFROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id\nLEFT JOIN booking_agent b ON b.email=p.booking_agent_email\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nAND ((%(role)s='customer' AND p.customer_email=%(identity)s) OR (%(role)s='agent' AND p.booking_agent_email=%(identity)s) OR (%(role)s='staff' AND t.airline_name=%(airline)s))\nORDER BY p.purchase_date,p.ticket_id")

define('top_customers_tickets','Agent top 5 customers by purchase count in past six months.',
    'SELECT c.email,c.name,COUNT(*) AS value FROM ticket t JOIN purchase_details p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email\nWHERE p.booking_agent_email=%(identity)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5')

define('top_customers_commission','Agent top 5 customers by commission in past year.',
    'SELECT c.email,c.name,SUM(ROUND(f.price*0.10,2)) AS value FROM ticket t\nJOIN purchase_details p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE p.booking_agent_email=%(identity)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5')

define('staff_flights','Staff own-airline schedule with date/route and past/current/future filters.',
    "SELECT f.*,ap.seats,(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases sold ON sold.ticket_id=t.ticket_id WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS sold\nFROM flight f JOIN airplane ap ON ap.airline_name=f.airline_name AND ap.airplane_id=f.airplane_id\nWHERE f.airline_name=%(airline)s AND (%(start)s IS NULL OR f.departure_time>=%(start)s) AND (%(end)s IS NULL OR f.departure_time<%(end)s)\nAND " + FLIGHT_VIEW + "\nAND (%(source)s='' OR f.departure_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(source)s) OR LOWER(airport_city)=LOWER(%(source)s)))\nAND (%(destination)s='' OR f.arrival_airport IN (SELECT airport_name FROM airport WHERE LOWER(airport_name)=LOWER(%(destination)s) OR LOWER(airport_city)=LOWER(%(destination)s)))\nORDER BY f.departure_time,f.flight_num")

define('own_flight','Verify staff can address a flight only in their airline.',
    'SELECT * FROM flight WHERE airline_name=%(airline)s AND flight_num=%(number)s')

define('passengers','Own-airline flight manifest, including booked customer identity and assisting agent.',
    'SELECT t.ticket_id,c.name,c.email,c.phone_number,p.purchase_date,b.email AS agent_email\nFROM ticket t JOIN purchase_details p ON p.ticket_id=t.ticket_id JOIN customer c ON c.email=p.customer_email\nLEFT JOIN booking_agent b ON b.email=p.booking_agent_email\nWHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s ORDER BY c.name,t.ticket_id')

define('planes','Own fleet for create-flight selection and airplane confirmation.',
    'SELECT airline_name,airplane_id,seats FROM airplane WHERE airline_name=%(airline)s ORDER BY airplane_id')

define('own_plane','Reject cross-airline plane injection.',
    'SELECT airline_name,airplane_id,seats FROM airplane WHERE airline_name=%(airline)s AND airplane_id=%(plane)s')

define('create_flight','Admin creates a flight in their authenticated airline.',
    'INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)\nVALUES(%(airline)s,%(number)s,%(source)s,%(departure)s,%(destination)s,%(arrival)s,%(price)s,%(status)s,%(plane)s)')

define('status_update','Operator status mutation restricted to own airline.',
    'UPDATE flight SET status=%(status)s WHERE airline_name=%(airline)s AND flight_num=%(number)s')

define('add_plane','Admin adds own-airline airplane.',
    'INSERT INTO airplane(airline_name,airplane_id,seats) VALUES(%(airline)s,%(plane)s,%(seats)s)')

define('add_airport','Admin adds an airport (global entity under the required schema).',
    'INSERT INTO airport(airport_name,airport_city) VALUES(%(name)s,%(city)s)')

define('airport','Validate a referenced airport.',
    'SELECT airport_name,airport_city FROM airport WHERE airport_name=%(airport)s')

define('top_agents_tickets','Own-airline top 5 agents by purchase count in rolling month or year.',
    'SELECT b.email AS name,COUNT(*) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN booking_agent b ON b.email=p.booking_agent_email\nWHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY b.email ORDER BY value DESC,b.email LIMIT 5')

define('top_agents_commission','Own-airline top 5 agents by 10% commission in past year.',
    'SELECT b.email AS name,SUM(ROUND(f.price*0.10,2)) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN booking_agent b ON b.email=p.booking_agent_email\nWHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY b.email ORDER BY value DESC,b.email LIMIT 5')

define('frequent','Completed-flight frequency in own airline during past year; UI retains first-place ties.',
    "SELECT c.email,c.name,COUNT(*) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN customer c ON c.email=p.customer_email\nWHERE t.airline_name=%(airline)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s\nGROUP BY c.email,c.name ORDER BY value DESC,c.email")

define('customer_history','Completed journeys for the selected customer, only on staff airline.',
    "SELECT f.flight_num,f.departure_airport,f.departure_time,f.arrival_airport,f.arrival_time,f.status,t.ticket_id\nFROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE t.airline_name=%(airline)s AND p.customer_email=%(customer)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time<=%(now)s\nORDER BY f.departure_time DESC")

define('revenue','Own-airline direct vs agent gross revenue in rolling month/year.',
    "SELECT CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END AS name,SUM(f.price) AS value\nFROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num\nWHERE t.airline_name=%(airline)s AND p.purchase_date>=%(start)s AND p.purchase_date<%(end)s\nGROUP BY CASE WHEN p.booking_agent_id IS NULL THEN 'Direct' ELSE 'Agent-assisted' END")

define('destinations','Top three completed passenger journey destination cities in last 3/12 months.',
    "SELECT a.airport_city AS name,COUNT(*) AS value FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id\nJOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num JOIN airport a ON a.airport_name=f.arrival_airport\nWHERE t.airline_name=%(airline)s AND LOWER(f.status) IN ('arrived','completed') AND f.arrival_time>=%(start)s AND f.arrival_time<%(end)s\nGROUP BY a.airport_city ORDER BY value DESC,a.airport_city LIMIT 3")

define('colleagues','Staff permission management only lists same-airline staff.',
    'SELECT username,first_name,last_name FROM airline_staff WHERE airline_name=%(airline)s ORDER BY username')

define('same_airline_staff','Verify permission target belongs to own airline.',
    'SELECT username FROM airline_staff WHERE username=%(target)s AND airline_name=%(airline)s')

define('grants','Own-airline permission overview.',
    'SELECT p.username,p.permission_type FROM permission p JOIN airline_staff s ON s.username=p.username\nWHERE s.airline_name=%(airline)s ORDER BY p.username,p.permission_type')

define('grant','Grant a permission without deleting existing grants.',
    'INSERT IGNORE INTO permission(username,permission_type) VALUES(%(target)s,%(permission)s)')

define('assign_agent','Allow an existing agent to work for own airline.',
    'INSERT IGNORE INTO booking_agent_work_for(email,airline_name) VALUES(%(email)s,%(airline)s)')

define('assigned_agents','Own-airline assignment overview.',
    'SELECT b.email,b.booking_agent_id FROM booking_agent_work_for w JOIN booking_agent b ON b.email=w.email\nWHERE w.airline_name=%(airline)s ORDER BY b.email')

define('status_counts','Teacher Part 1 staff query: counts of delayed/on-time and other flight statuses in own airline.',
    'SELECT status AS name,COUNT(*) AS value FROM flight\nWHERE airline_name=%(airline)s AND departure_time>=%(start)s AND departure_time<%(end)s\nGROUP BY status ORDER BY status')

define('available_ticket','Reuse an unsold teacher ticket under the held flight lock before allocating another.',
    'SELECT t.ticket_id FROM ticket t LEFT JOIN purchases p ON p.ticket_id=t.ticket_id\nWHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s AND p.ticket_id IS NULL ORDER BY t.ticket_id LIMIT 1 FOR UPDATE')

define('insert_agent_identity','Persist exact agent email without changing the professor numeric-ID purchase field.',
    'INSERT INTO purchase_agent_identity(ticket_id,customer_email,agent_email)\nVALUES(%(ticket_id)s,%(customer)s,%(agent_email)s)')

define('legacy_number','Read-only lookup of a migrated alphanumeric flight identifier.',
    "SELECT airline_name,flight_num FROM legacy_flight_number WHERE legacy_flight_num=%(number)s AND (%(airline)s='' OR airline_name=%(airline)s)")


define('waitlist_position', 'Queue position for the signed-in customer.', """
    SELECT COUNT(earlier.entry_id) AS position FROM flight_waitlist mine
    JOIN flight_waitlist earlier ON earlier.airline_name=mine.airline_name
        AND earlier.flight_num=mine.flight_num AND earlier.entry_id<=mine.entry_id
    WHERE mine.airline_name=%(airline)s AND mine.flight_num=%(number)s
        AND mine.customer_email=%(identity)s GROUP BY mine.entry_id""")
define('waitlist_join', 'Keep the original place on repeat submissions.', """
    INSERT INTO flight_waitlist (airline_name,flight_num,customer_email)
    VALUES (%(airline)s,%(number)s,%(identity)s)
    ON DUPLICATE KEY UPDATE entry_id=entry_id""")
define('waitlist_leave', 'Remove only the selected customer from this queue.', """
    DELETE FROM flight_waitlist WHERE airline_name=%(airline)s
    AND flight_num=%(number)s AND customer_email=%(identity)s""")
define('already_booked', 'Check whether the traveler already has this flight.', """
    SELECT 1 FROM ticket t JOIN purchases p USING(ticket_id)
    WHERE t.airline_name=%(airline)s AND t.flight_num=%(number)s
        AND p.customer_email=%(identity)s LIMIT 1""")
define('waitlist_count', 'Staff manifest count for one flight.', """
    SELECT COUNT(*) AS n FROM flight_waitlist
    WHERE airline_name=%(airline)s AND flight_num=%(number)s""")
define('status_history', 'Status changes for one airline flight.', """
    SELECT old_status,new_status,changed_by,changed_at FROM flight_status_history
    WHERE airline_name=%(airline)s AND flight_num=%(number)s ORDER BY change_id DESC""")
define('lock_plane', 'Serialize schedule writes on the owned airplane.', """
    SELECT seats FROM airplane WHERE airline_name=%(airline)s AND airplane_id=%(plane)s FOR UPDATE""")
define('schedule_conflict', 'Find an overlapping active assignment for this airplane.', """
    SELECT flight_num FROM flight WHERE airline_name=%(airline)s AND airplane_id=%(plane)s
    AND flight_num<>%(number)s AND status<>'Cancelled' AND departure_time<%(arrival)s
    AND arrival_time>%(departure)s ORDER BY departure_time LIMIT 1""")
FARE_OPTIONS = """
    SELECT f.airline_name,f.flight_num,f.departure_time,f.arrival_time,f.price, f.price-original.price AS difference,
        a.seats-(SELECT COUNT(DISTINCT t.ticket_id) FROM ticket t JOIN purchases p USING(ticket_id)
                 WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS remaining
    FROM flight original JOIN flight f ON f.departure_airport=original.departure_airport
        AND f.arrival_airport=original.arrival_airport
    JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
    WHERE original.airline_name=%(airline)s AND original.flight_num=%(number)s
      AND (f.airline_name<>original.airline_name OR f.flight_num<>original.flight_num)
      AND f.departure_time>%(now)s AND {window}
      AND f.status IN ('Upcoming','Delayed')
      AND (%(agent)s IS NULL OR EXISTS (SELECT 1 FROM booking_agent_work_for w
          WHERE w.email=%(agent)s AND w.airline_name=f.airline_name))
    HAVING remaining>0 ORDER BY f.departure_time,f.price,f.airline_name,f.flight_num"""
define('alternatives','Available same-airport departures within 72 hours of the selected departure.',
       FARE_OPTIONS.format(window='f.departure_time>=original.departure_time\n      AND TIMESTAMPDIFF(SECOND,original.departure_time,f.departure_time)<=259200'))
define('same_time','Compare available fares at the identical UTC departure.',
       FARE_OPTIONS.format(window='f.departure_time=original.departure_time'))
define('my_waitlist', 'Show the signed-in traveler their saved waitlist entries.', """
    SELECT f.airline_name,f.flight_num,f.departure_time,f.status FROM flight_waitlist w
    JOIN flight f ON f.airline_name=w.airline_name AND f.flight_num=w.flight_num
    WHERE w.customer_email=%(identity)s ORDER BY f.departure_time DESC""")

define('connection_impact', 'Count next same-airport connections by scheduled transfer time, without exposing passengers.', """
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
    GROUP BY departure_time ORDER BY departure_time""")

define('weekend_pairs', 'Round trips with seats on both legs, within the selected weekend and total fare.', """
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
    LIMIT 12""")

define('reset_customer','Reset only the customer identified by the local message.',
       'UPDATE customer SET password=%(password)s WHERE email=%(identity)s')
define('reset_agent','Reset only the agent identified by the local message.',
       'UPDATE booking_agent SET password=%(password)s WHERE email=%(identity)s')
define('reset_staff','Reset only the staff username identified by the local message.',
       'UPDATE airline_staff SET password=%(password)s WHERE username=%(identity)s')

define('lock_customer','Serialize purchases across channels before taking an inventory snapshot.',
       'SELECT email FROM customer WHERE email=%(identity)s FOR UPDATE')
define('booking_conflicts','Check exact duplicates and active overlapping intervals across airlines.',
       """SELECT DISTINCT f.airline_name,f.flight_num,f.departure_time,f.arrival_time,
       (f.airline_name=%(airline)s AND f.flight_num=%(number)s) AS same_flight
FROM purchases p JOIN ticket t ON t.ticket_id=p.ticket_id
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE p.customer_email=%(customer)s AND f.status <> 'Cancelled'
AND ((f.airline_name=%(airline)s AND f.flight_num=%(number)s)
 OR (f.departure_time < %(arrival)s AND f.arrival_time > %(departure)s))
ORDER BY same_flight DESC,f.departure_time,f.airline_name,f.flight_num""")

define('authorized_airlines','Current agent dashboard, including assignments without prior sales.',
       'SELECT airline_name FROM booking_agent_work_for WHERE email=%(identity)s ORDER BY airline_name')

# Find candidates without locking the entire timetable. Recheck each row
# under its primary key so concurrent cancellations and refreshes are safe.
DUE="""((arrival_time<=%(at)s AND LOWER(status) IN ('upcoming','delayed','in progress'))
 OR (departure_time<=%(at)s AND LOWER(status) IN ('upcoming','delayed')))"""
define('due_flights','Scheduled transitions due at this UTC instant.',
       'SELECT airline_name,flight_num FROM flight WHERE '+DUE)
define('advance_flight','Advance only a still-due flight and let the history trigger audit it.',
       """UPDATE flight SET status=CASE WHEN arrival_time<=%(at)s THEN 'Arrived' ELSE 'In progress' END
WHERE airline_name=%(airline_name)s AND flight_num=%(flight_num)s AND """+DUE)

define('owned_trip','Review one reservation belonging to the signed-in customer.',"""
SELECT f.*,t.ticket_id FROM purchases p JOIN ticket t USING(ticket_id)
JOIN flight f USING(airline_name,flight_num)
WHERE p.customer_email=%(identity)s AND t.ticket_id=%(id)s""")
define('locked_trip','Recheck ownership under the inventory lock.',Q['owned_trip']+' FOR UPDATE')
define('unlink_agent','Remove attribution for this purchase only.',
       'DELETE FROM purchase_agent_identity WHERE ticket_id=%(id)s AND customer_email=%(identity)s')
define('cancel_trip','Remove the confirmed purchase.',
       'DELETE FROM purchases WHERE ticket_id=%(id)s AND customer_email=%(identity)s')
define('release_ticket','Keep shared imported tickets while any owner remains.',
       'DELETE FROM ticket WHERE ticket_id=%(id)s AND NOT EXISTS (SELECT 1 FROM purchases WHERE ticket_id=%(id)s)')
