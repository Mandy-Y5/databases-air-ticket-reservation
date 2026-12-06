"""Request authentication and fresh database permission checks."""
import hashlib,hmac,secrets,time
from pathlib import Path
from flask import current_app
from functools import wraps
from flask import abort,g,redirect,request,session,url_for
from db import one,execute
from queries import Q

ROLE_QUERY={'customer':'customer_user','agent':'agent_user','staff':'staff_user'}


def hash_password(password):
    # Required MD5 convention for this course specification.
    return hashlib.md5(password.encode('utf-8')).hexdigest()


def verify_password(password, stored):
    # User's full-mark Part 2 seed uses SHA2(...,256); older Part 3 demo uses MD5.
    # Preserve stored hashes; new registrations retain the Part 3 MD5 convention.
    stored=stored.lower()
    if len(stored)==64:candidate=hashlib.sha256(password.encode('utf-8')).hexdigest()
    elif len(stored)==32:candidate=hash_password(password)
    else:return False
    return hmac.compare_digest(stored,candidate)


def csrf_token():
    if not session.get('csrf'):session['csrf']=secrets.token_hex(32)
    return session['csrf']


def revocation_path():
    # Keep only a digest of the per-login random token, outside public assets.
    digest = hashlib.sha256(session['csrf'].encode()).hexdigest()
    return Path(current_app.instance_path) / 'revoked' / digest


def end_session():
    if session.get('identity') and session.get('csrf'):
        marker = revocation_path()
        marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        marker.touch(mode=0o600)
        cutoff = time.time() - current_app.permanent_session_lifetime.total_seconds() - 60
        for old in marker.parent.iterdir():
            try:
                if old.is_file() and old.stat().st_mtime < cutoff:
                    old.unlink()
            except FileNotFoundError:
                pass
    session.clear()


def load_identity():
    g.user=None;g.permissions=set();g.errors={}
    if session.get('identity') and (not session.get('csrf') or revocation_path().exists()):
        session.clear()
    if request.method=='POST':
        expected=session.get('csrf','');actual=request.form.get('csrf','')
        if not expected or not actual.isascii() or not hmac.compare_digest(expected,actual):abort(400,'Your form has expired. Reload the page and try again.')
    role=session.get('role');identity=session.get('identity')
    if role not in ROLE_QUERY or not identity:return
    from account_security import state,key,version
    with state() as db:
        if session.get('epoch',0)!=version(db,key(role,identity)):
            session.clear()
            return
    user=one(Q[ROLE_QUERY[role]],{'identity':identity})
    if not user:session.clear();return
    user.update(role=role,identity=identity)
    g.user=user
    if role=='staff':
        # Refresh the airline from its authoritative staff record on every request.
        session['airline_name']=user['airline_name']
        g.permissions={r['permission_type'] for r in execute(Q['permissions'],{'identity':identity})}


def login_required(role):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            if not g.user:return redirect(url_for('auth_routes.login'))
            if g.user['role']!=role:abort(403,'This workspace is available only to the selected account type.')
            return fn(*args,**kwargs)
        return wrapped
    return decorator


def permission_required(permission):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            if not g.user:return redirect(url_for('auth_routes.login'))
            if g.user['role']!='staff':abort(403,'This action requires an authorized airline staff account.')
            permissions={r['permission_type'] for r in execute(Q['permissions'],{'identity':g.user['identity']})}
            if permission not in permissions:abort(403,'You need '+permission+' permission from an Admin of your airline to use this feature.')
            return fn(*args,**kwargs)
        return wrapped
    return decorator


def home_endpoint():
    return g.user['role']+'.home' if g.user else 'public.home'
