import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
import uuid
import pymysql
from airticket import create_app
from airticket.seed import initialize,seed
from airticket.db import get_db

@pytest.fixture
def app(tmp_path):
    config={'TESTING':True,'SECRET_KEY':'test-only-secret','DATABASE':str(tmp_path/'test.sqlite')}
    admin=None
    name=None
    if os.environ.get('TEST_DB_ENGINE')=='mysql':
        # Only create/drop a fresh random test database owned by this fixture.
        admin=pymysql.connect(host=os.environ.get('DB_HOST','127.0.0.1'),
            port=int(os.environ.get('DB_PORT','3306')),user=os.environ.get('DB_USER','root'),
            password=os.environ.get('DB_PASSWORD',''),unix_socket=os.environ.get('DB_SOCKET') or None,autocommit=True)
        name='air213_test_'+uuid.uuid4().hex[:12]
        with admin.cursor() as c:
            c.execute(f'CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
        config.update(DB_ENGINE='mysql',DB_NAME=name)
    app=create_app(config)
    with app.app_context():
        initialize(app);seed()
    try:
        yield app
    finally:
        if admin:
            with admin.cursor() as c:
                c.execute(f'DROP DATABASE `{name}`')
            admin.close()

@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client):
    client.get('/login')
    with client.session_transaction() as s:
        return s['csrf']


def post(client,path,data=None,**kw):
    data=dict(data or {});data['csrf']=csrf(client)
    return client.post(path,data=data,**kw)


def login(client,identity='alice@example.com',role='customer',password='DemoPass123!',agent_id='1001'):
    return post(client,'/login',{'role':role,'identity':identity,'password':password,'booking_agent_ID':agent_id})
