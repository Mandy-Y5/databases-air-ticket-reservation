import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from app import create_app
from cli import execute_script
from db import execute

RESET='''DELETE FROM flight_waitlist;
DELETE FROM flight_status_history;
DELETE FROM purchase_agent_identity;
DELETE FROM purchases;
DELETE FROM legacy_flight_number;
DELETE FROM ticket;
DELETE FROM permission;
DELETE FROM booking_agent_work_for;
DELETE FROM airline_staff;
DELETE FROM booking_agent;
DELETE FROM customer;
DELETE FROM flight;
DELETE FROM airplane;
DELETE FROM airport;
DELETE FROM airline;'''

@pytest.fixture(scope='session')
def test_app():
    name=os.environ.get('TEST_DB_NAME','waypoint_test')
    if not name.startswith('waypoint_test'):raise RuntimeError('Tests require a dedicated waypoint_test-prefixed database.')
    app=create_app({'TESTING':True,'SECRET_KEY':'test-only-secret','DB_NAME':name})
    with app.app_context():
        # Reset only the deliberately dedicated waypoint_test-prefixed schema.
        execute_script(Path(app.root_path)/'tests'/'reset_schema.sql')
        execute_script(Path(app.root_path)/'schema.sql')
    return app

@pytest.fixture
def app(test_app,tmp_path,monkeypatch):
    monkeypatch.setattr(test_app,"instance_path",str(tmp_path))
    with test_app.app_context():
        for sql in RESET.split(';'):
            if sql.strip():execute(sql)
        execute_script(Path(test_app.root_path)/'seed.sql')
    yield test_app

@pytest.fixture
def client(app):return app.test_client()

def csrf(client):
    client.get('/auth/login')
    with client.session_transaction() as s:return s['csrf']

def post(client,path,data=None,**kwargs):
    data=dict(data or {})
    if path=='/auth/register':
        data.setdefault('confirm_password',data.get('password',''))
    data['csrf']=csrf(client)
    return client.post(path,data=data,**kwargs)

def login(client,role='customer',identity='alice@example.com',password='password123',agent_id=None):
    if agent_id is None:agent_id={'agent@example.com':'1001','global@example.com':'1002','newagent@example.com':'1003'}.get(identity,'1001')
    return post(client,'/auth/login',{'role':role,'username' if role=='staff' else 'email':identity,'password':password,'booking_agent_id':agent_id})
