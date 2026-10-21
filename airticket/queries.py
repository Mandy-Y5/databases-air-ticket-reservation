"""Named, parameterized queries. The documentation generator reads this catalog."""
Q = {}
D = {}

def query(name, description, sql):
    Q[name] = sql.strip()
    D[name] = description

query('search', 'Public upcoming flights; source/destination match city OR airport; optional departure day.', '''
SELECT f.*, d.city AS source_city, a.city AS destination_city, p.seats,
 (SELECT COUNT(*) FROM ticket t WHERE t.airline_name=f.airline_name AND t.flight_num=f.flight_num) AS sold
FROM flight f JOIN airport d ON d.name=f.departure_airport
JOIN airport a ON a.name=f.arrival_airport
JOIN airplane p ON p.airline_name=f.airline_name AND p.id=f.airplane_id
WHERE f.departure_time>:now AND f.status IN ('upcoming','delayed')
AND (:source='' OR LOWER(d.name)=LOWER(:source) OR LOWER(d.city)=LOWER(:source))
AND (:destination='' OR LOWER(a.name)=LOWER(:destination) OR LOWER(a.city)=LOWER(:destination))
AND (:start='' OR (f.departure_time>=:start AND f.departure_time<:end))
ORDER BY f.departure_time, f.airline_name, f.flight_num''')
query('status', 'Public flight status by flight number and arrival or departure day.', '''
SELECT * FROM flight WHERE flight_num=:number
AND (:airline='' OR airline_name=:airline)
AND ((departure_time>=:start AND departure_time<:end) OR
     (arrival_time>=:start AND arrival_time<:end))
ORDER BY departure_time''')
query('my_tickets', 'Customer owns tickets; agent sees only tickets sold by that agent. Upcoming is default.', '''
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
ORDER BY f.departure_time''')
query('staff_flights', 'Staff flights always restricted to their own airline; default next 30 days.', '''
SELECT * FROM flight WHERE airline_name=:airline AND departure_time>=:start AND departure_time<:end
AND (:source='' OR departure_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(:source) OR LOWER(city)=LOWER(:source)))
AND (:destination='' OR arrival_airport IN (SELECT name FROM airport WHERE LOWER(name)=LOWER(:destination) OR LOWER(city)=LOWER(:destination)))
ORDER BY departure_time''')
query('passengers', 'Passenger manifest restricted to the staff airline and selected flight.', '''
SELECT t.ticket_id,c.email,c.name,c.phone_number,t.booking_agent_email
FROM ticket t JOIN customer c ON c.email=t.customer_email
WHERE t.airline_name=:airline AND t.flight_num=:number ORDER BY c.name,t.ticket_id''')
query('sales', 'Scoped sales in a half-open purchase date range, used for spending, commission, and airline reports.', '''
SELECT t.ticket_id,t.customer_email,t.booking_agent_email,t.airline_name,t.flight_num,
s.paid_price,s.commission,s.purchased_at
FROM ticket t JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE s.purchased_at>=:start AND s.purchased_at<:end
AND ((:role='customer' AND t.customer_email=:identity) OR
(:role='agent' AND t.booking_agent_email=:identity) OR (:role='staff' AND t.airline_name=:airline))
ORDER BY s.purchased_at''')
query('top_customers_count', 'Agent top five customers by ticket count in the last six calendar months.', '''
SELECT c.email,c.name,COUNT(*) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id JOIN customer c ON c.email=t.customer_email
WHERE t.booking_agent_email=:identity AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5''')
query('top_customers_commission', 'Agent top five customers by commission in the last year.', '''
SELECT c.email,c.name,SUM(s.commission) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id JOIN customer c ON c.email=t.customer_email
WHERE t.booking_agent_email=:identity AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY c.email,c.name ORDER BY value DESC,c.email LIMIT 5''')
query('top_agents_count', 'Staff top five agents by sales for this airline over the selected month/year.', '''
SELECT t.booking_agent_email AS name,COUNT(*) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE t.airline_name=:airline AND t.booking_agent_email IS NOT NULL
AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY t.booking_agent_email ORDER BY value DESC,name LIMIT 5''')
query('top_agents_commission', 'Staff top five agents by commission from this airline in the last year.', '''
SELECT t.booking_agent_email AS name,SUM(s.commission) AS value FROM ticket t
JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE t.airline_name=:airline AND t.booking_agent_email IS NOT NULL
AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY t.booking_agent_email ORDER BY value DESC,name LIMIT 5''')
query('frequent_customers', 'Most frequent customer(s), measured by completed flights taken on this airline in the past year. UI retains ties.', '''
SELECT c.email,c.name,COUNT(*) AS value FROM ticket t
JOIN customer c ON c.email=t.customer_email
JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=:airline AND f.arrival_time>=:start AND f.arrival_time<:end
AND f.status='completed' GROUP BY c.email,c.name ORDER BY value DESC,c.email''')
query('customer_history', 'Flights a named customer has taken, only on the staff airline.', '''
SELECT f.*,t.ticket_id FROM ticket t JOIN flight f
ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
WHERE t.airline_name=:airline AND t.customer_email=:customer AND f.arrival_time<=:now
AND f.status='completed' ORDER BY f.departure_time DESC''')
query('destinations', 'Top three destination cities by completed passenger journeys in the last three months/year.', '''
SELECT a.city AS name,COUNT(*) AS value FROM ticket t JOIN flight f
ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num
JOIN airport a ON a.name=f.arrival_airport
WHERE t.airline_name=:airline AND f.arrival_time>=:start AND f.arrival_time<:end
AND f.status='completed' GROUP BY a.city ORDER BY value DESC,a.city LIMIT 3''')
query('revenue', 'Direct versus agent-assisted gross ticket revenue, scoped to the staff airline and purchase dates.', '''
SELECT CASE WHEN t.booking_agent_email IS NULL THEN 'Direct' ELSE 'Indirect' END AS name,
SUM(s.paid_price) AS value FROM ticket t JOIN ticket_sale s ON s.ticket_id=t.ticket_id
WHERE t.airline_name=:airline AND s.purchased_at>=:start AND s.purchased_at<:end
GROUP BY CASE WHEN t.booking_agent_email IS NULL THEN 'Direct' ELSE 'Indirect' END''')
query('purchase_flight', 'Purchase checks: lock selected flight to serialize seat inventory checks.', '''
SELECT f.*,p.seats FROM flight f JOIN airplane p ON p.airline_name=f.airline_name AND p.id=f.airplane_id
WHERE f.airline_name=:airline AND f.flight_num=:number''')
query('sold', 'Count sold tickets under the purchase flight lock; reject capacity overflow.', '''
SELECT COUNT(*) AS n FROM ticket WHERE airline_name=:airline AND flight_num=:number''')
query('agent_authorized', 'Check agent has been assigned to the selected airline by an Admin.', '''
SELECT * FROM agent_works_for WHERE booking_agent_email=:identity AND airline_name=:airline''')
query('insert_ticket', 'Insert ticket ownership and nullable assisting agent in one booking transaction.', '''
INSERT INTO ticket(ticket_id,airline_name,flight_num,customer_email,booking_agent_email)
VALUES (:ticket,:airline,:number,:customer,:agent)''')
query('insert_sale', 'Persist sale date, price snapshot, fixed 10% commission in the same transaction.', '''
INSERT INTO ticket_sale(ticket_id,purchased_at,paid_price,commission)
VALUES (:ticket,:now,:price,:commission)''')
query('insert_flight', 'Admin-only create. Airline is taken from authenticated database staff record.', '''
INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)
VALUES (:airline,:number,:source,:departure,:destination,:arrival,:price,'upcoming',:plane)''')
query('change_status', 'Operator-only update scoped to authenticated staff airline.', '''
UPDATE flight SET status=:status WHERE airline_name=:airline AND flight_num=:number''')
query('insert_plane', 'Admin-only insert into the authenticated staff airline.', '''
INSERT INTO airplane(airline_name,id,seats) VALUES (:airline,:id,:seats)''')
query('insert_airport', 'Admin adds a globally named airport, consistent with v1 airport key.', '''
INSERT INTO airport(name,city) VALUES (:name,:city)''')
query('airport_link', 'Admin associates new/existing airport with their own airline.', '''
INSERT INTO airline_airport(airline_name,airport_name) VALUES (:airline,:name)''')
query('grant', 'Admin permission grant, after same-airline target check.', '''
INSERT INTO staff_permission(username,permission) VALUES (:username,:permission)''')
query('assign_agent', 'Admin associates an existing agent with their own airline.', '''
INSERT INTO agent_works_for(booking_agent_email,airline_name) VALUES (:email,:airline)''')
