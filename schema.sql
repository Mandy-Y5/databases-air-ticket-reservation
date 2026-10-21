-- Waypoint / Databases CSCI-SHU 213 / Part 3
-- Exact user-supplied relational schema. Import into a NEW empty database.
-- No DROP DATABASE or DROP TABLE commands.
CREATE TABLE airline (
 airline_name VARCHAR(100) PRIMARY KEY
) ENGINE=InnoDB;
CREATE TABLE airport (
 airport_name VARCHAR(100) PRIMARY KEY,
 airport_city VARCHAR(100) NOT NULL
) ENGINE=InnoDB;
CREATE TABLE airplane (
 airline_name VARCHAR(100) NOT NULL,
 airplane_id INT NOT NULL,
 seats INT NOT NULL,
 PRIMARY KEY(airline_name,airplane_id),
 FOREIGN KEY(airline_name) REFERENCES airline(airline_name),
 CHECK(seats>0)
) ENGINE=InnoDB;
CREATE TABLE flight (
 airline_name VARCHAR(100) NOT NULL,
 flight_num VARCHAR(10) NOT NULL,
 departure_airport VARCHAR(100) NOT NULL,
 departure_time DATETIME NOT NULL,
 arrival_airport VARCHAR(100) NOT NULL,
 arrival_time DATETIME NOT NULL,
 price DECIMAL(10,2) NOT NULL,
 status VARCHAR(20) NOT NULL,
 airplane_id INT NOT NULL,
 PRIMARY KEY(airline_name,flight_num),
 FOREIGN KEY(airline_name,airplane_id) REFERENCES airplane(airline_name,airplane_id),
 FOREIGN KEY(departure_airport) REFERENCES airport(airport_name),
 FOREIGN KEY(arrival_airport) REFERENCES airport(airport_name),
 CHECK(arrival_time>departure_time), CHECK(price>=0),
 CHECK(status IN ('Upcoming','In progress','Delayed','Arrived','Cancelled'))
) ENGINE=InnoDB;
CREATE TABLE ticket (
 ticket_id INT AUTO_INCREMENT PRIMARY KEY,
 airline_name VARCHAR(100) NOT NULL,
 flight_num VARCHAR(10) NOT NULL,
 FOREIGN KEY(airline_name,flight_num) REFERENCES flight(airline_name,flight_num)
) ENGINE=InnoDB;
CREATE TABLE customer (
 email VARCHAR(254) PRIMARY KEY,
 name VARCHAR(100) NOT NULL,
 password CHAR(32) NOT NULL,
 building_number VARCHAR(20) NOT NULL,
 street VARCHAR(100) NOT NULL,
 city VARCHAR(100) NOT NULL,
 state VARCHAR(100) NOT NULL,
 phone_number VARCHAR(30) NOT NULL,
 passport_number VARCHAR(30) NOT NULL,
 passport_expiration DATE NOT NULL,
 passport_country VARCHAR(100) NOT NULL,
 date_of_birth DATE NOT NULL
) ENGINE=InnoDB;
CREATE TABLE booking_agent (
 email VARCHAR(254) PRIMARY KEY,
 password CHAR(32) NOT NULL,
 booking_agent_id INT NOT NULL UNIQUE
) ENGINE=InnoDB;
CREATE TABLE booking_agent_work_for (
 email VARCHAR(254) NOT NULL,
 airline_name VARCHAR(100) NOT NULL,
 PRIMARY KEY(email,airline_name),
 FOREIGN KEY(email) REFERENCES booking_agent(email),
 FOREIGN KEY(airline_name) REFERENCES airline(airline_name)
) ENGINE=InnoDB;
CREATE TABLE airline_staff (
 username VARCHAR(254) PRIMARY KEY,
 password CHAR(32) NOT NULL,
 first_name VARCHAR(50) NOT NULL,
 last_name VARCHAR(50) NOT NULL,
 date_of_birth DATE NOT NULL,
 airline_name VARCHAR(100) NOT NULL,
 FOREIGN KEY(airline_name) REFERENCES airline(airline_name)
) ENGINE=InnoDB;
CREATE TABLE permission (
 username VARCHAR(254) NOT NULL,
 permission_type ENUM('Admin','Operator') NOT NULL,
 PRIMARY KEY(username,permission_type),
 FOREIGN KEY(username) REFERENCES airline_staff(username)
) ENGINE=InnoDB;
CREATE TABLE purchases (
 ticket_id INT PRIMARY KEY,
 customer_email VARCHAR(254) NOT NULL,
 booking_agent_id INT NULL,
 purchase_date DATE NOT NULL,
 FOREIGN KEY(ticket_id) REFERENCES ticket(ticket_id),
 FOREIGN KEY(customer_email) REFERENCES customer(email),
 FOREIGN KEY(booking_agent_id) REFERENCES booking_agent(booking_agent_id)
) ENGINE=InnoDB;
CREATE INDEX ix_purchases_date ON purchases(purchase_date);
CREATE INDEX ix_purchases_customer ON purchases(customer_email);
CREATE INDEX ix_purchases_agent ON purchases(booking_agent_id);
CREATE INDEX ix_flight_departure ON flight(departure_time);
