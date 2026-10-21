-- Run only in a NEW empty dedicated database. No DROP statements.
CREATE TABLE airline (
    name VARCHAR(100) PRIMARY KEY
) ENGINE=InnoDB;

CREATE TABLE airport (
    name VARCHAR(100) PRIMARY KEY,
    city VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE customer (
    email VARCHAR(254) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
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
    password VARCHAR(255) NOT NULL,
    booking_agent_ID INT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE airplane (
    airline_name VARCHAR(100) NOT NULL,
    id INT NOT NULL,
    seats INT NOT NULL,
    PRIMARY KEY (airline_name, id),
    FOREIGN KEY (airline_name) REFERENCES airline(name)
) ENGINE=InnoDB;

CREATE TABLE airline_staff (
    username VARCHAR(50) PRIMARY KEY,
    password VARCHAR(255) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE NOT NULL,
    airline_name VARCHAR(100) NOT NULL,
    FOREIGN KEY (airline_name) REFERENCES airline(name)
) ENGINE=InnoDB;

CREATE TABLE staff_permission (
    username VARCHAR(50) NOT NULL,
    permission VARCHAR(20) NOT NULL,
    PRIMARY KEY (username, permission),
    FOREIGN KEY (username) REFERENCES airline_staff(username)
) ENGINE=InnoDB;

CREATE TABLE agent_works_for (
    booking_agent_email VARCHAR(254) NOT NULL,
    airline_name VARCHAR(100) NOT NULL,
    PRIMARY KEY (booking_agent_email, airline_name),
    FOREIGN KEY (booking_agent_email) REFERENCES booking_agent(email),
    FOREIGN KEY (airline_name) REFERENCES airline(name)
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
    PRIMARY KEY (airline_name, flight_num),
    FOREIGN KEY (airline_name) REFERENCES airline(name),
    FOREIGN KEY (airline_name, airplane_id) REFERENCES airplane(airline_name, id),
    FOREIGN KEY (departure_airport) REFERENCES airport(name),
    FOREIGN KEY (arrival_airport) REFERENCES airport(name)
) ENGINE=InnoDB;

-- purchases and assist_by are represented by the foreign keys in ticket.
CREATE TABLE ticket (
    ticket_id INT PRIMARY KEY,
    airline_name VARCHAR(100) NOT NULL,
    flight_num VARCHAR(10) NOT NULL,
    customer_email VARCHAR(254) NOT NULL,
    booking_agent_email VARCHAR(254) NULL,
    FOREIGN KEY (airline_name, flight_num) REFERENCES flight(airline_name, flight_num),
    FOREIGN KEY (customer_email) REFERENCES customer(email),
    FOREIGN KEY (booking_agent_email) REFERENCES booking_agent(email)
) ENGINE=InnoDB;

-- Part 3 additions: base Part 2 tables above are unchanged.
CREATE TABLE ticket_sale (
 ticket_id INT PRIMARY KEY,
 purchased_at DATETIME NOT NULL,
 paid_price DECIMAL(10,2) NOT NULL,
 commission DECIMAL(10,2) NOT NULL,
 FOREIGN KEY (ticket_id) REFERENCES ticket(ticket_id)
) ENGINE=InnoDB;
CREATE INDEX ix_sale_time ON ticket_sale(purchased_at);
CREATE INDEX ix_ticket_customer ON ticket(customer_email);
CREATE INDEX ix_ticket_agent ON ticket(booking_agent_email);
CREATE TABLE airline_airport (
 airline_name VARCHAR(100) NOT NULL,
 airport_name VARCHAR(100) NOT NULL,
 PRIMARY KEY(airline_name,airport_name),
 FOREIGN KEY(airline_name) REFERENCES airline(name),
 FOREIGN KEY(airport_name) REFERENCES airport(name)
) ENGINE=InnoDB;
CREATE TABLE app_session (
 token VARCHAR(64) PRIMARY KEY,
 role VARCHAR(20) NOT NULL,
 identity VARCHAR(254) NOT NULL,
 expires_at DATETIME NOT NULL
) ENGINE=InnoDB;
CREATE TABLE app_lock (
 id INT PRIMARY KEY,
 next_ticket INT NOT NULL
) ENGINE=InnoDB;
INSERT INTO app_lock(id,next_ticket) VALUES(1,1);
