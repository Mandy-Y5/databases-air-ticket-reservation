import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import pytest
from airticket.auth import now,stamp
from airticket.db import run,one,transaction
from conftest import csrf,post,login


def test_public_pages_and_search(client,app):
    for path in ['/','/login','/register','/register?role=agent','/register?role=staff','/status']:
        assert client.get(path).status_code==200
    response=client.get('/?source=Shanghai&destination=JFK')
    assert b'MU101' in response.data and b'H001' not in response.data
    assert b'MU102' not in response.data
    with app.app_context():
        date=str(one("SELECT departure_time FROM flight WHERE airline_name='China Eastern' AND flight_num='MU101'")['departure_time'])[:10]
    assert b'MU101' in client.get('/?date='+date).data
    assert b'MU101' in client.get('/status?number=MU101&date='+date).data
    assert client.get('/status?number=MU101').status_code==400


def test_login_errors_csrf_and_sessions(client):
    assert client.get('/dashboard').status_code==302
    assert client.post('/login',data={'role':'customer'}).status_code==400
    assert login(client,password='wrong').status_code==401
    assert login(client,identity="' OR 1=1 --").status_code==401
    assert login(client).status_code==302
    assert b'alice@example.com' in client.get('/dashboard').data
    assert post(client,'/logout').status_code==302
    assert client.get('/dashboard').status_code==302


def test_copied_cookie_revoked_after_logout(app,client):
    login(client)
    copied=client.get_cookie('session').value
    post(client,'/logout')
    other=app.test_client();other.set_cookie('session',copied)
    assert other.get('/dashboard').status_code==302


def test_customer_can_purchase_and_price_cannot_be_forged(client,app):
    login(client)
    r=post(client,'/purchase',{'airline':'China Eastern','number':'MU102','customer':'bob@example.com','price':'0.01','agent':'evil'})
    assert r.status_code==302
    with app.app_context():
        t=one('SELECT * FROM ticket ORDER BY ticket_id DESC LIMIT 1')
        sale=one('SELECT * FROM ticket_sale WHERE ticket_id=:t',{'t':t['ticket_id']})
        assert t['customer_email']=='alice@example.com' and t['booking_agent_email'] is None
        assert float(sale['paid_price'])==580 and float(sale['commission'])==0


def test_agent_authorization_id_and_commission(client,app):
    assert login(client,'agent@example.com','agent',agent_id='99').status_code==401
    assert login(client,'agent@example.com','agent').status_code==302
    assert post(client,'/purchase',{'airline':'Demo Air','number':'DA102','customer':'alice@example.com'}).status_code==403
    assert post(client,'/purchase',{'airline':'China Eastern','number':'MU102','customer':'missing@example.com'}).status_code==400
    assert post(client,'/purchase',{'airline':'China Eastern','number':'MU102','customer':'bob@example.com'}).status_code==302
    with app.app_context():
        t=one('SELECT * FROM ticket ORDER BY ticket_id DESC LIMIT 1');sale=one('SELECT * FROM ticket_sale WHERE ticket_id=:t',{'t':t['ticket_id']})
        assert t['booking_agent_email']=='agent@example.com' and float(sale['commission'])==58


def test_unassigned_agent_cannot_purchase(client):
    login(client,'unassigned@example.com','agent',agent_id='1002')
    assert post(client,'/purchase',{'airline':'China Eastern','number':'MU102','customer':'alice@example.com'}).status_code==403


def test_closed_flights_and_capacity(client,app):
    login(client)
    assert post(client,'/purchase',{'airline':'China Eastern','number':'H001'}).status_code==400
    assert post(client,'/purchase',{'airline':'China Eastern','number':'MU105'}).status_code==302
    assert post(client,'/purchase',{'airline':'China Eastern','number':'MU105'}).status_code==400
    with app.app_context():
        assert one("SELECT COUNT(*) AS n FROM ticket WHERE airline_name='China Eastern' AND flight_num='MU105'")['n']==2


def test_concurrent_last_seat(app):
    clients=[app.test_client(),app.test_client()]
    for c in clients:login(c)
    def purchase(c):
        return post(c,'/purchase',{'airline':'China Eastern','number':'MU105'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(purchase,clients))
    assert sorted(results)==[302,400]
    with app.app_context():
        assert one("SELECT COUNT(*) AS n FROM ticket WHERE airline_name='China Eastern' AND flight_num='MU105'")['n']==2


def test_rollback_does_not_consume_id(client,app):
    login(client,'unassigned@example.com','agent',agent_id='1002')
    with app.app_context():before=one('SELECT next_ticket FROM app_lock')['next_ticket']
    post(client,'/purchase',{'airline':'China Eastern','number':'MU101','customer':'alice@example.com'})
    with app.app_context():assert one('SELECT next_ticket FROM app_lock')['next_ticket']==before


@pytest.mark.parametrize('identity,role,code',[('alice@example.com','customer',403),('agent@example.com','agent',403),('staff','staff',403),('operator','staff',403),('admin','staff',200)])
def test_admin_route_guards(client,identity,role,code):
    login(client,identity,role)
    assert client.get('/staff/manage').status_code==code
    assert post(client,'/staff/manage',{'action':'plane','id':'55','seats':'20'}).status_code==(302 if code==200 else code)


def test_operator_scope_and_permission(client,app):
    login(client,'staff','staff')
    assert post(client,'/staff/status',{'number':'MU101','status':'delayed'}).status_code==403
    post(client,'/logout');login(client,'operator','staff')
    assert post(client,'/staff/status',{'number':'DA101','status':'delayed','airline':'Demo Air'}).status_code==404
    assert post(client,'/staff/status',{'number':'MU101','status':'nonsense'}).status_code==400
    assert post(client,'/staff/status',{'number':'MU101','status':'delayed'}).status_code==302
    with app.app_context():assert one("SELECT status FROM flight WHERE airline_name='China Eastern' AND flight_num='MU101'")['status']=='delayed'


def test_admin_mutations_scoped_to_database_airline(client,app):
    login(client,'admin','staff')
    assert post(client,'/staff/manage',{'action':'plane','id':'33','seats':'25','airline':'Demo Air'}).status_code==302
    assert post(client,'/staff/manage',{'action':'airport','name':'SEA','city':'Seattle'}).status_code==302
    assert post(client,'/staff/manage',{'action':'grant','username':'staff','permission':'Operator'}).status_code==302
    assert post(client,'/staff/manage',{'action':'grant','username':'otheradmin','permission':'Admin'}).status_code==403
    assert post(client,'/staff/manage',{'action':'agent','email':'unassigned@example.com'}).status_code==302
    assert post(client,'/staff/manage',{'action':'agent','email':'unassigned@example.com'}).status_code==302
    with app.app_context():
        assert one("SELECT * FROM airplane WHERE airline_name='China Eastern' AND id=33")
        assert not one("SELECT * FROM airplane WHERE airline_name='Demo Air' AND id=33")
        assert one("SELECT * FROM airline_airport WHERE airline_name='China Eastern' AND airport_name='SEA'")


def test_new_staff_no_privileges_new_agent_unassigned(client,app):
    assert post(client,'/register',{'role':'staff','username':'newstaff','password':'GoodPass123!', 'first_name':'New','last_name':'Staff','date_of_birth':'2000-01-01','airline_name':'China Eastern','permission':'Admin'}).status_code==302
    assert post(client,'/register',{'role':'agent','email':'newagent@example.com','password':'GoodPass123!','booking_agent_ID':'1001','airline_name':'China Eastern'}).status_code==302
    with app.app_context():
        assert not one("SELECT * FROM staff_permission WHERE username='newstaff'")
        assert not one("SELECT * FROM agent_works_for WHERE booking_agent_email='newagent@example.com'")
    login(client,'newstaff','staff','GoodPass123!')
    assert client.get('/staff/manage').status_code==403


def test_grants_take_effect_on_existing_session(app):
    staff=app.test_client();admin=app.test_client()
    login(staff,'staff','staff');login(admin,'admin','staff')
    assert post(staff,'/staff/status',{'number':'MU101','status':'delayed'}).status_code==403
    post(admin,'/staff/manage',{'action':'grant','username':'staff','permission':'Operator'})
    assert post(staff,'/staff/status',{'number':'MU101','status':'delayed'}).status_code==302


def test_flight_creation_validation_and_own_plane(client,app):
    login(client,'admin','staff')
    future=now()+timedelta(days=15)
    data={'action':'flight','number':'TEST1','source':'PVG','destination':'LAX','departure':future.strftime('%Y-%m-%dT%H:%M'),
          'arrival':(future+timedelta(hours=12)).strftime('%Y-%m-%dT%H:%M'),'price':'123.45','plane':'1'}
    assert post(client,'/staff/manage',dict(data,plane='999')).status_code==400
    assert post(client,'/staff/manage',dict(data,price='-1')).status_code==400
    assert post(client,'/staff/manage',dict(data,destination='PVG')).status_code==400
    assert post(client,'/staff/manage',data).status_code==302
    assert post(client,'/staff/manage',data).status_code==409
    with app.app_context():assert float(one("SELECT price FROM flight WHERE airline_name='China Eastern' AND flight_num='TEST1'")['price'])==123.45


@pytest.mark.parametrize('identity,role',[('alice@example.com','customer'),('agent@example.com','agent'),('admin','staff')])
def test_reports_render_and_custom_period(client,identity,role):
    login(client,identity,role)
    for path in ['/reports','/reports?start=2020-01-01&end=2030-01-01']:
        r=client.get(path);assert r.status_code==200
        assert b'canvas' in r.data
    assert client.get('/reports?start=2026-10-01').status_code==400
    assert client.get('/reports?start=2026-10-10&end=2026-10-01').status_code==400


def test_query_results_totals_and_isolation(app):
    from airticket.queries import Q
    from decimal import Decimal
    with app.app_context():
        p={'role':'staff','airline':'China Eastern','identity':'admin','start':'2000-01-01','end':'2099-01-01','now':stamp(now()),'customer':'alice@example.com'}
        sales=run(Q['sales'],p)
        assert len(sales)==26
        assert sum(Decimal(str(s['paid_price'])) for s in sales)==Decimal('11080')
        rev=run(Q['revenue'],p)
        assert {r['name']:Decimal(str(r['value'])) for r in rev}=={'Direct':Decimal('5620'),'Indirect':Decimal('5460')}
        assert {r['name'] for r in run(Q['top_agents_count'],p)}=={'agent@example.com'}
        hist=run(Q['customer_history'],p)
        assert len(hist)==12 and all(r['airline_name']=='China Eastern' for r in hist)
        p.update(role='agent',identity='agent@example.com')
        assert len(run(Q['sales'],p))==13
        assert sum(Decimal(str(r['commission'])) for r in run(Q['sales'],p))==Decimal('546')


def test_customer_ticket_isolation_and_staff_manifests(client):
    login(client)
    r=client.get('/my-flights?view=all');assert r.status_code==200
    assert b'bob@example.com' not in r.data
    assert client.get('/staff/passengers/MU101').status_code==403
    post(client,'/logout');login(client,'admin','staff')
    assert client.get('/staff/passengers/MU101').status_code==200
    assert client.get('/staff/passengers/DA101').status_code==404
    for path in ['/staff/flights','/staff/customer?customer=alice@example.com','/staff/manage']:
        assert client.get(path).status_code==200


def test_md5_import_login_upgrades_password(client,app):
    with app.app_context():
        run('UPDATE customer SET password=:p WHERE email=:e',{'p':hashlib.md5(b'LegacyPass!').hexdigest(),'e':'alice@example.com'})
    assert login(client,password='LegacyPass!').status_code==302
    with app.app_context():assert one("SELECT password FROM customer WHERE email='alice@example.com'")['password'].startswith('scrypt:')


def test_sql_injection_and_xss_are_inert(client,app):
    assert client.get('/?source=%27%20OR%201%3D1--').status_code==200
    assert b'MU101' not in client.get('/?source=%27%20OR%201%3D1--').data
    login(client,'admin','staff')
    assert post(client,'/staff/manage',{'action':'airport','name':'<script>bad</script>','city':'Test'}).status_code==302
    r=client.get('/staff/manage')
    assert b'&lt;script&gt;bad&lt;/script&gt;' in r.data and b'<script>bad</script>' not in r.data


def test_import_factual_sales_metadata_and_counter(app,tmp_path):
    p=tmp_path/'sales.csv'
    with app.app_context():
        run("INSERT INTO ticket VALUES(999,'China Eastern','MU101','alice@example.com',NULL)")
    runner=app.test_cli_runner()
    assert runner.invoke(args=['check-db']).exit_code!=0
    p.write_text('ticket_id,purchased_at,paid_price,commission\n999,2026-10-01 12:00:00,123.45,10.00\n')
    assert runner.invoke(args=['import-sales',str(p)]).exit_code!=0
    with app.app_context():assert not one('SELECT * FROM ticket_sale WHERE ticket_id=999')
    p.write_text('ticket_id,purchased_at,paid_price,commission\n999,2026-10-01 12:00:00,123.45,0.00\n')
    assert runner.invoke(args=['import-sales',str(p)]).exit_code==0
    assert runner.invoke(args=['check-db']).exit_code==0
    with app.app_context():assert one('SELECT next_ticket FROM app_lock')['next_ticket']==1000
    assert runner.invoke(args=['import-sales',str(p)]).exit_code!=0
