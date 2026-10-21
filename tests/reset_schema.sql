-- Test-only schema reset. conftest.py requires DB_NAME to start with waypoint_test.
DROP TABLE IF EXISTS ticket_purchase;
DROP TABLE IF EXISTS purchases;
DROP TABLE IF EXISTS ticket;
DROP TABLE IF EXISTS staff_permission;
DROP TABLE IF EXISTS permission;
DROP TABLE IF EXISTS agent_works_for;
DROP TABLE IF EXISTS booking_agent_work_for;
DROP TABLE IF EXISTS airline_staff;
DROP TABLE IF EXISTS booking_agent;
DROP TABLE IF EXISTS customer;
DROP TABLE IF EXISTS flight;
DROP TABLE IF EXISTS airplane;
DROP TABLE IF EXISTS airport;
DROP TABLE IF EXISTS airline;
