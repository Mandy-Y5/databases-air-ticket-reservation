"""One PyMySQL connection per request, bound parameters, explicit transactions."""
from contextlib import contextmanager
from flask import current_app,g
import pymysql
import re


def get_db():
    if 'db' not in g:
        cfg=current_app.config
        g.db=pymysql.connect(host=cfg['DB_HOST'],port=cfg['DB_PORT'],user=cfg['DB_USER'],
            password=cfg['DB_PASSWORD'],database=cfg['DB_NAME'],unix_socket=cfg['DB_SOCKET'],
            charset='utf8mb4',init_command="SET SESSION sql_mode=CONCAT_WS(',',@@sql_mode,'STRICT_TRANS_TABLES')",autocommit=True,cursorclass=pymysql.cursors.DictCursor)
    return g.db


def execute(sql,params=None):
    """Use SQL-level server PREPARE for every parameterized statement.

    SQL comes from fixed application constants; placeholders become ? markers.
    SET values are bound by the driver, then EXECUTE binds those session variables.
    Static DDL/seed statements without input parameters execute directly.
    """
    names=re.findall(r'%\((\w+)\)s',sql)
    values=[params[name] for name in names] if names else []
    with get_db().cursor() as cursor:
        prepared=False
        try:
            if names:
                template=re.sub(r'%\((\w+)\)s','?',sql)
                cursor.execute('PREPARE waypoint_query FROM %s',(template,));prepared=True
                variables=['@waypoint_p'+str(i) for i in range(len(values))]
                cursor.execute('SET '+','.join(v+'=%s' for v in variables),values)
                cursor.execute('EXECUTE waypoint_query USING '+','.join(variables))
            else:cursor.execute(sql)
            if cursor.description:return list(cursor.fetchall())
            return {'rows':cursor.rowcount,'lastrowid':cursor.lastrowid}
        finally:
            if prepared:cursor.execute('DEALLOCATE PREPARE waypoint_query')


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
