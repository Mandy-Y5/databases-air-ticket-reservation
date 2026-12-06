"""Local classroom security state, shared by workers using one private instance."""
import hashlib,sqlite3,time,secrets
from contextlib import contextmanager,closing
from pathlib import Path
from flask import current_app
from services import InputError

@contextmanager
def state():
    root=Path(current_app.instance_path)/'security'
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    cfg=current_app.config
    scope=repr(tuple(cfg.get(k) for k in ('DB_HOST','DB_PORT','DB_SOCKET','DB_NAME')))
    filename=hashlib.sha256(scope.encode()).hexdigest()+'.sqlite'
    with closing(sqlite3.connect(root/filename,timeout=10)) as db:
        db.row_factory=sqlite3.Row
        db.execute('CREATE TABLE IF NOT EXISTS accounts (k TEXT PRIMARY KEY, failures INTEGER DEFAULT 0, until_ts REAL DEFAULT 0, epoch INTEGER DEFAULT 0)')
        db.execute('CREATE TABLE IF NOT EXISTS mail (k TEXT PRIMARY KEY, role TEXT, recipient TEXT, token TEXT UNIQUE, expires REAL)')
        db.execute('BEGIN IMMEDIATE')
        db.execute('DELETE FROM mail WHERE expires<=?',(time.time(),))
        try:
            yield db
        except InputError:
            # Failed attempts must survive a rejected login.
            db.commit()
            raise
        else:
            db.commit()


def key(role,identity):
    return role+':'+identity.casefold()


def version(db,k):
    row=db.execute('SELECT epoch FROM accounts WHERE k=?',(k,)).fetchone()
    return row[0] if row else 0


def check_limit(db,k):
    row=db.execute('SELECT until_ts FROM accounts WHERE k=?',(k,)).fetchone()
    if row and row[0]>time.time():
        raise InputError('password','Too many attempts. Wait five minutes or reset your password.')
    if row and row[0]:
        clear_limit(db,k)


def clear_limit(db,k):
    db.execute('UPDATE accounts SET failures=0,until_ts=0 WHERE k=?',(k,))


def failed(db,k):
    db.execute('INSERT OR IGNORE INTO accounts(k) VALUES(?)',(k,))
    db.execute('UPDATE accounts SET failures=failures+1,until_ts=CASE WHEN failures>=4 THEN ? ELSE 0 END WHERE k=?',(time.time()+300,k))
    check_limit(db,k)


def deliver(db,role,identity):
    db.execute('INSERT OR REPLACE INTO mail VALUES(?,?,?,?,?)',
               (key(role,identity),role,identity,secrets.token_urlsafe(32),time.time()+900))


def invalidate(db,k):
    db.execute('INSERT OR IGNORE INTO accounts(k) VALUES(?)',(k,))
    db.execute('UPDATE accounts SET epoch=epoch+1,failures=0,until_ts=0 WHERE k=?',(k,))
    db.execute('DELETE FROM mail WHERE k=?',(k,))
