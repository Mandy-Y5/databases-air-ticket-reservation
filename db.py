"""One PyMySQL connection per request, bound parameters, explicit transactions."""
from contextlib import contextmanager
from flask import current_app,g
import pymysql


def get_db():
    if 'db' not in g:
        cfg=current_app.config
        g.db=pymysql.connect(host=cfg['DB_HOST'],port=cfg['DB_PORT'],user=cfg['DB_USER'],
            password=cfg['DB_PASSWORD'],database=cfg['DB_NAME'],unix_socket=cfg['DB_SOCKET'],
            charset='utf8mb4',autocommit=True,cursorclass=pymysql.cursors.DictCursor)
    return g.db


def execute(sql,params=None):
    with get_db().cursor() as cursor:
        cursor.execute(sql,params or {})
        if cursor.description:
            return list(cursor.fetchall())
        return {'rows':cursor.rowcount,'lastrowid':cursor.lastrowid}


def one(sql,params=None):
    rows=execute(sql,params)
    return rows[0] if rows else None


@contextmanager
def transaction():
    db=get_db();db.begin()
    try:
        yield
        db.commit()
    except Exception:
        db.rollback();raise


def close_db(error=None):
    db=g.pop('db',None)
    if db is not None:db.close()
