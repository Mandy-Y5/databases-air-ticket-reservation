"""Copy the preceding v1/legacy schema into a NEW official Part 2 database.

Source uses a read-only transaction; target must be initialized and empty. No
source database or SQL identifier is interpolated from command-line input.
"""
import argparse,re,secrets
import pymysql
from app import create_app
from db import execute,one,transaction

TABLES=('airline','airport','airplane','customer','booking_agent','airline_staff','permission',
        'booking_agent_work_for','flight','ticket','purchases','purchase_agent_identity','legacy_flight_number')
EMPTY_CHECK='SELECT '+'+'.join('(SELECT COUNT(*) FROM '+t+')' for t in TABLES)+' AS n'


def preferred_number(code):
    text=str(code)
    if text.isdigit():return int(text)
    match=re.fullmatch(r'(MU|WP)(H?)([0-9]+)',text)
    if match:
        airline,historical,n=match.groups();n=int(n)
        return n+(1000 if airline=='MU' else 2000) if historical else n+(100 if airline=='WP' else 0)
    match=re.search(r'[0-9]+',text)
    return int(match.group()) if match else 1


def copy_records(data):
    """data uses the previous v1 field names; all writes are parameterized."""
    counts={};mapping={};used={}
    with transaction():
        if one(EMPTY_CHECK)['n']:raise ValueError('Target must be initialized and empty; no existing data was changed.')
        definitions=[
            ('airline','INSERT INTO airline(airline_name) VALUES(%(name)s)'),
            ('airport','INSERT INTO airport(airport_name,airport_city) VALUES(%(name)s,%(city)s)'),
            ('airplane','INSERT INTO airplane(airline_name,airplane_id,seats) VALUES(%(airline_name)s,%(id)s,%(seats)s)'),
            ('customer', '''INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_expiration,passport_country,date_of_birth)
VALUES(%(email)s,%(name)s,%(password)s,%(building_number)s,%(street)s,%(city)s,%(state)s,%(phone_number)s,%(passport_number)s,%(passport_expiration)s,%(passport_country)s,%(date_of_birth)s)'''),
            ('booking_agent','INSERT INTO booking_agent(email,password,booking_agent_id) VALUES(%(email)s,%(password)s,%(booking_agent_ID)s)'),
            ('airline_staff', '''INSERT INTO airline_staff(username,password,first_name,last_name,date_of_birth,airline_name)
VALUES(%(username)s,%(password)s,%(first_name)s,%(last_name)s,%(date_of_birth)s,%(airline_name)s)'''),
            ('staff_permission','INSERT INTO permission(username,permission_type) VALUES(%(username)s,%(permission)s)'),
            ('agent_works_for','INSERT INTO booking_agent_work_for(email,airline_name) VALUES(%(booking_agent_email)s,%(airline_name)s)')]
        for label,sql in definitions:
            for row in data.get(label,[]):execute(sql,row)
            counts[label]=len(data.get(label,[]))
        # Reserve genuine numeric IDs first, then translate legacy codes without collisions.
        for row in data.get('flight',[]):
            code=str(row['flight_num'])
            if code.isdigit():
                number=int(code)
                if not 0<number<=2147483647:raise ValueError('Flight number outside supported positive INT range.')
                mapping[(row['airline_name'],code)]=number;used.setdefault(row['airline_name'],set()).add(number)
        for original in data.get('flight',[]):
            row=dict(original);airline=row['airline_name'];code=str(row['flight_num']);key=(airline,code)
            if key not in mapping:
                number=max(1,preferred_number(code));taken=used.setdefault(airline,set())
                while number in taken:number+=1
                if number>2147483647:raise ValueError('Cannot allocate numeric flight key.')
                mapping[key]=number;taken.add(number)
            row['flight_num']=mapping[key]
            execute('''INSERT INTO flight(airline_name,flight_num,departure_airport,departure_time,arrival_airport,arrival_time,price,status,airplane_id)
VALUES(%(airline_name)s,%(flight_num)s,%(departure_airport)s,%(departure_time)s,%(arrival_airport)s,%(arrival_time)s,%(price)s,%(status)s,%(airplane_id)s)''',row)
            if not code.isdigit():execute('INSERT INTO legacy_flight_number VALUES(%(airline)s,%(code)s,%(number)s)',{'airline':airline,'code':code,'number':row['flight_num']})
        dates={r['ticket_id']:r['purchase_date'] for r in data.get('ticket_purchase',[])}
        agents={r['email']:r['booking_agent_ID'] for r in data.get('booking_agent',[])}
        for original in data.get('ticket',[]):
            row=dict(original);row['flight_num']=mapping[(row['airline_name'],str(row['flight_num']))]
            execute('INSERT INTO ticket VALUES(%(ticket_id)s,%(airline_name)s,%(flight_num)s)',row)
            if not row.get('customer_email'):raise ValueError('Legacy ticket lacks an owner; target rolled back.')
            agent=row.get('booking_agent_email')
            if agent is not None and agent not in agents:raise ValueError('Legacy assisting agent is missing; target rolled back.')
            row.update(purchase_date=dates.get(row['ticket_id']),booking_agent_id=agents.get(agent))
            execute('INSERT INTO purchases VALUES(%(ticket_id)s,%(customer_email)s,%(booking_agent_id)s,%(purchase_date)s)',row)
            if agent is not None:execute('INSERT INTO purchase_agent_identity VALUES(%(ticket_id)s,%(customer_email)s,%(booking_agent_email)s)',row)
        counts.update(flight=len(mapping),ticket=len(data.get('ticket',[])),purchases=len(data.get('ticket',[])))
    return counts


def read_source(source):
    def rows(sql):
        with source.cursor() as c:c.execute(sql);return list(c.fetchall())
    names={r['Field'] for r in rows('SHOW COLUMNS FROM airline')}
    if 'name' in names:
        return {name:rows('SELECT * FROM '+name) for name in
                ('airline','airport','airplane','customer','booking_agent','airline_staff','staff_permission','agent_works_for','flight','ticket','ticket_purchase')}
    flight_columns=rows('SHOW COLUMNS FROM flight')
    if any(r['Field']=='flight_num' and r['Type'].lower().startswith('int') for r in flight_columns):
        raise ValueError('Source already uses official numeric flight keys. Use a full database backup/restore, not the legacy converter.')
    # Compatibility for the older pasted-schema build, with a UNIQUE numeric agent ID.
    data={
        'airline':rows('SELECT airline_name AS name FROM airline'),
        'airport':rows('SELECT airport_name AS name,airport_city AS city FROM airport'),
        'airplane':rows('SELECT airline_name,airplane_id AS id,seats FROM airplane'),
        'customer':rows('SELECT * FROM customer'),
        'booking_agent':rows('SELECT email,password,booking_agent_id AS booking_agent_ID FROM booking_agent'),
        'airline_staff':rows('SELECT * FROM airline_staff'),
        'staff_permission':rows('SELECT username,permission_type AS permission FROM permission'),
        'agent_works_for':rows('SELECT email AS booking_agent_email,airline_name FROM booking_agent_work_for'),
        'flight':rows('SELECT * FROM flight'),
        'ticket':rows('''SELECT t.*,p.customer_email,b.email AS booking_agent_email FROM ticket t
JOIN purchases p ON p.ticket_id=t.ticket_id LEFT JOIN booking_agent b ON b.booking_agent_id=p.booking_agent_id'''),
        'ticket_purchase':rows('SELECT ticket_id,purchase_date FROM purchases')}
    ids=[r['booking_agent_ID'] for r in data['booking_agent']]
    if len(set(ids))!=len(ids):raise ValueError('Legacy numeric agent IDs are ambiguous; migrate the email-linked v1 source instead.')
    return data


def migrate(source):return copy_records(read_source(source))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-db',required=True);parser.add_argument('--target-db',required=True)
    args=parser.parse_args()
    if args.source_db==args.target_db:parser.error('Source and target databases must differ.')
    app=create_app({'DB_NAME':args.target_db,'SECRET_KEY':secrets.token_hex(32)});cfg=app.config
    source=pymysql.connect(host=cfg['DB_HOST'],port=cfg['DB_PORT'],user=cfg['DB_USER'],password=cfg['DB_PASSWORD'],database=args.source_db,
        unix_socket=cfg['DB_SOCKET'],charset='utf8mb4',autocommit=False,cursorclass=pymysql.cursors.DictCursor)
    try:
        with source.cursor() as c:c.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        source.begin()
        with app.app_context():counts=migrate(source)
        source.rollback();print('Copied:',counts);print('Source unchanged. Validate check-db before switching the server.')
    finally:source.close()

if __name__=='__main__':main()
