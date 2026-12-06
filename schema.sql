-- Application schema based on reference/Professor_Part2_Official.sql.
-- Documented compatibility differences: utf8mb4, passwords VARCHAR(255), phone VARCHAR(30),
-- DECIMAL(10,2) fares, nullable unknown purchase dates and ticket AUTO_INCREMENT.
-- The complete second block is used once; repeated CREATE statements omitted.
-- Core table names, keys and relationships are the professor's; see docs/OFFICIAL_SCHEMA_ALIGNMENT.md.

CREATE TABLE airline (
    airline_name varchar(50) NOT NULL,
    PRIMARY KEY (airline_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE airline_staff (
    username varchar(50) NOT NULL,
    password varchar(255) NOT NULL,
    first_name varchar(50) NOT NULL,
    last_name varchar(50) NOT NULL,
    date_of_birth date NOT NULL,
    airline_name varchar(50) NOT NULL,
    PRIMARY KEY (username),
    FOREIGN KEY (airline_name) REFERENCES airline(airline_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE permission (
    username varchar(50) NOT NULL,
    permission_type varchar(50) NOT NULL,
    PRIMARY KEY (username, permission_type),
    FOREIGN KEY (username) REFERENCES airline_staff(username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE airplane (
    airline_name varchar(50) NOT NULL,
    airplane_id int(11) NOT NULL,
    seats int(11) NOT NULL,
    PRIMARY KEY (airline_name, airplane_id),
    FOREIGN KEY (airline_name) REFERENCES airline(airline_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE airport (
    airport_name varchar(50) NOT NULL,
    airport_city varchar(50) NOT NULL,
    PRIMARY KEY (airport_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE booking_agent (
    email varchar(50) NOT NULL,
    password varchar(255) NOT NULL,
    booking_agent_id int(11) NOT NULL,
    PRIMARY KEY (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE booking_agent_work_for (
    email varchar(50) NOT NULL,
    airline_name varchar(50) NOT NULL,
    PRIMARY KEY (email, airline_name),
    FOREIGN KEY (email) REFERENCES booking_agent(email),
    FOREIGN KEY (airline_name) REFERENCES airline(airline_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE customer (
    email varchar(50) NOT NULL,
    name varchar(50) NOT NULL,
    password varchar(255) NOT NULL,
    building_number varchar(30) NOT NULL,
    street varchar(30) NOT NULL,
    city varchar(30) NOT NULL,
    state varchar(30) NOT NULL,
    phone_number varchar(30) NOT NULL,
    passport_number varchar(30) NOT NULL,
    passport_expiration date NOT NULL,
    passport_country varchar(50) NOT NULL,
    date_of_birth date NOT NULL,
    PRIMARY KEY (email),
    UNIQUE KEY uq_passport (passport_country,passport_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE flight (
    airline_name varchar(50) NOT NULL,
    flight_num int(11) NOT NULL,
    departure_airport varchar(50) NOT NULL,
    departure_time datetime NOT NULL,
    arrival_airport varchar(50) NOT NULL,
    arrival_time datetime NOT NULL,
    price decimal(10,2) NOT NULL,
    status varchar(50) NOT NULL,
    airplane_id int(11) NOT NULL,
    PRIMARY KEY (airline_name, flight_num),
    FOREIGN KEY (airline_name, airplane_id) REFERENCES airplane(airline_name, airplane_id),
    FOREIGN KEY (departure_airport) REFERENCES airport(airport_name),
    FOREIGN KEY (arrival_airport) REFERENCES airport(airport_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE ticket (
    ticket_id int(11) NOT NULL AUTO_INCREMENT,
    airline_name varchar(50) NOT NULL,
    flight_num int(11) NOT NULL,
    PRIMARY KEY (ticket_id),
    FOREIGN KEY (airline_name, flight_num) REFERENCES flight(airline_name, flight_num)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE purchases (
    ticket_id int(11) NOT NULL,
    customer_email varchar(50) NOT NULL,
    booking_agent_id int(11),
    purchase_date date NULL,
    PRIMARY KEY (ticket_id, customer_email),
    FOREIGN KEY (ticket_id) REFERENCES ticket(ticket_id),
    FOREIGN KEY (customer_email) REFERENCES customer(email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Disambiguates purchase ownership when distinct agent emails share a descriptive numeric ID.
-- Teacher purchases remains authoritative and keeps its original composite primary key.
CREATE TABLE purchase_agent_identity (
    ticket_id INT NOT NULL,
    customer_email VARCHAR(50) NOT NULL,
    agent_email VARCHAR(50) NOT NULL,
    PRIMARY KEY (ticket_id, customer_email),
    FOREIGN KEY (ticket_id, customer_email) REFERENCES purchases(ticket_id, customer_email),
    FOREIGN KEY (agent_email) REFERENCES booking_agent(email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Preserve old alphanumeric identifiers without changing the official INT flight key.
CREATE TABLE legacy_flight_number (
    airline_name VARCHAR(50) NOT NULL,
    legacy_flight_num VARCHAR(50) NOT NULL,
    flight_num INT NOT NULL,
    PRIMARY KEY (airline_name, legacy_flight_num),
    FOREIGN KEY (airline_name, flight_num) REFERENCES flight(airline_name, flight_num)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Official inserts need no identity extension when their numeric agent ID is unambiguous.
-- Ambiguous imported IDs are never guessed; check-db reports them for explicit linking.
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

CREATE INDEX ix_purchases_date ON purchases(purchase_date);
CREATE INDEX ix_purchases_agent ON purchases(booking_agent_id);
CREATE INDEX ix_flight_departure ON flight(departure_time);

-- Optional flight operations
CREATE TABLE IF NOT EXISTS flight_waitlist (
    entry_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    airline_name VARCHAR(50) NOT NULL,
    flight_num INT NOT NULL,
    customer_email VARCHAR(50) NOT NULL,
    UNIQUE KEY one_place (airline_name, flight_num, customer_email),
    FOREIGN KEY (airline_name, flight_num) REFERENCES flight(airline_name, flight_num),
    FOREIGN KEY (customer_email) REFERENCES customer(email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS flight_status_history (
    change_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    airline_name VARCHAR(50) NOT NULL,
    flight_num INT NOT NULL,
    old_status VARCHAR(50) NOT NULL,
    new_status VARCHAR(50) NOT NULL,
    changed_by VARCHAR(50),
    changed_at DATETIME(6) NOT NULL,
    FOREIGN KEY (airline_name, flight_num) REFERENCES flight(airline_name, flight_num)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TRIGGER IF NOT EXISTS record_flight_status AFTER UPDATE ON flight FOR EACH ROW
INSERT INTO flight_status_history
    (airline_name, flight_num, old_status, new_status, changed_by, changed_at)
SELECT NEW.airline_name, NEW.flight_num, OLD.status, NEW.status, @waypoint_staff, UTC_TIMESTAMP(6)
WHERE OLD.status <> NEW.status;
