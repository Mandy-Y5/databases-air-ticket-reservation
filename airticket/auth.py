import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from .db import run, one, transaction

bp = Blueprint('auth', __name__)
ROLES = {'customer': ('customer', 'email'), 'agent': ('booking_agent', 'email'), 'staff': ('airline_staff', 'username')}


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def stamp(dt):
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def csrf_token():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(32)
    return session['csrf']


def load_user():
    g.user = None
    g.permissions = set()
    if request.method == 'POST' and not hmac.compare_digest(session.get('csrf', ''), request.form.get('csrf', '')):
        abort(400, 'Invalid CSRF token. Reload the form and try again.')
    if request.method == 'POST' and not session.get('csrf'):
        abort(400, 'Missing CSRF token.')
    token = session.get('sid')
    if not token:
        return
    record = one('SELECT * FROM app_session WHERE token=:token AND expires_at>:now', {'token': token, 'now': stamp(now())})
    if not record or record['role'] not in ROLES:
        session.clear()
        return
    table, key = ROLES[record['role']]
    # table/key are server-side allowlisted constants, never request text.
    u = one(f'SELECT * FROM {table} WHERE {key}=:identity', {'identity': record['identity']})
    if u:
        u['role'] = record['role']
        u['identity'] = record['identity']
        g.user = u
        if u['role'] == 'staff':
            g.permissions = {r['permission'] for r in run('SELECT permission FROM staff_permission WHERE username=:u', {'u': u['identity']})}


def require(*roles, permission=None):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not g.user:
                return redirect(url_for('auth.login'))
            if g.user['role'] not in roles or (permission and permission not in g.permissions):
                abort(403, 'This action requires the appropriate role and airline permission.')
            return fn(*args, **kwargs)
        return wrapped
    return decorate


def field(name, maxlen=254):
    value = request.form.get(name, '').strip()
    if not value or len(value) > maxlen:
        raise ValueError(f'{name.replace("_", " ")} is required (maximum {maxlen} characters).')
    return value


def email_field():
    v = field('email').lower()
    if '@' not in v or '.' not in v.rsplit('@', 1)[-1]:
        raise ValueError('Enter a valid email address.')
    return v


def date_field(name, future=False):
    d = datetime.strptime(field(name, 10), '%Y-%m-%d').date()
    if future and d <= now().date():
        raise ValueError(f'{name} must be in the future.')
    if not future and d >= now().date():
        raise ValueError(f'{name} must be in the past.')
    return d.isoformat()


@bp.route('/register', methods=['GET', 'POST'])
def register():
    role = request.values.get('role', 'customer')
    if role not in ROLES:
        abort(400, 'Unknown registration role.')
    if request.method == 'POST':
        password = request.form.get('password', '')
        if len(password) < 8 or len(password) > 128:
            raise ValueError('Use a password of 8 to 128 characters.')
        data = {'password': generate_password_hash(password)}
        if role == 'customer':
            data['email'] = email_field()
            for k, size in [('name',100),('building_number',20),('street',100),('city',100),('state',100),('phone_number',30),('passport_number',30),('passport_country',100)]:
                data[k] = field(k,size)
            data['date_of_birth'] = date_field('date_of_birth')
            data['passport_expiration'] = date_field('passport_expiration', True)
        elif role == 'agent':
            data['email'] = email_field()
            data['booking_agent_ID'] = int(field('booking_agent_ID',10))
            if not 0 < data['booking_agent_ID'] <= 2147483647:
                raise ValueError('Agent ID must be a positive 32-bit integer.')
        else:
            data.update(username=field('username',50), first_name=field('first_name',50), last_name=field('last_name',50),
                        date_of_birth=date_field('date_of_birth'), airline_name=field('airline_name',100))
            if not one('SELECT name FROM airline WHERE name=:a', {'a':data['airline_name']}):
                raise ValueError('Select an existing airline.')
        table = ROLES[role][0]
        cols = ','.join(data)
        marks = ','.join(':'+k for k in data)
        with transaction():
            run(f'INSERT INTO {table}({cols}) VALUES({marks})', data)
        flash('Account created. New staff have no permissions; new agents need an airline assignment.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('register.html', role=role, airlines=run('SELECT name FROM airline ORDER BY name'))


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form.get('role')
        if role not in ROLES:
            raise ValueError('Select a valid role.')
        identity = field('identity')
        if role != 'staff':
            identity = identity.lower()
        table, key = ROLES[role]
        u = one(f'SELECT * FROM {table} WHERE {key}=:identity', {'identity':identity})
        password = request.form.get('password', '')
        valid = False
        legacy = False
        if u:
            stored = u['password']
            if len(stored) == 32 and all(c in '0123456789abcdefABCDEF' for c in stored):
                valid = hmac.compare_digest(stored.lower(), hashlib.md5(password.encode()).hexdigest())
                legacy = True
            else:
                valid = check_password_hash(stored, password)
            if role == 'agent':
                valid = valid and str(u['booking_agent_ID']) == request.form.get('booking_agent_ID','').strip()
        if not valid:
            flash('Invalid credentials. Agents must also enter the correct agent ID.', 'error')
            return render_template('login.html'), 401
        with transaction():
            if legacy:
                run(f'UPDATE {table} SET password=:password WHERE {key}=:identity', {'password':generate_password_hash(password), 'identity':identity})
            if session.get('sid'):
                run('DELETE FROM app_session WHERE token=:token', {'token':session['sid']})
            session.clear()
            token = secrets.token_hex(32)
            run('INSERT INTO app_session(token,role,identity,expires_at) VALUES(:token,:role,:identity,:expiry)',
                {'token':token,'role':role,'identity':identity,'expiry':stamp(now()+timedelta(hours=12))})
            session['sid'] = token
            session['csrf'] = secrets.token_hex(32)
        return redirect(url_for('web.dashboard'))
    return render_template('login.html')


@bp.post('/logout')
def logout():
    if session.get('sid'):
        run('DELETE FROM app_session WHERE token=:token', {'token':session['sid']})
    session.clear()
    flash('You have signed out.', 'success')
    return redirect(url_for('auth.login'))
