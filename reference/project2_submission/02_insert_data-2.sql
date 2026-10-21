-- Project Part 2 - Question 3
-- Fictional sample data. Flight timestamps use UTC.
-- Status values describe the sample snapshot on 2026-09-29.
USE project2_airline_final;
START TRANSACTION;

INSERT INTO airline (name) VALUES ('China Eastern');

INSERT INTO airport (name, city) VALUES
('JFK', 'NYC'),
('PVG', 'Shanghai');

INSERT INTO customer
(email, name, password, building_number, street, city, state, phone_number,
 passport_number, passport_expiration, passport_country, date_of_birth)
VALUES
('alice.chen@example.com', 'Alice Chen', SHA2('AliceDemo123!', 256),
 '100', 'Century Avenue', 'Shanghai', 'Shanghai', '13800000001',
 'DEMO-CN001', '2032-06-30', 'China', '2001-05-12'),
('brian.wang@example.com', 'Brian Wang', SHA2('BrianDemo123!', 256),
 '200', 'Broadway', 'New York', 'NY', '2125550102',
 'DEMO-US002', '2031-11-20', 'United States', '1999-09-08');

INSERT INTO booking_agent (email, password, booking_agent_ID)
VALUES ('agent@example.com', SHA2('AgentDemo123!', 256), 1001);

INSERT INTO agent_works_for (booking_agent_email, airline_name)
VALUES ('agent@example.com', 'China Eastern');

INSERT INTO airplane (airline_name, id, seats) VALUES
('China Eastern', 1, 250),
('China Eastern', 2, 300);

INSERT INTO airline_staff
(username, password, first_name, last_name, date_of_birth, airline_name) VALUES
('staff01', SHA2('StaffDemo123!', 256), 'Ming', 'Li', '1988-04-15', 'China Eastern'),
('staff02', SHA2('StaffDemo456!', 256), 'Lin', 'Zhao', '1992-07-03', 'China Eastern');

-- staff01 has both permissions; staff02 has neither.
INSERT INTO staff_permission (username, permission) VALUES
('staff01', 'Admin'),
('staff01', 'Operator');

INSERT INTO flight
(airline_name, flight_num, departure_airport, departure_time, arrival_airport,
 arrival_time, price, status, airplane_id) VALUES
('China Eastern', 'MU587', 'PVG', '2026-10-01 03:30:00', 'JFK',
 '2026-10-01 18:30:00', 900.00, 'upcoming', 1),
('China Eastern', 'MU588', 'JFK', '2026-10-02 05:00:00', 'PVG',
 '2026-10-02 20:00:00', 950.00, 'upcoming', 1),
('China Eastern', 'MU589', 'PVG', '2026-09-29 00:00:00', 'JFK',
 '2026-09-29 15:00:00', 880.00, 'in-progress', 2),
('China Eastern', 'MU590', 'JFK', '2026-09-29 20:00:00', 'PVG',
 '2026-09-30 11:00:00', 920.00, 'delayed', 2),
('China Eastern', 'MU591', 'PVG', '2026-09-27 03:30:00', 'JFK',
 '2026-09-27 18:30:00', 850.00, 'completed', 1);

INSERT INTO ticket
(ticket_id, airline_name, flight_num, customer_email, booking_agent_email)
VALUES
(1, 'China Eastern', 'MU587', 'alice.chen@example.com', NULL),
(2, 'China Eastern', 'MU587', 'brian.wang@example.com', 'agent@example.com'),
(3, 'China Eastern', 'MU588', 'brian.wang@example.com', 'agent@example.com'),
(4, 'China Eastern', 'MU589', 'alice.chen@example.com', NULL),
(5, 'China Eastern', 'MU590', 'brian.wang@example.com', 'agent@example.com'),
(6, 'China Eastern', 'MU591', 'alice.chen@example.com', NULL);

COMMIT;
