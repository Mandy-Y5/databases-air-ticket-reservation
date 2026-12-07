from datetime import timedelta
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
import hashlib
import pytest
from conftest import login,post
from db import execute,one,transaction
from queries import Q
from services import today,now


def test_schema_seed_real_mysql_counts(app):
    with app.app_context():
        assert one('SELECT VERSION() AS version')['version']
        tables=execute('SHOW TABLES');assert len(tables)==16
        for sql,n in [('SELECT COUNT(*) AS n FROM airline',2),('SELECT COUNT(*) AS n FROM airport',5),('SELECT COUNT(*) AS n FROM airplane',6),('SELECT COUNT(*) AS n FROM flight',24),('SELECT COUNT(*) AS n FROM customer',6),('SELECT COUNT(*) AS n FROM booking_agent',3),('SELECT COUNT(*) AS n FROM purchases',60)]:assert one(sql)['n']==n
        assert one(Q['customer_user'],{'identity':'alice@example.com'})['password']==hashlib.md5(b'password123').hexdigest()


def test_public_search_and_status(client,app):
    assert client.get('/').status_code==200
    with app.app_context():
        f=one(Q['own_flight'],{'airline':'China Eastern','number':'101'})
    date=f['departure_time'].date().isoformat()
    body=client.get('/?source=Shanghai&destination=JFK&date='+date).data
    assert b'>101<' in body and b'>102<' not in body and b'>1001<' not in body
    assert b'>101<' in client.get('/status?number=101&date='+date).data
    assert b'>101<' not in client.get('/?source=%27%20OR%201%3D1--&destination=JFK&date='+date).data


def test_required_filters_and_browse(client):
    assert b'View all upcoming flights' in client.get('/').data
    for query in ['source=PVG','destination=JFK','date=2030-01-01','source=PVG&destination=JFK',
                  'source=PVG&date=2030-01-01','destination=JFK&date=2030-01-01',
                  'source=+&destination=JFK&date=2030-01-01','source=&destination=&date=']:
        body=client.get('/?'+query).data
        assert b'aria-invalid="true"' in body and b'flight-results' not in body
    for query in ['number=101','number=101&airline=China+Eastern','date=2030-01-01','number=&date=']:
        assert b'aria-invalid="true"' in client.get('/status?'+query).data
    assert b'aria-invalid="true"' in client.get('/status?date=2030-01-01&number='+'9'*4500).data


def test_status_arrival_day_and_airline_filter(client,app):
    with app.app_context():
        execute("UPDATE flight SET arrival_time=DATE_ADD(departure_time,INTERVAL 1 DAY) WHERE flight_num=1001")
        day=one("SELECT DATE(arrival_time) AS d FROM flight WHERE flight_num=1001")['d']
    url='/status?number=1001&date='+str(day)
    assert b'Arrived' in client.get(url).data
    assert b'1 result found' in client.get(url+'&airline=China+Eastern').data
    assert b'No matching flights' in client.get(url+'&airline=Waypoint+Air').data


def test_auth_inline_errors_csrf_session_and_logout(client):
    assert client.post('/auth/login',data={}).status_code==400
    assert login(client,password='bad').status_code==401
    assert b'The email or password' in login(client,password='bad').data
    assert login(client,identity="' OR 1=1 --").status_code==401
    assert login(client).status_code==302
    with client.session_transaction() as s:assert s['role']=='customer' and s['email']=='alice@example.com'
    assert client.get('/customer/home').status_code==200
    assert post(client,'/auth/logout').status_code==302
    assert b'You\xe2\x80\x99re all signed out' in client.get('/auth/goodbye').data
    assert client.get('/customer/home').status_code==302


def customer_fields():
    return {'role':'customer','email':'fresh@example.com','password':'password123','name':'Fresh Person','building_number':'10','street':'Yangsi Road','city':'Shanghai','state':'Shanghai','phone_number':'13800000000','passport_number':'FAKE123','passport_expiration':'2036-01-01','passport_country':'China','date_of_birth':'2000-01-01'}


def test_customer_registration_and_duplicate_inline(client,app):
    data=customer_fields()
    assert post(client,'/auth/register',data).status_code==302
    r=post(client,'/auth/register',data);assert r.status_code==400 and b'already registered' in r.data
    assert post(client,'/auth/register',dict(data,email='bad')).status_code==400
    assert post(client,'/auth/register',dict(data,email='next@example.com',passport_expiration='2000-01-01')).status_code==400
    assert login(client,identity='fresh@example.com').status_code==302


def test_agent_and_staff_registration_no_grants(client,app):
    assert post(client,'/auth/register',{'role':'agent','email':'freshagent@example.com','password':'password123','booking_agent_id':'2001','airline':'China Eastern'}).status_code==302
    assert post(client,'/auth/register',{'role':'agent','email':'dup@example.com','password':'password123','booking_agent_id':'1001'}).status_code==302
    assert post(client,'/auth/register',{'role':'staff','username':'freshstaff@example.com','password':'password123','first_name':'New','last_name':'Staff','date_of_birth':'2000-01-01','airline':'China Eastern','permissions':['Admin']}).status_code==302
    with app.app_context():
        assert not execute(Q['permissions'],{'identity':'freshstaff@example.com'})
        assert not one(Q['agent_assignment'],{'identity':'freshagent@example.com','airline':'China Eastern'})


def test_customer_purchase_forced_identity_price_and_atomicity(client,app):
    login(client)
    assert client.get('/customer/purchase?airline=China+Eastern&number=101').status_code==200
    r=post(client,'/customer/purchase',{'airline':'China Eastern','number':'101','customer':'bob@example.com','price':'0.01','agent_id':'1001'})
    assert r.status_code==302
    with app.app_context():
        row=one('SELECT t.*,p.customer_email,p.booking_agent_email,p.purchase_date,f.price FROM purchase_details p JOIN ticket t ON t.ticket_id=p.ticket_id JOIN flight f ON f.airline_name=t.airline_name AND f.flight_num=t.flight_num ORDER BY p.ticket_id DESC LIMIT 1')
        assert row['customer_email']=='alice@example.com' and row['booking_agent_email'] is None and row['price']==Decimal('695')
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==61 and one('SELECT COUNT(*) AS n FROM purchases')['n']==61


def test_agent_purchase_scope_and_existing_customer(client,app):
    login(client,'agent','agent@example.com')
    assert post(client,'/agent/purchase',{'airline':'Waypoint Air','number':'201','customer':'alice@example.com'}).status_code==403
    r=post(client,'/agent/purchase',{'airline':'China Eastern','number':'101','customer':'absent@example.com'})
    assert r.status_code==400 and b'must register' in r.data
    assert post(client,'/agent/purchase',{'airline':'China Eastern','number':'101','customer':'bob@example.com'}).status_code==302
    with app.app_context():
        assert one('SELECT booking_agent_email FROM purchase_details ORDER BY ticket_id DESC LIMIT 1')['booking_agent_email']=='agent@example.com'


def test_unassigned_agent_cannot_book(client):
    login(client,'agent','newagent@example.com')
    assert post(client,'/agent/purchase',{'airline':'China Eastern','number':'101','customer':'alice@example.com'}).status_code==403


def test_past_cancelled_and_sold_out(client,app):
    login(client)
    assert post(client,'/customer/purchase',{'airline':'China Eastern','number':'1001'}).status_code==400
    assert post(client,'/customer/purchase',{'airline':'China Eastern','number':'103'}).status_code==302
    assert post(client,'/customer/purchase',{'airline':'China Eastern','number':'103'}).status_code==400
    with app.app_context():assert one(Q['count_sold'],{'airline':'China Eastern','number':'103'})['sold']==2


def test_concurrent_last_seat(app):
    clients=[app.test_client(),app.test_client()]
    for c,name in zip(clients,['alice','bob']):login(c,identity=name+'@example.com')
    def purchase(c):return post(c,'/customer/purchase',{'airline':'China Eastern','number':'103'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(purchase,clients))
    assert sorted(results)==[302,400]
    with app.app_context():
        assert one(Q['count_sold'],{'airline':'China Eastern','number':'103'})['sold']==2
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==61
        assert one('SELECT COUNT(*) AS n FROM purchases')['n']==61


def test_failed_booking_rollback_no_orphans(client,app):
    login(client,'agent','newagent@example.com')
    post(client,'/agent/purchase',{'airline':'China Eastern','number':'101','customer':'bob@example.com'})
    with app.app_context():
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==60
        assert one('SELECT COUNT(*) AS n FROM purchases')['n']==60


@pytest.mark.parametrize('role,identity,code',[('customer','alice@example.com',403),('agent','agent@example.com',403),('staff','staff@ce.example',403),('staff','operator@ce.example',403),('staff','admin@ce.example',200)])
def test_admin_guard_all_management_routes(client,role,identity,code):
    login(client,role,identity)
    for path in ['/staff/flights/new','/staff/airplanes','/staff/airports','/staff/permissions','/staff/agent-access']:
        assert client.get(path).status_code==code
    assert post(client,'/staff/airplanes',{'plane':'90','seats':'100'}).status_code==(302 if code==200 else code)


def test_operator_guard_and_own_airline(client,app):
    login(client,'staff','staff@ce.example')
    assert post(client,'/staff/flights/status',{'number':'101','status':'Delayed'}).status_code==403
    login(client,'staff','operator@ce.example')
    assert post(client,'/staff/flights/status',{'number':'201','status':'Delayed','airline':'Waypoint Air'}).status_code==404
    assert post(client,'/staff/flights/status',{'number':'101','status':'evil'}).status_code==400
    assert post(client,'/staff/flights/status',{'number':'101','status':'Delayed'}).status_code==302
    with app.app_context():assert one(Q['own_flight'],{'airline':'China Eastern','number':'101'})['status']=='Delayed'


def test_admin_create_and_validation(client,app):
    login(client,'staff','admin@ce.example')
    future=now()+timedelta(days=12)
    data={'number':'900','source':'PVG','destination':'LAX','departure':future.strftime('%Y-%m-%dT%H:%M'),'arrival':(future+timedelta(hours=12)).strftime('%Y-%m-%dT%H:%M'),'price':'456.78','plane':'1','status':'Upcoming','airline':'Waypoint Air'}
    for change in [{'plane':'99'},{'price':'-1'},{'price':'1.001'},{'arrival':data['departure']},{'destination':'PVG'},{'status':'bad'}]:assert post(client,'/staff/flights/new',dict(data,**change)).status_code==400
    assert post(client,'/staff/flights/new',data).status_code==302
    assert post(client,'/staff/flights/new',data).status_code==400
    with app.app_context():
        assert one(Q['own_flight'],{'airline':'China Eastern','number':'900'})
        assert not one(Q['own_flight'],{'airline':'Waypoint Air','number':'900'})


def test_admin_airplane_airport_assignments_grants(client,app):
    login(client,'staff','admin@ce.example')
    assert post(client,'/staff/airplanes',{'plane':'4','seats':'100','airline':'Waypoint Air'}).status_code==302
    assert post(client,'/staff/airplanes',{'plane':'4','seats':'100'}).status_code==400
    assert post(client,'/staff/airports',{'name':'SFO','city':'San Francisco'}).status_code==302
    assert post(client,'/staff/airports',{'name':'SFO','city':'San Francisco'}).status_code==400
    assert post(client,'/staff/agent-access',{'email':'none@example.com'}).status_code==400
    assert post(client,'/staff/agent-access',{'email':'newagent@example.com'}).status_code==302
    assert post(client,'/staff/agent-access',{'email':'newagent@example.com'}).status_code==302
    assert post(client,'/staff/permissions',{'target':'staff@ce.example','permissions':['Operator','Admin']}).status_code==302
    assert post(client,'/staff/permissions',{'target':'staff@wa.example','permissions':['Admin']}).status_code==403
    assert post(client,'/staff/permissions',{'target':'staff@ce.example','permissions':['Owner']}).status_code==400
    with app.app_context():
        assert one(Q['own_plane'],{'airline':'China Eastern','plane':4})
        assert not one(Q['own_plane'],{'airline':'Waypoint Air','plane':4})
        assert one(Q['agent_assignment'],{'airline':'China Eastern','identity':'newagent@example.com'})


def test_grant_rechecked_for_existing_session(app):
    staff=app.test_client();admin=app.test_client()
    login(staff,'staff','staff@ce.example');login(admin,'staff','admin@ce.example')
    assert post(staff,'/staff/flights/status',{'number':'101','status':'Delayed'}).status_code==403
    post(admin,'/staff/permissions',{'target':'staff@ce.example','permissions':['Operator']})
    assert post(staff,'/staff/flights/status',{'number':'101','status':'Delayed'}).status_code==302


@pytest.mark.parametrize('role,identity,paths',[('customer','alice@example.com',['/customer/home','/customer/flights?view=past','/customer/spending','/customer/spending?month=2026-01','/customer/spending?start=2020-01-01&end=2030-01-01']),('agent','agent@example.com',['/agent/home','/agent/flights','/agent/commission','/agent/commission?start=2020-01-01&end=2030-01-01','/agent/customers']),('staff','admin@ce.example',['/staff/home','/staff/flights','/staff/flights?view=past','/staff/flights?view=current','/staff/flights/101/passengers','/staff/reports','/staff/revenue','/staff/destinations','/staff/agents','/staff/customers?customer=alice@example.com'])])
def test_every_role_page_and_reports(client,role,identity,paths):
    login(client,role,identity)
    for path in paths:assert client.get(path).status_code==200,path
    path='/customer/spending' if role=='customer' else '/agent/commission' if role=='agent' else '/staff/reports'
    assert client.get(path+'?start=2026-10-01').status_code==400
    assert client.get(path+'?start=2026-10-10&end=2026-10-01').status_code==400


def test_exact_aggregate_results_and_airline_boundaries(app):
    with app.app_context():
        p={'identity':'admin@ce.example','role':'staff','airline':'China Eastern','agent_id':None,'start':'2000-01-01','end':'2099-01-01','now':now(),'customer':'alice@example.com'}
        rows=execute(Q['sales'],p)
        assert len(rows)==30 and sum(r['price'] for r in rows)==Decimal('19985')
        revenue={r['name']:r['value'] for r in execute(Q['revenue'],p)}
        assert revenue=={'Direct':Decimal('7565'),'Agent-assisted':Decimal('12420')}
        assert [r['name'] for r in execute(Q['top_agents_tickets'],p)]==['agent@example.com']
        p.update(role='agent',identity='agent@example.com',agent_id=1001)
        rows=execute(Q['sales'],p);assert len(rows)==19 and sum(r['commission'] for r in rows)==Decimal('1242')
        hist=execute(Q['customer_history'],p);assert all(r['flight_num'] in {101,102,103,200,*range(1001,1009)} for r in hist)


def test_manifest_and_customer_privacy(client):
    login(client)
    assert b'bob@example.com' not in client.get('/customer/flights?view=all').data
    assert client.get('/staff/flights/101/passengers').status_code==403
    login(client,'staff','admin@ce.example')
    assert client.get('/staff/flights/201/passengers').status_code==404
    r=client.get('/staff/flights?view=all&start=2020-01-01&end=2030-01-01')
    assert b'>201<' not in r.data
    assert b'admin@wa.example' not in client.get('/staff/permissions').data


def test_parameter_binding_and_escaped_output(client,app):
    login(client,'staff','admin@ce.example')
    assert post(client,'/staff/airports',{'name':'ZZZ','city':'<script>alert(1)</script>'}).status_code==302
    body=client.get('/staff/airports').data
    assert b'&lt;script&gt;alert(1)&lt;/script&gt;' in body and b'<script>alert(1)</script>' not in body
    assert post(client,'/staff/permissions',{'target':"' OR 1=1 --",'permissions':['Admin']}).status_code==403


def test_protected_routes_redirect_anonymous(client):
    for path in ['/customer/home','/customer/flights','/customer/spending','/agent/home','/agent/flights','/agent/commission','/agent/customers','/staff/home','/staff/flights','/staff/reports','/staff/permissions']:
        assert client.get(path).status_code==302


def test_staff_airline_refreshed_from_database_not_session(client):
    login(client,'staff','admin@ce.example')
    with client.session_transaction() as s:s['airline_name']='Waypoint Air'
    body=client.get('/staff/flights').data
    assert b'>101<' in body and b'>201<' not in body
    with client.session_transaction() as s:assert s['airline_name']=='China Eastern'


def test_admin_does_not_implicitly_confer_operator(client,app):
    with app.app_context():execute(Q['grant'],{'target':'staff@ce.example','permission':'Admin'})
    login(client,'staff','staff@ce.example')
    assert client.get('/staff/airplanes').status_code==200
    assert post(client,'/staff/flights/status',{'number':'101','status':'Delayed'}).status_code==403


def test_write_failure_rolls_back_ticket_and_purchase(client,app,monkeypatch):
    import services
    import pymysql
    original=services.execute
    def fail(sql,params=None):
        if sql==Q['insert_purchase']:raise pymysql.err.IntegrityError(1452,'Simulated purchase write failure')
        return original(sql,params)
    login(client)
    monkeypatch.setattr(services,'execute',fail)
    assert post(client,'/customer/purchase',{'airline':'China Eastern','number':'101'}).status_code==409
    with app.app_context():
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==60
        assert one('SELECT COUNT(*) AS n FROM purchases')['n']==60


def test_teacher_agent_three_credentials_and_duplicate_id_isolation(client,app):
    assert login(client,'agent','agent@example.com',agent_id='999').status_code==401
    assert post(client,'/auth/login',{'role':'agent','email':'agent@example.com','password':'password123'}).status_code==401
    assert post(client,'/auth/register',{'role':'agent','email':'sameid@example.com','password':'password123','booking_agent_id':'1001'}).status_code==302
    with app.app_context():execute(Q['assign_agent'],{'email':'sameid@example.com','airline':'China Eastern'})
    assert login(client,'agent','sameid@example.com',agent_id='1001').status_code==302
    assert post(client,'/agent/purchase',{'airline':'China Eastern','number':'101','customer':'bob@example.com'}).status_code==302
    with app.app_context():
        p={'identity':'sameid@example.com','role':'agent','agent_id':1001,'airline':'','start':'2000-01-01','end':'2099-01-01','now':now()}
        rows=execute(Q['sales'],p);assert len(rows)==1 and rows[0]['booking_agent_email']=='sameid@example.com'
        p['identity']='agent@example.com';assert len(execute(Q['sales'],p))==19


def test_teacher_plain_staff_username(client):
    data={'role':'staff','username':'plain_staff','password':'password123','first_name':'Plain','last_name':'Staff','date_of_birth':'2000-01-01','airline':'China Eastern'}
    assert post(client,'/auth/register',data).status_code==302
    assert login(client,'staff','plain_staff').status_code==302
    assert client.get('/staff/home').status_code==200
    assert client.get('/staff/permissions').status_code==403


def test_public_status_with_date_and_staff_status_counts(client,app):
    with app.app_context():
        day=str(one("SELECT DATE(departure_time) AS d FROM flight WHERE flight_num=200")['d'])
    assert b'>200<' in client.get('/status?airline=China+Eastern&number=200&date='+day).data
    assert b'In progress' in client.get('/status?airline=China+Eastern&number=200&date='+day).data
    login(client,'staff','staff@ce.example')
    assert b'Flight status breakdown' in client.get('/staff/reports').data
    with app.app_context():
        rows=execute(Q['status_counts'],{'airline':'China Eastern','start':'2000-01-01','end':'2099-01-01'})
        assert sum(r['value'] for r in rows)==12
        assert {r['name']:r['value'] for r in rows}['Delayed']==1


def test_official_core_keys_and_columns(app):
    with app.app_context():
        assert set(r['Field'] for r in execute('SHOW COLUMNS FROM ticket'))=={'ticket_id','airline_name','flight_num'}
        assert [r['Column_name'] for r in execute("SHOW INDEX FROM purchases WHERE Key_name='PRIMARY'")]==['ticket_id','customer_email']
        assert one("SELECT DATA_TYPE AS kind FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='flight' AND COLUMN_NAME='flight_num'")['kind']=='int'
        assert one("SELECT COUNT(*) AS n FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='booking_agent' AND COLUMN_NAME='booking_agent_id' AND NON_UNIQUE=0")['n']==0
        assert one("SELECT COUNT(*) AS n FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE()")['n']==17


def test_supplied_project2_import_accounts_results_and_unknown_dates(client,app):
    from conftest import RESET
    from project2_import import import_project2
    with app.app_context():
        for sql in RESET.split(';'):
            if sql.strip():execute(sql)
        counts=import_project2()
        assert counts['flight']==5 and counts['ticket']==6
        assert [r['flight_num'] for r in execute("SELECT flight_num FROM flight WHERE status='upcoming' ORDER BY departure_time")]==[587,588]
        assert [r['flight_num'] for r in execute("SELECT flight_num FROM flight WHERE status='delayed'")]==[590]
        assert execute("SELECT c.name FROM customer c WHERE EXISTS(SELECT 1 FROM purchases p WHERE p.customer_email=c.email AND p.booking_agent_id IS NOT NULL)")==[{'name':'Brian Wang'}]
        assert [r['airplane_id'] for r in execute("SELECT airplane_id FROM airplane WHERE airline_name='China Eastern' ORDER BY airplane_id")]==[1,2]
        assert one('SELECT COUNT(*) AS n FROM purchases WHERE purchase_date IS NULL')['n']==6
        with pytest.raises(ValueError):import_project2()
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==6
        # Move this fixture before the first dashboard refresh advances expired flights.
        future=now()+timedelta(days=10)
        execute('UPDATE flight SET departure_time=%(future)s,arrival_time=%(arrival)s WHERE flight_num=%(number)s',{'future':future,'arrival':future+timedelta(hours=15),'number':'587'})
    for role,identity,password,home in [
        ('customer','alice.chen@example.com','AliceDemo123!','/customer/home'),
        ('agent','agent@example.com','AgentDemo123!','/agent/home'),
        ('staff','staff01','StaffDemo123!','/staff/home')]:
        assert login(client,role,identity,password).status_code==302
        assert client.get(home).status_code==200
    assert client.get('/staff/permissions').status_code==200
    assert login(client,'staff','staff02','StaffDemo456!').status_code==302
    assert client.get('/staff/permissions').status_code==403
    assert login(client,'customer','alice.chen@example.com','wrong').status_code==401
    assert login(client,'customer','alice.chen@example.com','AliceDemo123!').status_code==302
    assert b'Unknown' in client.get('/customer/flights?view=all').data
    with app.app_context():
        assert execute(Q['sales'],{'role':'customer','identity':'alice.chen@example.com','airline':'','start':'2000-01-01','end':'2099-01-01'})==[]
        assert len(execute(Q['customer_history'],{'airline':'China Eastern','customer':'alice.chen@example.com','now':now()}))==1
    assert b'>587<' in client.get('/').data
    assert b'You already have a ticket for this flight.' in post(client,'/customer/purchase',{'airline':'China Eastern','number':'587'}).data
    post(client,'/auth/logout')
    assert post(client,'/auth/register',customer_fields()).status_code==302
    assert login(client,identity='fresh@example.com').status_code==302
    assert post(client,'/customer/purchase',{'airline':'China Eastern','number':'587'}).status_code==302
    with app.app_context():
        new_id=one('SELECT MAX(ticket_id) AS n FROM ticket')['n']
        assert new_id>6
        assert one('SELECT purchase_date FROM purchases WHERE ticket_id=%(id)s',{'id':new_id})['purchase_date']==today()


def test_project2_import_rolls_back_failure(app,monkeypatch):
    from conftest import RESET
    import migrate_legacy
    with app.app_context():
        for sql in RESET.split(';'):
            if sql.strip():execute(sql)
        original=migrate_legacy.execute
        def failing(sql,params=None):
            if sql.startswith('INSERT INTO purchases'):raise RuntimeError('Simulated metadata failure')
            return original(sql,params)
        monkeypatch.setattr(migrate_legacy,'execute',failing)
        with pytest.raises(RuntimeError):__import__('project2_import').import_project2()
        assert one('SELECT COUNT(*) AS n FROM airline')['n']==0
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==0


def test_official_core_table_names(app):
    with app.app_context():
        tables={r['Tables_in_'+app.config['DB_NAME']] for r in execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")}
        official={'airline','airline_staff','permission','airplane','airport','booking_agent','booking_agent_work_for','customer','flight','ticket','purchases'}
        assert official<=tables
        assert not {'ticket_purchase','staff_permission','agent_works_for'} & tables


def test_part3_staff_default_upcoming_window_and_optional_views(client,app):
    login(client,'staff','admin@ce.example')
    with app.app_context():
        later=now()+timedelta(days=40)
        execute('UPDATE flight SET departure_time=%(start)s,arrival_time=%(end)s WHERE airline_name=%(airline)s AND flight_num=%(number)s',
                {'start':later,'end':later+timedelta(hours=12),'airline':'China Eastern','number':'103'})
    body=client.get('/staff/flights').data
    assert b'>101<' in body and b'>102<' in body
    assert all(number not in body for number in [b'>200<',b'>1001<',b'>103<',b'>201<'])
    all_flights = client.get('/staff/flights?view=all').data
    assert all(number in all_flights for number in [b'>200<', b'>1001<', b'>103<'])
    assert b'>200<' in client.get('/staff/flights?view=current').data
    assert b'>1001<' in client.get('/staff/flights?view=past').data
    assert b'>103<' in client.get('/staff/flights?start='+str(today())+'&end='+str(today()+timedelta(days=70))).data


def test_part3_create_form_lists_next30_own_flights_and_keeps_list_on_error(client,app):
    login(client,'staff','admin@ce.example')
    with app.app_context():
        later=now()+timedelta(days=40)
        execute('UPDATE flight SET departure_time=%(start)s,arrival_time=%(end)s WHERE airline_name=%(airline)s AND flight_num=%(number)s',
                {'start':later,'end':later+timedelta(hours=12),'airline':'China Eastern','number':'103'})
    for response in [client.get('/staff/flights/new?airline=Waypoint+Air'),post(client,'/staff/flights/new',{})]:
        assert response.status_code in (200,400)
        assert b'Upcoming flights' in response.data and b'next 30 days' in response.data
        assert b'>101<' in response.data and b'>102<' in response.data
        assert all(number not in response.data for number in [b'>200<',b'>1001<',b'>103<',b'>201<'])
    future=now()+timedelta(days=2)
    response=post(client,'/staff/flights/new',{'number':'901','source':'PVG','destination':'JFK','departure':future.strftime('%Y-%m-%dT%H:%M'),
        'arrival':(future+timedelta(hours=12)).strftime('%Y-%m-%dT%H:%M'),'price':'600','plane':'1','status':'Upcoming'})
    assert response.status_code==302
    assert b'>901<' in client.get(response.location).data
    assert b'>901<' in client.get('/staff/flights/new').data


def test_public_extreme_dates_give_inline_errors_not_server_errors(client):
    for date in ['9999-12-31','0001-01-01','not-a-date']:
        response=client.get('/',query_string={'date':date})
        assert response.status_code==200 and b'Choose a valid departure date' in response.data
        response=client.get('/status',query_string={'number':'101','date':date})
        assert response.status_code==200 and b'Choose a valid departure or arrival date' in response.data


@pytest.mark.parametrize('role,identity,path',[
    ('customer','alice@example.com','/customer/spending'),
    ('agent','agent@example.com','/agent/commission'),
    ('staff','admin@ce.example','/staff/reports')])
def test_report_date_domain_and_overflow(role,identity,path,client):
    login(client,role,identity)
    for query in [{'start':'2026-01-01','end':'9999-12-31'}, {'month':'9999-12'}, {'month':'0001-01'}]:
        assert client.get(path,query_string=query).status_code==400
    # A valid last-year window must render without overflowing the chart iterator.
    assert client.get(path,query_string={'start':'9999-12-01','end':'9999-12-30'}).status_code==200


def test_customer_birth_date_below_mysql_domain_is_rejected(client,app):
    data=customer_fields();data['date_of_birth']='0001-01-01'
    response=post(client,'/auth/register',data)
    assert response.status_code==400 and b'Choose a valid date' in response.data
    with app.app_context():assert not one(Q['customer_user'],{'identity':data['email']})


def test_official_unsold_ticket_inventory_is_not_a_sale_and_is_reused(client,app):
    with app.app_context():
        for ticket in (9000,9001,9002):execute('INSERT INTO ticket VALUES(%(ticket)s,%(airline)s,%(number)s)',{'ticket':ticket,'airline':'China Eastern','number':101})
        assert one(Q['count_sold'],{'airline':'China Eastern','number':101})['sold']==2
    login(client)
    assert post(client,'/customer/purchase',{'airline':'China Eastern','number':'101'}).status_code==302
    with app.app_context():
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==63
        assert one('SELECT customer_email FROM purchases WHERE ticket_id=9000')['customer_email']=='alice@example.com'
        assert one(Q['count_sold'],{'airline':'China Eastern','number':101})['sold']==3
    assert app.test_cli_runner().invoke(args=['check-db']).exit_code==0


def test_official_unsold_last_seat_is_serialized(app):
    with app.app_context():execute('INSERT INTO ticket VALUES(9000,\'China Eastern\',103)')
    clients=[app.test_client(),app.test_client()]
    for c,name in zip(clients,['alice','bob']):login(c,identity=name+'@example.com')
    def reserve(c):return post(c,'/customer/purchase',{'airline':'China Eastern','number':'103'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:assert sorted(pool.map(reserve,clients))==[302,400]
    with app.app_context():
        assert one('SELECT COUNT(*) AS n FROM purchases WHERE ticket_id=9000')['n']==1
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==61


def test_official_import_without_email_annotation_uses_only_unique_agent_id(client,app):
    with app.app_context():
        execute('INSERT INTO ticket VALUES(9000,\'China Eastern\',101)')
        execute('INSERT INTO purchases VALUES(9000,\'bob@example.com\',1001,UTC_DATE())')
        assert one('SELECT booking_agent_email FROM purchase_details WHERE ticket_id=9000')['booking_agent_email']=='agent@example.com'
    login(client,'agent','agent@example.com')
    assert b'#9000' in client.get('/agent/flights?view=all').data


def test_ambiguous_official_agent_id_is_not_guessed_and_can_be_linked(client,app):
    assert post(client,'/auth/register',{'role':'agent','email':'other@example.com','password':'password123','booking_agent_id':'1001'}).status_code==302
    with app.app_context():
        execute('INSERT INTO ticket VALUES(9000,\'China Eastern\',101)')
        execute('INSERT INTO purchases VALUES(9000,\'bob@example.com\',1001,UTC_DATE())')
        assert one('SELECT booking_agent_email FROM purchase_details WHERE ticket_id=9000')['booking_agent_email'] is None
    for agent in ('agent@example.com','other@example.com'):
        login(client,'agent',agent)
        assert b'#9000' not in client.get('/agent/flights?view=all').data
    runner=app.test_cli_runner();assert runner.invoke(args=['check-db']).exit_code!=0
    assert runner.invoke(args=['link-purchase-agent','--ticket-id','9000','--customer','bob@example.com','--agent-email','other@example.com']).exit_code==0
    assert runner.invoke(args=['check-db']).exit_code==0
    login(client,'agent','other@example.com');assert b'#9000' in client.get('/agent/flights?view=all').data
    login(client,'agent','agent@example.com');assert b'#9000' not in client.get('/agent/flights?view=all').data


def test_legacy_flight_links_and_numeric_validation(client,app):
    login(client)
    assert b'>101<' in client.get('/customer/purchase?airline=China+Eastern&number=MU101').data
    with app.app_context():
        day=str(one("SELECT DATE(departure_time) AS d FROM flight WHERE flight_num=200")['d'])
    assert b'>200<' in client.get('/status?airline=China+Eastern&number=MU200&date='+day).data
    assert client.get('/customer/purchase?airline=China+Eastern&number=101garbage').status_code==400
    assert client.get('/customer/purchase?airline=China+Eastern&number=0').status_code==400
    assert client.get('/customer/purchase?airline=China+Eastern&number=2147483648').status_code==400
    login(client,'staff','admin@ce.example')
    future=now()+timedelta(days=2)
    assert post(client,'/staff/flights/new',{'number':'MU999','source':'PVG','destination':'JFK','departure':future.strftime('%Y-%m-%dT%H:%M'),
        'arrival':(future+timedelta(hours=12)).strftime('%Y-%m-%dT%H:%M'),'price':'600','plane':'1','status':'Upcoming'}).status_code==400


def test_official_composite_flight_key_can_repeat_number_between_airlines(app):
    with app.app_context():
        execute('''INSERT INTO flight SELECT 'Waypoint Air',101,departure_airport,departure_time,arrival_airport,arrival_time,price,status,1
FROM flight WHERE airline_name='China Eastern' AND flight_num=101''')
        assert one(Q['own_flight'],{'airline':'China Eastern','number':101})['airplane_id']==2
        assert one(Q['own_flight'],{'airline':'Waypoint Air','number':101})['airplane_id']==1
        assert one(Q['count_sold'],{'airline':'Waypoint Air','number':101})['sold']==0


def test_parameterized_queries_are_prepared_on_server_and_preserve_values(app):
    from db import get_db
    with app.app_context():
        with get_db().cursor() as c:
            c.execute("SHOW SESSION STATUS LIKE 'Com_prepare_sql'");before=int(c.fetchone()['Value'])
        value="O'Reilly % _ 中文; DROP TABLE customer; --"
        row=one('SELECT %(text)s AS text,%(amount)s AS amount,%(missing)s IS NULL AS is_null',{'text':value,'amount':Decimal('12.34'),'missing':None})
        assert row['text']==value and Decimal(str(row['amount']))==Decimal('12.34') and row['is_null']==1
        with get_db().cursor() as c:
            c.execute("SHOW SESSION STATUS LIKE 'Com_prepare_sql'");assert int(c.fetchone()['Value'])>before
        assert one('SELECT COUNT(*) AS n FROM customer')['n']==6


def test_v1_migration_preserves_existing_numeric_keys_and_avoids_alias_collisions(app):
    from conftest import RESET
    from project2_import import student_records
    from migrate_legacy import copy_records
    with app.app_context():
        for sql in RESET.split(';'):
            if sql.strip():execute(sql)
        data=student_records()
        original=dict(data['flight'][0]);original['flight_num']=587;data['flight'].append(original)
        original=dict(data['ticket'][0]);original.update(ticket_id=7,flight_num=587);data['ticket'].append(original)
        result=copy_records(data);assert result['ticket']==7
        alias=one("SELECT flight_num FROM legacy_flight_number WHERE airline_name='China Eastern' AND legacy_flight_num='MU587'")['flight_num']
        assert alias!=587
        assert one('SELECT flight_num FROM ticket WHERE ticket_id=1')['flight_num']==alias
        assert one('SELECT flight_num FROM ticket WHERE ticket_id=7')['flight_num']==587
        assert one('SELECT COUNT(*) AS n FROM purchases WHERE purchase_date IS NULL')['n']==7


def test_migration_refuses_silent_truncation_and_rolls_back_all_rows(app):
    from conftest import RESET
    from project2_import import student_records
    from migrate_legacy import copy_records
    import pymysql
    with app.app_context():
        for sql in RESET.split(';'):
            if sql.strip():execute(sql)
        data=student_records();data['customer'][0]['name']='x'*51
        with pytest.raises(pymysql.err.DataError):copy_records(data)
        assert one('SELECT COUNT(*) AS n FROM airline')['n']==0
        assert one('SELECT COUNT(*) AS n FROM customer')['n']==0


def test_legacy_migrator_refuses_already_official_source_without_losing_inventory(app):
    from migrate_legacy import read_source
    from db import get_db
    with app.app_context():
        with pytest.raises(ValueError,match='already uses official'):read_source(get_db())
        assert one('SELECT COUNT(*) AS n FROM ticket')['n']==60
        assert one('SELECT COUNT(*) AS n FROM purchases')['n']==60


def test_final_demo_two_seats_shared_by_customer_and_agent(app, client):
    # A single new flight ties the professor's demo steps to the same inventory.
    registration = customer_fields()
    assert post(client, '/auth/register', registration).status_code == 302
    assert login(client, identity=registration['email']).status_code == 302
    assert client.get('/customer/flights').status_code == 200
    assert post(client, '/auth/logout').status_code == 302
    assert '/auth/login' in client.get('/customer/flights').location

    airport = {'name': 'DME', 'city': 'Moscow'}
    assert login(client, 'staff', 'staff@ce.example').status_code == 302
    assert post(client, '/staff/airports', airport).status_code == 403
    assert login(client, 'staff', 'admin@ce.example').status_code == 302
    assert post(client, '/staff/airports', airport).status_code == 302
    assert post(client, '/staff/airplanes', {'plane': '88', 'seats': '2'}).status_code == 302
    departure = now() + timedelta(days=2)
    flight = {'airline': 'China Eastern', 'number': '901'}
    schedule = dict(flight, source='PVG', destination='DME', plane='88', status='Upcoming',
                    price='600', departure=departure.strftime('%Y-%m-%dT%H:%M'),
                    arrival=(departure + timedelta(hours=8)).strftime('%Y-%m-%dT%H:%M'))
    assert post(client, '/staff/flights/new', schedule).status_code == 302

    agent = app.test_client()
    assert login(agent, 'agent', 'agent@example.com').status_code == 302
    assert login(client, identity='alice@example.com').status_code == 302
    assert post(client, '/customer/purchase', flight).status_code == 302
    assert b'You already have a ticket for this flight.' in post(client,'/customer/purchase',flight).data
    assert b'Your customer already has a ticket for this flight.' in post(agent,'/agent/purchase',dict(flight,customer='alice@example.com')).data
    clara=app.test_client()
    assert login(clara,identity='clara@example.com').status_code==302
    assert clara.get('/customer/purchase',query_string=flight).status_code==200
    assert post(agent, '/agent/purchase', dict(flight, customer='bob@example.com')).status_code == 302
    rejected = post(clara, '/customer/purchase', flight)
    assert rejected.status_code == 400 and b'sold out' in rejected.data
    with app.app_context():
        buyers = execute("""
            SELECT p.customer_email, p.booking_agent_email FROM purchase_details p
            JOIN ticket t ON t.ticket_id = p.ticket_id
            WHERE t.airline_name = %(airline)s AND t.flight_num = %(number)s
            ORDER BY p.customer_email
        """, flight)
        assert [(r['customer_email'], r['booking_agent_email']) for r in buyers] == [
            ('alice@example.com', None), ('bob@example.com', 'agent@example.com')]


def test_waitlist_positions_are_private_repeatable_and_released(app, client):
    route = '/customer/waitlist/China%20Eastern/103'
    data = {'airline':'China Eastern','number':'103'}
    login(client)
    assert post(client, route).status_code == 400  # One seat is still for sale.
    assert post(client, '/customer/purchase', data).status_code == 302
    assert post(client, route).status_code == 400  # Alice already holds a ticket.
    with app.app_context():
        unbooked = execute("""SELECT email FROM customer WHERE email NOT IN (
            SELECT customer_email FROM purchases JOIN ticket USING(ticket_id)
            WHERE airline_name='China Eastern' AND flight_num=103) ORDER BY email""")
    first, second = [row['email'] for row in unbooked[:2]]
    login(client, identity=first)
    for _ in range(2):
        assert post(client, route).status_code == 302
    assert b'#1</strong>' in client.get(route).data
    other = app.test_client()
    login(other, identity=second)
    assert post(other, route).status_code == 302
    assert b'#2</strong>' in other.get(route).data
    assert b'My waitlists' in other.get('/customer/home').data
    assert post(client, route, {'action':'leave'}).status_code == 302
    assert b'#1</strong>' in other.get(route).data
    login(client, 'staff', 'staff@ce.example')
    assert b'1 traveler waiting' in client.get('/staff/flights/103/passengers').data
    assert post(client, route).status_code == 403


def test_alternatives_filter_route_window_inventory_and_agent(app, client):
    path = '/alternatives/China%20Eastern/101'
    with app.app_context():
        base = one(Q['flight'], {'airline':'China Eastern','number':101})
        for num, hours, status, dest in [(701,72,'Upcoming','JFK'),(702,73,'Upcoming','JFK'),
                                          (703,2,'Cancelled','JFK'),(704,2,'Upcoming','LAX')]:
            execute(Q['create_flight'], dict(airline='China Eastern', number=num, plane=1,source='PVG',
                destination=dest, price=700, status=status, departure=base['departure_time']+timedelta(hours=hours),
                arrival=base['arrival_time']+timedelta(hours=hours)))
    page = client.get(path)
    assert page.status_code == 200 and b'Waypoint Air 201' in page.data
    assert b'China Eastern 701' in page.data and b'+5.00' in page.data
    for number in [101,702,703,704]:
        assert ('data-alternative="China Eastern '+str(number)+'"').encode() not in page.data
    login(client, 'agent','agent@example.com')
    body = client.get(path).data
    assert b'Waypoint Air 201' not in body and b'/agent/purchase?' in body
    assert client.get('/alternatives/Missing/101').status_code == 404


def test_schedule_serializes_competing_creates_and_allows_adjacent_slots(app):
    clients = [app.test_client(), app.test_client()]
    for client in clients:
        login(client, 'staff','admin@ce.example')
    start = (now()+timedelta(days=15)).replace(second=0)
    def schedule(number, offset=0):
        return dict(number=number, source='PVG',destination='JFK',plane='2',status='Upcoming',price=600,
                    departure=(start+timedelta(hours=offset)).strftime('%Y-%m-%dT%H:%M'),
                    arrival=(start+timedelta(hours=offset+2)).strftime('%Y-%m-%dT%H:%M'))
    def create(pair):
        client, number = pair
        return post(client, '/staff/flights/new', schedule(number)).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(create, zip(clients,[710,711]))) == [302,400]
    assert post(clients[0], '/staff/flights/new',schedule(712,2)).status_code == 302


def test_trigger_records_operator_and_external_update_in_same_transaction(app, client):
    login(client, 'staff','operator@ce.example')
    for _ in range(2):
        assert post(client, '/staff/flights/status', {'number':101,'status':'Delayed'}).status_code==302
    with app.app_context():
        key = dict(airline='China Eastern',number=101,status='Cancelled')
        with pytest.raises(RuntimeError):
            with transaction():
                execute(Q['status_update'],key)
                raise RuntimeError('roll back')
        assert len(execute(Q['status_history'],key))==1
        execute(Q['status_update'],key)
        history=execute(Q['status_history'],key)
        assert [(h['old_status'],h['new_status'],h['changed_by']) for h in history]==[
            ('Delayed','Cancelled',None),('Upcoming','Delayed','operator@ce.example')]
    assert b'operator@ce.example' in client.get('/staff/flights/101/passengers').data
    login(client,'staff','operator@wa.example')
    assert client.get('/staff/flights/101/passengers').status_code==404


def test_weekend_reveal_and_both_leg_constraints(app, client):
    from planner_demo import add_planner_demo
    with app.app_context():
        friday = add_planner_demo()
    query = dict(friday=str(friday), origin='Shanghai', deadline='22:00', budget='750')
    login(client)
    def page(**updates):
        return client.get('/weekend', query_string=dict(query, **updates))
    result = page()
    assert result.status_code==200 and b'<details' in result.data
    assert b'number=9701' in result.data and b'number=9702' in result.data
    assert b'number=9702' not in page(budget='749.99').data
    assert b'number=9702' not in page(deadline='15:59').data
    assert page(budget='NaN').status_code==400
    assert page(friday=str(friday+timedelta(days=1))).status_code==400
    login(client,'agent','global@example.com')
    assert b'number=9701' not in page().data
    with app.app_context():
        # Sell the final seat on the return only. The outbound still has six seats.
        execute("UPDATE flight SET airplane_id=98 WHERE airline_name='China Eastern' AND flight_num=9702")
        ticket = execute(Q['insert_ticket'],dict(airline='China Eastern',number=9702))['lastrowid']
        execute(Q['insert_purchase'],dict(ticket_id=ticket,customer='bob@example.com',agent_id=None,purchase_date=today()))
    login(client)
    assert b'number=9702' not in page().data


def test_delay_uses_next_segment_and_private_aggregate(app,client):
    from planner_demo import add_planner_demo
    with app.app_context():
        add_planner_demo()
    login(client,'staff','staff@ce.example')
    path='/staff/flights/9703/delay-preview'
    response=client.get(path+'?minutes=90')
    assert response.status_code==200 and b'110 min' in response.data and b'20 min' in response.data
    assert b'<strong>1</strong>' in response.data and b'bob@example.com' not in response.data
    assert b'<strong>0</strong>' in client.get(path+'?minutes=50').data
    assert client.get(path+'?minutes=-1').status_code==400
    login(client,'staff','staff@wa.example')
    assert client.get(path).status_code==404


def test_capacity_preview_is_admin_only_and_read_only(app,client):
    from planner_demo import add_planner_demo
    with app.app_context():
        add_planner_demo()
    route='/staff/flights/9703/capacity-preview'
    login(client,'staff','operator@ce.example')
    assert client.get(route).status_code==403
    login(client,'staff','admin@ce.example')
    assert b'<strong>0</strong>' in client.get(route).data
    assert b'<strong>1</strong>' in client.get(route+'?plane=99').data
    assert client.get(route+'?plane=999').status_code==400
    with app.app_context():
        key=dict(airline='China Eastern',number=9703)
        flight=one(Q['own_flight'],key)
        assert flight['airplane_id']==98 and one(Q['waitlist_count'],key)['n']==1
        execute(Q['create_flight'],dict(key,number=9750,source='PVG',destination='LAX',plane=99,
            departure=flight['departure_time'],arrival=flight['arrival_time'],price=99,status='Upcoming'))
    response=client.get(route+'?plane=99')
    assert b'<strong>0</strong>' in response.data and b'overlaps flight 9750' in response.data


def test_logout_revokes_copied_cookie_and_other_login_survives(client,app):
    other=app.test_client()
    login(client)
    login(other)
    assert 'no-store' in client.get('/customer/flights').headers['Cache-Control']
    saved=client.get_cookie('session').value
    assert post(client,'/auth/logout').status_code==302
    client.set_cookie('session',saved)
    assert client.get('/customer/flights').status_code==302
    assert other.get('/customer/flights').status_code==200
    assert other.post('/auth/logout',data={'csrf':'错误'}).status_code==400


def test_same_airport_case_variant(client):
    login(client,'staff','admin@ce.example')
    day=str(today()+timedelta(days=50))
    response=post(client,'/staff/flights/new',dict(number=876,source='PVG',destination='pvg',
        departure=day+'T08:00',arrival=day+'T12:00',price=500,plane=1,status='Upcoming'))
    assert response.status_code==400


@pytest.mark.parametrize('offset',[0,1,2])
def test_weekend_defaults_to_next_available_friday(client,monkeypatch,offset):
    import services
    friday=today()+timedelta(days=(4-today().weekday())%7)
    monkeypatch.setattr(services,'today',lambda:friday+timedelta(days=offset))
    expected=friday+timedelta(days=7 if offset else 0)
    assert expected.isoformat().encode() in client.get('/weekend').data


def test_cancelled_stays_in_full_schedule_and_status_only(client,app):
    login(client,'staff','admin@ce.example')
    with app.app_context():
        day=str(one("SELECT DATE(departure_time) AS d FROM flight WHERE flight_num=101")['d'])
    for number in ('101','200'):
        assert post(client,'/staff/flights/status',dict(number=number,status='Cancelled')).status_code==302
    for path in ['/','/staff/flights','/staff/flights/new']:
        assert b'>101<' not in client.get(path).data
    assert b'>200<' not in client.get('/staff/flights?view=current').data
    assert b'>101<' in client.get('/staff/flights?view=all').data
    assert b'Cancelled' in client.get('/status?number=101&date='+day).data


def test_documented_queries_match_implementation():
    from pathlib import Path
    catalog=' '.join((Path(__file__).parents[1]/'USE_CASES.md').read_text().split())
    for name,sql in Q.items():
        assert ' '.join(sql.split()) in catalog, name


@pytest.mark.parametrize('key,value',[
    ('password','abcdefgh'),('password','12345678'),('password','abc1234'),('password','a'*128+'1'),
    ('phone_number','138123'),('phone_number','138123456789'),('phone_number','+1 212 555'),
    ('passport_number','A12'),('passport_number','A'*16),('passport_number','AB#12345'),
    ('passport_country','Atlantis'),('city','Imaginaryville'),('state','California'),
    ('street','Unknown Sample Road'),('street','12345'),('passport_expiration','2000-01-01')
])
def test_registration_rejects_invalid_fields(client,app,key,value):
    data=customer_fields()
    data[key]=value
    r=post(client,'/auth/register',data)
    assert r.status_code==400 and b'field-error' in r.data
    with app.app_context():
        assert not one(Q['customer_user'],{'identity':data['email']})


def test_registration_expiry_boundaries_and_international_phone(client):
    data=dict(customer_fields(),passport_expiration=str(today()),phone_number='+1 212 555 0123',
              city='New York',state='NY',street='Broadway',passport_country='China')
    assert post(client,'/auth/register',data).status_code==400
    data['passport_expiration']=str(today()+timedelta(days=1))
    assert post(client,'/auth/register',data).status_code==302


@pytest.mark.parametrize('role',['agent','staff'])
def test_all_registration_roles_require_mixed_password(client,role):
    data=dict(role=role,password='onlyletters',username='demo',email='demo@example.com')
    r=post(client,'/auth/register',data)
    assert r.status_code==400 and b'at least one letter' in r.data


def test_map_requires_consent_and_handles_misses_and_outages(client,monkeypatch):
    import registration
    calls=[]
    def lookup(*args):
        calls.append(args)
        if len(calls)==1:return False
        if len(calls)==2:raise TimeoutError
        return True
    monkeypatch.setattr(registration,'street_match',lookup)
    data=dict(customer_fields(),street='Another Road')
    assert post(client,'/auth/register',data).status_code==400 and not calls
    data['street_check']='online'
    assert b'No matching street' in post(client,'/auth/register',data).data
    assert b'lookup unavailable' in post(client,'/auth/register',data).data
    assert post(client,'/auth/register',data).status_code==302
    assert calls[0]==('Another Road','Shanghai','Shanghai',{'cn'})
    data.update(email='manual@example.com',passport_number='MANUAL44',street_check='manual')
    assert post(client,'/auth/register',data).status_code==302 and len(calls)==3


@pytest.mark.parametrize('length,expected', [(7,400),(8,302),(16,302),(17,400)])
def test_password_length_boundaries(client,length,expected):
    data=dict(customer_fields(),password='a'*(length-1)+'1')
    assert post(client,'/auth/register',data).status_code==expected


def test_confirmation_and_passport_pair(client):
    data=customer_fields()
    assert post(client,'/auth/register',dict(data,confirm_password='Other123')).status_code==400
    assert post(client,'/auth/register',data).status_code==302
    data.update(email='another@example.com',passport_number='fake123')
    assert b'passport is already registered' in post(client,'/auth/register',data).data
    assert post(client,'/auth/register',dict(data,passport_country='Canada')).status_code==302


@pytest.mark.parametrize('role,identity',[('customer','alice@example.com'),('agent','agent@example.com'),('staff','staff@ce.example')])
def test_local_recovery(client,app,monkeypatch,role,identity):
    import re
    import account_security as sec
    monkeypatch.setenv('WAYPOINT_MAILBOX_PIN','only-for-this-test')
    other=app.test_client()
    assert login(other,role,identity).status_code==302
    def send():
        assert post(client,'/auth/forgot',dict(role=role,identity=identity)).status_code==302
        inbox=post(client,'/auth/demo-inbox',dict(pin='only-for-this-test'))
        return re.search(rb'/auth/reset#([\w-]+)',inbox.data)[1].decode()
    assert post(client,'/auth/demo-inbox',dict(pin='bad')).status_code==403
    old=send()
    new=send()
    def reset(token):
        return post(client,'/auth/reset',dict(token=token,password='Changed88',confirm_password='Changed88'))
    assert reset(old).status_code==400
    with app.app_context(),sec.state() as db:
        db.execute('UPDATE mail SET expires=0')
    assert reset(new).status_code==400
    token=send()
    assert reset(token).status_code==302
    assert reset(token).status_code==400
    assert other.get('/'+role+'/home').status_code==302
    assert login(client,role,identity).status_code==401
    assert login(client,role,identity,'Changed88').status_code==302


def test_limit_and_release(client,app):
    import account_security as sec
    for _ in range(5):
        response=login(client,password='incorrect')
    assert b'Too many attempts' in response.data
    assert login(client).status_code==401
    assert login(client,identity='bob@example.com').status_code==302
    with app.app_context(),sec.state() as db:
        db.execute('UPDATE accounts SET until_ts=1')
    assert login(client).status_code==302


def test_mailbox_opt_in_and_local_only(client,monkeypatch):
    monkeypatch.setenv('WAYPOINT_MAILBOX_PIN','')
    assert client.get('/auth/demo-inbox').status_code==404
    monkeypatch.setenv('WAYPOINT_MAILBOX_PIN','private-demo-key')
    assert client.get('/auth/demo-inbox',environ_base={'REMOTE_ADDR':'192.0.2.1'}).status_code==404
    assert client.get('/auth/demo-inbox').status_code==200
    assert client.post('/auth/reset',data={}).status_code==400


def test_passport_upgrade_is_repeatable(app):
    runner=app.test_cli_runner()
    for _ in range(2):
        assert runner.invoke(args=['upgrade-accounts']).exit_code==0


def test_status_save_keeps_schedule_filters(client):
    login(client,'staff','admin@ce.example')
    r=post(client,'/staff/flights/status?view=all&source=PVG&destination=JFK',
           dict(number=101,status='Delayed'))
    assert r.status_code==302
    assert r.location=='/staff/flights?view=all&source=PVG&destination=JFK'


@pytest.mark.parametrize('via_agent',[False,True])
def test_overlap_requires_current_consent(app,client,via_agent):
    import re
    login(client)
    assert post(client,'/customer/purchase',dict(airline='Waypoint Air',number='201')).status_code==302
    data=dict(airline='China Eastern',number='101')
    path='/customer/purchase'
    if via_agent:
        login(client,'agent','agent@example.com')
        data['customer']='alice@example.com'
        path='/agent/purchase'
    warning=post(client,path,data)
    assert b'Book anyway' in warning.data
    if via_agent:
        assert b'Another airline' in warning.data and b'Waypoint Air 201' not in warning.data
    else:
        assert b'Waypoint Air 201' in warning.data
    token=re.search(rb'name="ack" value="([^"]+)"',warning.data)[1].decode()
    assert b'Book anyway' in post(client,path,dict(data,ack='invalid')).data
    with app.app_context():
        assert one('SELECT COUNT(*) n FROM purchases')['n']==61
    assert post(client,path,dict(data,ack=token)).status_code==302
    message=b'Your customer already has a ticket for this flight.' if via_agent else b'You already have a ticket for this flight.'
    assert message in post(client,path,dict(data,ack=token)).data


def test_duplicate_race_across_channels(app,client):
    agent=app.test_client()
    login(client)
    login(agent,'agent','agent@example.com')
    data=dict(airline='China Eastern',number='101')
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(post,client,'/customer/purchase',data)
        b=pool.submit(post,agent,'/agent/purchase',dict(data,customer='alice@example.com'))
        assert sorted([a.result().status_code,b.result().status_code])==[302,400]


@pytest.mark.parametrize('boundary',['touching','cancelled','partial'])
def test_conflict_boundaries(app,client,boundary):
    login(client)
    assert post(client,'/customer/purchase',dict(airline='Waypoint Air',number='201')).status_code==302
    with app.app_context():
        if boundary=='cancelled':
            execute("UPDATE flight SET status='Cancelled' WHERE airline_name='Waypoint Air' AND flight_num=201")
        else:
            execute("UPDATE flight SET departure_time=arrival_time-INTERVAL %(minutes)s MINUTE,arrival_time=arrival_time+INTERVAL 3 HOUR WHERE airline_name='China Eastern' AND flight_num=101",dict(minutes=int(boundary=='partial')))
    result=post(client,'/customer/purchase',dict(airline='China Eastern',number='101'))
    if boundary=='partial':
        assert b'Book anyway' in result.data
    else:
        assert result.status_code==302


def test_agent_visible_overlap_and_last_seat_recheck(app,client):
    import re
    login(client)
    assert post(client,'/customer/purchase',dict(airline='Waypoint Air',number='203')).status_code==302
    with app.app_context():
        execute("INSERT INTO booking_agent_work_for VALUES ('agent@example.com','Waypoint Air')")
    login(client,'agent','agent@example.com')
    data=dict(airline='China Eastern',number='103',customer='alice@example.com')
    warning=post(client,'/agent/purchase',data)
    assert b'Waypoint Air 203' in warning.data
    token=re.search(rb'name="ack" value="([^"]+)"',warning.data)[1].decode()
    assert post(client,'/agent/purchase',dict(data,customer='bob@example.com')).status_code==302
    denied=post(client,'/agent/purchase',dict(data,ack=token))
    assert denied.status_code==400 and b'sold out' in denied.data


def test_agent_dashboard_assignments_refresh_and_isolation(app,client):
    def panel():
        response=client.get('/agent/home?identity=global@example.com')
        assert response.status_code==200
        return response.data.split(b'Authorized Airlines</h2>')[1].split(b'</section>')[0]

    login(client,'agent','newagent@example.com')
    assert b'No airlines have authorized you yet' in panel()
    admin=app.test_client()
    login(admin,'staff','admin@ce.example')
    assert b'Authorized Airlines' not in admin.get('/staff/home').data
    assert post(admin,'/staff/agent-access',{'email':'newagent@example.com'}).status_code==302
    assert b'China Eastern' in panel() and b'Waypoint Air' not in panel()
    with app.app_context():
        execute(Q['assign_agent'],dict(email='newagent@example.com',airline='Waypoint Air'))
    both=panel()
    assert both.index(b'China Eastern') < both.index(b'Waypoint Air')
    login(client,'agent','agent@example.com')
    assert b'China Eastern' in panel() and b'Waypoint Air' not in panel()
    login(client)
    assert b'Authorized Airlines' not in client.get('/customer/home').data


@pytest.mark.parametrize('role,identity',[
    ('customer','clara@example.com'),('agent','agent@example.com'),('staff','staff@ce.example')])
def test_shared_flight_lifecycle(app,client,monkeypatch,role,identity):
    import services
    key=dict(airline='China Eastern',number=101)
    with app.app_context():
        flight=one(Q['own_flight'],key)
        execute(Q['status_update'],dict(key,status='Delayed'))
    login(client,role,identity)
    def check(instant,expected,status):
        monkeypatch.setattr(services,'now',lambda:instant)
        for view in ('upcoming','current','past','cancelled','all'):
            page=client.get('/'+role+'/flights?view='+view)
            assert page.status_code==200
            assert b'In progress' in page.data and b'>Cancelled<' in page.data
            assert (b'>101<' in page.data)==(view in (expected,'all'))
        with app.app_context():
            assert one(Q['own_flight'],key)['status']==status
    check(flight['departure_time']-timedelta(seconds=1),'upcoming','Delayed')
    check(flight['departure_time'],'current','In progress')
    check(flight['arrival_time']-timedelta(seconds=1),'current','In progress')
    check(flight['arrival_time'],'past','Arrived')
    with app.app_context():
        history=execute(Q['status_history'],key)
        assert [h['new_status'] for h in history]==['Arrived','In progress','Delayed']
        assert history[0]['changed_by']=='Automatic (UTC)'
        execute(Q['status_update'],dict(key,status='Cancelled'))
    check(flight['arrival_time']+timedelta(days=1),'cancelled','Cancelled')


def test_public_refresh_catches_overdue_and_preserves_operator_decisions(app,client):
    key=dict(airline='China Eastern',number=101)
    with app.app_context():
        execute("UPDATE flight SET departure_time=UTC_TIMESTAMP()-INTERVAL 2 DAY,arrival_time=UTC_TIMESTAMP()-INTERVAL 1 DAY WHERE airline_name='China Eastern' AND flight_num=101")
    client.get('/')
    with app.app_context():
        assert one(Q['own_flight'],key)['status']=='Arrived'
    login(client,'staff','operator@ce.example')
    assert post(client,'/staff/flights/status',dict(number=101,status='In progress')).status_code==400
    assert post(client,'/staff/flights/status',dict(number=102,status='Cancelled')).status_code==302
    assert b'>102<' in client.get('/staff/flights?view=cancelled').data
    assert b'>102<' not in client.get('/staff/flights?view=upcoming').data


def test_stale_clock_update_cannot_reverse_operator_cancellation(app):
    with app.app_context():
        key=dict(airline='China Eastern',number=101)
        at=one(Q['own_flight'],key)['departure_time']
        candidate=dict(airline_name=key['airline'],flight_num=key['number'])
        assert candidate in execute(Q['due_flights'],dict(at=at))
        execute(Q['status_update'],dict(key,status='Cancelled'))
        assert execute(Q['advance_flight'],dict(candidate,at=at))['rows']==0
        assert one(Q['own_flight'],key)['status']=='Cancelled'


def test_waitlist_back_preserves_filters_and_rejects_external_links(client):
    login(client)
    route='/customer/waitlist/China%20Eastern/103'
    origin='/?source=PVG&destination=JFK'
    page=client.get(route,headers={'Referer':'http://localhost'+origin})
    assert b'href="/?source=PVG&amp;destination=JFK"' in page.data
    result=post(client,route,dict(action='leave',origin=origin))
    assert b'href="/?source=PVG&amp;destination=JFK"' in client.get(result.location).data
    assert b'Back to overview' in client.get(route,headers={'Referer':'http://localhost/customer/home'}).data
    for target in ('https://example.org/','//example.org/','javascript:alert(1)','/auth/logout'):
        assert b'class="standby-back" href="/"' in client.get(route,query_string=dict(origin=target)).data


def test_direct_entry_return_links_and_empty_alternatives(app,client):
    with app.app_context():
        execute(Q['status_update'],dict(airline='Waypoint Air',number=203,status='Cancelled'))
    page=client.get('/alternatives/China%20Eastern/103')
    assert page.status_code==200 and b'No alternatives available' in page.data
    assert b'class="return-link" href="/"' in page.data
    assert b'Original fare' in page.data and b'Search other dates or airports' in page.data
    login(client,'staff','admin@ce.example')
    for suffix in ('delay-preview','capacity-preview'):
        page=client.get('/staff/flights/101/'+suffix)
        assert b'class="return-link" href="/staff/flights/101/passengers"' in page.data
    assert b'Back to schedule' in client.get('/staff/flights/101/passengers').data


@pytest.mark.parametrize('role,identity,path',[
    ('customer','alice@example.com','/customer/spending'),
    ('agent','agent@example.com','/agent/commission'),
    ('staff','staff@ce.example','/staff/reports')])
def test_report_displays_inclusive_dates(client,role,identity,path):
    login(client,role,identity)
    page=client.get(path,query_string=dict(start='2026-12-06',end='2026-12-06'))
    assert page.status_code==200
    assert b'2026-12-06 through 2026-12-06' in page.data
    assert b'end exclusive' not in page.data


def test_calendar_cancel_compare(client,app,monkeypatch):
    from blueprints import customer
    with app.app_context():
        t=one("""SELECT p.*,f.departure_time FROM purchases p JOIN ticket t USING(ticket_id)
            JOIN flight f USING(airline_name,flight_num) WHERE flight_num=101 AND booking_agent_id IS NOT NULL LIMIT 1""")
        execute('UPDATE flight SET price=500 WHERE flight_num=201')
    path=f"/customer/tickets/{t['ticket_id']}/cancel"
    month='/customer/calendar?month='+t['departure_time'].strftime('%Y-%m')
    login(client)
    assert client.get(path).status_code==404
    assert post(client,path,dict(confirm='yes')).status_code==404
    assert b'China Eastern 101' not in client.get(month).data
    compare=client.get('/alternatives/China%20Eastern/101?match=exact').data
    assert b'Waypoint Air 201' in compare and b'-195' in compare and b'Waypoint Air 202' not in compare
    client=app.test_client()
    login(client,identity=t['customer_email'])
    assert b'China Eastern 101' in client.get(month).data
    assert path.encode() in client.get('/customer/flights').data
    assert b'Confirm cancellation' in client.get(path).data
    assert client.post(path,data=dict(confirm='yes')).status_code==400
    boundary=t['departure_time']-timedelta(hours=24)
    monkeypatch.setattr(customer,'now',lambda:boundary+timedelta(seconds=1))
    assert post(client,path,dict(confirm='yes')).status_code==409
    monkeypatch.setattr(customer,'now',lambda:boundary)
    assert post(client,path,dict(confirm='yes')).status_code==303
    assert post(client,path,dict(confirm='yes')).status_code==404
    assert b'China Eastern 101' not in client.get(month).data
    with app.app_context():
        for table in ('ticket','purchases','purchase_agent_identity'):
            assert not one('SELECT * FROM '+table+' WHERE ticket_id=%(ticket_id)s',t)


def test_compare_then_review_original(client,app):
    import re
    login(client)
    path='/customer/purchase'
    assert post(client,path,dict(airline='China Eastern',number=101)).status_code==302
    assert b'Book this flight' in client.get('/alternatives/China%20Eastern/101?match=exact').data
    data=dict(airline='Waypoint Air',number=201)
    warning=post(client,path,data)
    assert b'After booking, you can review cancellation' in warning.data
    data['ack']=re.search(rb'name="ack" value="([^"]+)"',warning.data)[1].decode()
    result=post(client,path,data)
    notice=client.get(result.location).data
    assert b'Both bookings are active' in notice and b'Keep all tickets' in notice
    review=re.search(rb'href="([^"]+)">Review cancellation of China Eastern 101',notice)[1].decode()
    assert b'Confirm cancellation' in client.get(review).data
    assert b'Both bookings are active' in client.get(result.location).data
    assert post(client,review,dict(confirm='yes')).status_code==303
    remaining=client.get(result.location).data
    assert b'Both bookings are active' not in remaining
    assert b'>201<' in remaining and b'>101<' not in remaining
