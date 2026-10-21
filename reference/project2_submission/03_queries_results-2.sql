-- Project Part 2 - Question 4
-- Results obtained after running 01_create_tables.sql and 02_insert_data.sql.
-- Executed using XAMPP MariaDB 10.4.28.
USE project2_airline_final;

-- 4(a) Show all upcoming flights.
SELECT airline_name, flight_num, departure_airport, departure_time,
       arrival_airport, arrival_time, price, status, airplane_id
FROM flight
WHERE status = 'upcoming'
ORDER BY departure_time, airline_name, flight_num;

/*
+---------------+------------+-------------------+---------------------+-----------------+---------------------+--------+----------+-------------+
| airline_name  | flight_num | departure_airport | departure_time      | arrival_airport | arrival_time        | price  | status   | airplane_id |
+---------------+------------+-------------------+---------------------+-----------------+---------------------+--------+----------+-------------+
| China Eastern | MU587      | PVG               | 2026-10-01 03:30:00 | JFK             | 2026-10-01 18:30:00 | 900.00 | upcoming |           1 |
| China Eastern | MU588      | JFK               | 2026-10-02 05:00:00 | PVG             | 2026-10-02 20:00:00 | 950.00 | upcoming |           1 |
+---------------+------------+-------------------+---------------------+-----------------+---------------------+--------+----------+-------------+
*/

-- 4(b) Show all delayed flights.
SELECT airline_name, flight_num, departure_airport, departure_time,
       arrival_airport, arrival_time, price, status, airplane_id
FROM flight
WHERE status = 'delayed'
ORDER BY departure_time, airline_name, flight_num;

/*
+---------------+------------+-------------------+---------------------+-----------------+---------------------+--------+---------+-------------+
| airline_name  | flight_num | departure_airport | departure_time      | arrival_airport | arrival_time        | price  | status  | airplane_id |
+---------------+------------+-------------------+---------------------+-----------------+---------------------+--------+---------+-------------+
| China Eastern | MU590      | JFK               | 2026-09-29 20:00:00 | PVG             | 2026-09-30 11:00:00 | 920.00 | delayed |           2 |
+---------------+------------+-------------------+---------------------+-----------------+---------------------+--------+---------+-------------+
*/

-- 4(c) Show customer names who bought tickets through a booking agent.
SELECT c.name
FROM customer AS c
WHERE EXISTS (
    SELECT 1
    FROM ticket AS t
    WHERE t.customer_email = c.email
      AND t.booking_agent_email IS NOT NULL
)
ORDER BY c.name, c.email;

/*
+------------+
| name       |
+------------+
| Brian Wang |
+------------+
*/

-- 4(d) Show all airplanes owned by China Eastern.
SELECT airline_name, id, seats
FROM airplane
WHERE airline_name = 'China Eastern'
ORDER BY id;

/*
+---------------+----+-------+
| airline_name  | id | seats |
+---------------+----+-------+
| China Eastern |  1 |   250 |
| China Eastern |  2 |   300 |
+---------------+----+-------+
*/
