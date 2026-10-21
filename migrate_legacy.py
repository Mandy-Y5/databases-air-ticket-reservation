"""Copy the previous pasted-schema build into a NEW professor-v1 database.

Source is read-only. Initialize target with the new schema.sql first. Both databases
must be on the server selected by DB_HOST/DB_SOCKET and the configured credentials.
No database names are interpolated into SQL; each connection selects its database.
"""
import argparse,secrets
import pymysql
from app import create_app
from db import execute,one,transaction

EMPTY_CHECK='''SELECT
(SELECT COUNT(*) FROM airline)+(SELECT COUNT(*) FROM airport)+
(SELECT COUNT(*) FROM airplane)+(SELECT COUNT(*) FROM customer)+
(SELECT COUNT(*) FROM booking_agent)+(SELECT COUNT(*) FROM airline_staff)+
(SELECT COUNT(*) FROM staff_permission)+(SELECT COUNT(*) FROM agent_works_for)+
(SELECT COUNT(*) FROM flight)+(SELECT COUNT(*) FROM ticket)+
(SELECT COUNT(*) FROM ticket_purchase) AS n'''

MAPPINGS=[
('airline','SELECT * FROM airline','INSERT INTO airline(name) VALUES(%(airline_name)s)'),
('airport','SELECT * FROM airport','INSERT INTO airport(name,city) VALUES(%(airport_name)s,%(airport_city)s)'),
('customer','SELECT * FROM customer','''INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_expiration,passport_country,date_of_birth)
VALUES(%(email)s,%(name)s,%(password)s,%(building_number)s,%(street)s,%(city)s,%(state)s,%(phone_number)s,%(passport_number)s,%(passport_expiration)s,%(passport_country)s,%(date_of_birth)s)'''),
('booking_agent','SELECT * FROM booking_agent','INSERT INTO booking_agent(email,password,booking_agent_ID) VALUES(%(email)s,%(password)s,%(booking_agent_id)s)'),
('airplane','SELECT * FROM airplane','INSERT INTO airplane(airline_name,id,seats) VALUES(%(airline_name)s,%(airplane_id)s,%(seats)s)'),
('airline_staff','SELECT * FROM airline_staff','''INSERT INTO airline_staff(username,password,first_name,last_name,date_of_birth,airline_name)
VALUES(%(username)s,%(password)s,%(first_name)s,%(last_name)s,%(date_of_birth)s,%(airline_name)s)'''),
('staff_permission','SELECT * FROM permission','INSERT INTO staff_permission(username,permission) VALUES(%(username)s,%(permission_type)s)'),
('agent_works_for','SELECT * FROM booking_agent_work_for','INSERT INTO agent_works_for(booking_agent_email,airline_name) VALUES(%(email)s,%(airline_name)s)'),
('flight','SELECT * FROM flight','''INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)
VALUES(%(airline_name)s,%(flight_num)s,%(departure_airport)s,%(departure_time)s,%(arrival_airport)s,%(arrival_time)s,%(price)s,%(status)s,%(airplane_id)s)''')]
TICKETS='''SELECT t.ticket_id,t.airline_name,t.flight_num,p.customer_email,p.booking_agent_id,
b.email AS booking_agent_email,p.purchase_date
FROM ticket t LEFT JOIN purchases p ON p.ticket_id=t.ticket_id
LEFT JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id ORDER BY t.ticket_id'''
INSERT_TICKET='''INSERT INTO ticket(ticket_id,airline_name,flight_num,customer_email,booking_agent_email)
VALUES(%(ticket_id)s,%(airline_name)s,%(flight_num)s,%(customer_email)s,%(booking_agent_email)s)'''
INSERT_DATE='INSERT INTO ticket_purchase(ticket_id,purchase_date) VALUES(%(ticket_id)s,%(purchase_date)s)'


def migrate(source):
    counts={}
    with transaction():
        if one(EMPTY_CHECK)['n']:raise ValueError('Target must be an initialized, completely empty database. Nothing was copied.')
        for label,read_sql,write_sql in MAPPINGS:
            with source.cursor() as cursor:
                cursor.execute(read_sql,{})
                rows=cursor.fetchall()
            for row in rows:
                if label=='airline_staff' and len(row['username'])>50:
                    raise ValueError('A source staff username exceeds the selected v1 conversion limit; no truncation or partial migration is allowed.')
                execute(write_sql,row)
            counts[label]=len(rows)
        with source.cursor() as cursor:
            cursor.execute(TICKETS,{})
            tickets=cursor.fetchall()
        for row in tickets:
            if not row['customer_email'] or not row['purchase_date'] or (row['booking_agent_id'] is not None and not row['booking_agent_email']):
                raise ValueError('Source contains a ticket without valid ownership, date or agent linkage. No data was copied.')
            execute(INSERT_TICKET,row);execute(INSERT_DATE,row)
        counts.update(ticket=len(tickets),ticket_purchase=len(tickets))
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-db',required=True)
    parser.add_argument('--target-db',required=True)
    args=parser.parse_args()
    if args.source_db==args.target_db:parser.error('Source and target databases must differ.')
    app=create_app({'DB_NAME':args.target_db,'SECRET_KEY':secrets.token_hex(32)})
    cfg=app.config
    source=pymysql.connect(host=cfg['DB_HOST'],port=cfg['DB_PORT'],user=cfg['DB_USER'],password=cfg['DB_PASSWORD'],
        database=args.source_db,unix_socket=cfg['DB_SOCKET'],charset='utf8mb4',autocommit=False,cursorclass=pymysql.cursors.DictCursor)
    try:
        with source.cursor() as cursor:cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY',{})
        source.begin()
        with app.app_context():counts=migrate(source)
        source.rollback()
        print('Copied counts:',counts)
        print('Source unchanged. Run flask --app app check-db against the target before switching the web server.')
    finally:source.close()

if __name__=='__main__':main()
