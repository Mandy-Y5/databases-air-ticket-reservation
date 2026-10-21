"""Non-destructive schema initializer and fictional rolling-date demo fixture."""
from datetime import timedelta
from pathlib import Path
import click
import csv
from datetime import datetime
from decimal import Decimal,InvalidOperation
from werkzeug.security import generate_password_hash
from .auth import now,stamp
from .db import get_db,run,one,transaction


def initialize(app):
    engine=app.config['DB_ENGINE']
    path=Path(app.root_path).parent/'sql'/f'schema_{engine}.sql'
    script=path.read_text()
    db=get_db()
    if engine=='sqlite':
        db.executescript(script)
    else:
        # Schema files contain only semicolon-delimited DDL and line comments.
        script='\n'.join(line for line in script.splitlines() if not line.lstrip().startswith('--'))
        for statement in script.split(';'):
            if statement.strip():
                run(statement)


def seed():
    if one('SELECT name FROM airline LIMIT 1'):
        raise click.ClickException('Database already has airline data. Demo seeding is only allowed on an empty initialized schema.')
    password=generate_password_hash('DemoPass123!')
    current=now()
    with transaction():
        for airline in ('China Eastern','Demo Air'):
            run('INSERT INTO airline(name) VALUES(:a)',{'a':airline})
            for id,seats in [(1,8),(2,2)]:
                run('INSERT INTO airplane(airline_name,id,seats) VALUES(:a,:id,:seats)',{'a':airline,'id':id,'seats':seats})
        for code,city in [('PVG','Shanghai'),('JFK','New York'),('LAX','Los Angeles'),('SFO','San Francisco')]:
            run('INSERT INTO airport(name,city) VALUES(:n,:c)',{'n':code,'c':city})
            for a in ('China Eastern','Demo Air'):
                run('INSERT INTO airline_airport VALUES(:a,:n)',{'a':a,'n':code})
        for email,name in [('alice@example.com','Alice Chen'),('bob@example.com','Bob Wang')]:
            run('''INSERT INTO customer(email,name,password,building_number,street,city,state,phone_number,passport_number,passport_expiration,passport_country,date_of_birth)
            VALUES(:email,:name,:p,'100','Century Avenue','Shanghai','Shanghai','13800000000',:passport,'2036-12-31','China','2000-01-01')''',
            {'email':email,'name':name,'p':password,'passport':'DEMO-'+name.split()[0]})
        for email,id in [('agent@example.com',1001),('unassigned@example.com',1002),('other-agent@example.com',1003)]:
            run('INSERT INTO booking_agent VALUES(:email,:p,:id)',{'email':email,'p':password,'id':id})
        for email,airline in [('agent@example.com','China Eastern'),('other-agent@example.com','Demo Air')]:
            run('INSERT INTO agent_works_for VALUES(:e,:a)',{'e':email,'a':airline})
        for username,airline,permissions in [('admin','China Eastern',['Admin','Operator']),('operator','China Eastern',['Operator']),('staff','China Eastern',[]),('otheradmin','Demo Air',['Admin','Operator'])]:
            run("INSERT INTO airline_staff VALUES(:u,:p,'Demo','Staff','1990-01-01',:a)",{'u':username,'p':password,'a':airline})
            for permission in permissions:
                run('INSERT INTO staff_permission VALUES(:u,:p)',{'u':username,'p':permission})
        # Every month has historical purchases and completed journeys for reports.
        for i in range(12):
            departure=current-timedelta(days=10+27*i)
            run('''INSERT INTO flight VALUES('China Eastern',:n,'PVG',:d,:dest,:a,:p,'completed',1)''',
                {'n':f'H{i+1:03}','d':stamp(departure),'dest':['JFK','LAX','SFO'][i%3],'a':stamp(departure+timedelta(hours=12)),'p':str(300+i*20)})
            for j in range(2):
                insert_demo_ticket('China Eastern',f'H{i+1:03}', ['alice@example.com','bob@example.com'][j],
                    'agent@example.com' if (i+j)%2 else None,departure-timedelta(days=2),300+i*20)
        for airline,prefix in [('China Eastern','MU'),('Demo Air','DA')]:
            for i in range(1,6):
                departure=(current+timedelta(days=i*2)).replace(hour=10,minute=0,second=0)
                run('INSERT INTO flight VALUES(:a,:n,:src,:d,:dst,:arr,:price,\'upcoming\',:plane)',
                    {'a':airline,'n':f'{prefix}{100+i}','src':'PVG' if i%2 else 'JFK','d':stamp(departure),'dst':'JFK' if i%2 else 'PVG',
                    'arr':stamp(departure+timedelta(hours=12)),'price':str(500+i*40),'plane':2 if i==5 else 1})
            insert_demo_ticket(airline,f'{prefix}101','alice@example.com','agent@example.com' if prefix=='MU' else 'other-agent@example.com',current-timedelta(days=1),540)
            insert_demo_ticket(airline,f'{prefix}105','bob@example.com',None,current-timedelta(days=2),700)
        # Independent airline history verifies isolation in reports and manifests.
        departure=current-timedelta(days=6)
        run("INSERT INTO flight VALUES('Demo Air','DA900','JFK',:d,'LAX',:a,999,'completed',1)",{'d':stamp(departure),'a':stamp(departure+timedelta(hours=4))})
        insert_demo_ticket('Demo Air','DA900','alice@example.com','other-agent@example.com',current-timedelta(days=8),999)


def insert_demo_ticket(airline,number,customer,agent,date,price):
    n=one('SELECT next_ticket FROM app_lock WHERE id=1')['next_ticket']
    run('UPDATE app_lock SET next_ticket=:n WHERE id=1',{'n':n+1})
    run('INSERT INTO ticket VALUES(:n,:a,:f,:c,:b)',{'n':n,'a':airline,'f':number,'c':customer,'b':agent})
    run('INSERT INTO ticket_sale VALUES(:n,:d,:p,:c)',{'n':n,'d':stamp(date),'p':str(price),'c':str(round(price*.1,2) if agent else 0)})


def register_commands(app):
    @app.cli.command('init-db')
    def init_db():
        """Create tables in an empty database. Never drops existing tables."""
        initialize(app)
        click.echo('Schema initialized. Run seed-demo for fictional demo data.')

    @app.cli.command('seed-demo')
    def seed_demo():
        """Populate an initialized empty database. Never overwrites real data."""
        seed()
        click.echo('Demo ready. All passwords: DemoPass123!; agent ID: 1001; admin username: admin.')

    @app.cli.command('check-db')
    def check_db():
        """Detect missing sale metadata or ticket-counter collisions after data import."""
        missing=one('SELECT COUNT(*) AS n FROM ticket t LEFT JOIN ticket_sale s ON s.ticket_id=t.ticket_id WHERE s.ticket_id IS NULL')['n']
        max_id=one('SELECT COALESCE(MAX(ticket_id),0) AS n FROM ticket')['n']
        counter=one('SELECT next_ticket FROM app_lock WHERE id=1')['next_ticket']
        if missing or counter<=max_id:
            raise click.ClickException(f'Incomplete import: {missing} tickets lack ticket_sale rows; next_ticket={counter}, max ticket={max_id}. See SCHEMA.md.')
        click.echo('All tickets have sale metadata; ticket counter is safe.')

    @app.cli.command('import-sales')
    @click.argument('csv_path',type=click.Path(exists=True,dir_okay=False,path_type=Path))
    def import_sales(csv_path):
        """Import factual sale metadata for existing tickets; no guessed timestamps."""
        records=list(csv.DictReader(csv_path.open(newline='',encoding='utf-8-sig')))
        if not records:
            raise click.ClickException('CSV has no sale records.')
        expected={'ticket_id','purchased_at','paid_price','commission'}
        if set(records[0])!=expected:
            raise click.ClickException('Headers must be ticket_id,purchased_at,paid_price,commission.')
        with transaction():
            from .db import lock_suffix
            one('SELECT next_ticket FROM app_lock WHERE id=1'+lock_suffix())
            for record in records:
                try:
                    ticket=int(record['ticket_id'])
                    date=datetime.strptime(record['purchased_at'],'%Y-%m-%d %H:%M:%S')
                    price=Decimal(record['paid_price']);commission=Decimal(record['commission'])
                    if not all(v.is_finite() and 0<=v<=Decimal('99999999.99') and v==v.quantize(Decimal('.01')) for v in [price,commission]):
                        raise ValueError('Invalid monetary fields.')
                except (ValueError,InvalidOperation,TypeError) as exc:
                    raise click.ClickException('Invalid CSV row: dates must be UTC timestamps and monetary fields nonnegative with at most two decimals.') from exc
                t=one('SELECT * FROM ticket WHERE ticket_id=:t',{'t':ticket})
                if not t or one('SELECT ticket_id FROM ticket_sale WHERE ticket_id=:t',{'t':ticket}):
                    raise click.ClickException('Every row must reference an existing ticket without sale metadata.')
                if (t['booking_agent_email'] is None and commission!=0) or commission>price:
                    raise click.ClickException('Direct-sale commission must be zero; agent commission must not exceed sale price.')
                run('INSERT INTO ticket_sale VALUES(:t,:d,:p,:c)',{'t':ticket,'d':stamp(date),'p':str(price),'c':str(commission)})
            max_id=one('SELECT COALESCE(MAX(ticket_id),0) AS n FROM ticket')['n']
            counter=one('SELECT next_ticket FROM app_lock WHERE id=1')['next_ticket']
            run('UPDATE app_lock SET next_ticket=:n WHERE id=1',{'n':max(counter,max_id+1)})
        click.echo(f'Imported {len(records)} sale records. Run check-db to confirm completeness.')
