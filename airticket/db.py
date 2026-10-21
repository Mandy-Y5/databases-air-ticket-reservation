"""Parameterized SQL and explicit transactions for SQLite and MySQL/MariaDB."""
import re
import sqlite3
from contextlib import contextmanager
from flask import current_app, g
import pymysql


def get_db():
    if 'db' not in g:
        if current_app.config['DB_ENGINE'] == 'mysql':
            g.db = pymysql.connect(host=current_app.config['DB_HOST'],
                port=current_app.config['DB_PORT'], user=current_app.config['DB_USER'],
                password=current_app.config['DB_PASSWORD'], database=current_app.config['DB_NAME'],
                unix_socket=current_app.config.get('DB_SOCKET') or None,
                charset='utf8mb4', autocommit=True, cursorclass=pymysql.cursors.DictCursor)
        else:
            g.db = sqlite3.connect(current_app.config['DATABASE'], isolation_level=None, timeout=20)
            g.db.row_factory = sqlite3.Row
            g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


def run(sql, params=None):
    db = get_db()
    params = params or {}
    if current_app.config['DB_ENGINE'] == 'mysql':
        sql = re.sub(r':([A-Za-z_]\w*)', r'%(\1)s', sql)
        c = db.cursor()
        c.execute(sql, params)
    else:
        c = db.execute(sql, params)
    if c.description:
        rows = [dict(r) for r in c.fetchall()]
        c.close()
        return rows
    n = c.rowcount
    c.close()
    return n


def one(sql, params=None):
    rows = run(sql, params)
    return rows[0] if rows else None


def lock_suffix():
    return ' FOR UPDATE' if current_app.config['DB_ENGINE'] == 'mysql' else ''


@contextmanager
def transaction():
    db = get_db()
    if current_app.config['DB_ENGINE'] == 'mysql':
        db.begin()
    else:
        db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise


def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()
