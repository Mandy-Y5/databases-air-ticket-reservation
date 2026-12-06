import hmac,os,time
from pathlib import Path
from flask import current_app
import account_security as security
from datetime import timedelta
from services import today
from registration import check_password,check_customer,directory,PASSWORD_HINT,PASSPORT_HINT,PHONE_HINT
import pymysql
from flask import Blueprint,g,flash,render_template,request,redirect,session,url_for,abort
from auth import hash_password,verify_password,ROLE_QUERY,csrf_token,home_endpoint,end_session
from services import InputError,field,email,integer,date_value
from db import execute,one,transaction
from queries import Q

bp=Blueprint('auth_routes',__name__,url_prefix='/auth')


@bp.route('/login',methods=['GET','POST'])
def login():
    role=request.values.get('role','customer')
    if role not in ROLE_QUERY:abort(400,'Choose a valid account type.')
    if request.method=='POST':
        try:
            identity=field('username',maxlen=50) if role=='staff' else email();password=request.form.get('password','')
            with security.state() as db:
                user=one(Q[ROLE_QUERY[role]],{'identity':identity})
                if user:
                    identity=user['username' if role=='staff' else 'email']
                k=security.key(role,identity)
                security.check_limit(db,k)
                if not user or not verify_password(password,user['password']):
                    security.failed(db,k)
                    raise InputError('password','The email or password does not match. Check your account type and try again.')
                if role=='agent':
                    try:
                        agent_id=integer('booking_agent_id')
                    except InputError:
                        security.failed(db,k)
                        raise
                    if user['booking_agent_id']!=agent_id:
                        security.failed(db,k)
                        raise InputError('booking_agent_id','The booking agent ID does not match this email account.')
                security.clear_limit(db,k)
                epoch=security.version(db,k)
            end_session();session.permanent=True
            session.update(epoch=epoch,identity=identity,email=identity,username=identity,role=role)
            if role=='staff':session['airline_name']=user['airline_name']
            csrf_token();flash('Welcome back. Your workspace is ready.','success')
            return redirect(url_for(role+'.home'))
        except InputError as e:g.errors[e.field]=str(e)
    return render_template('login.html',mode='login',role=role,airlines=[]),401 if g.errors else 200


@bp.route('/register',methods=['GET','POST'])
def register():
    role=request.values.get('role','customer')
    if role not in ROLE_QUERY:abort(400,'Choose a valid account type.')
    airlines=execute(Q['airlines'])
    if request.method=='POST':
        try:
            data={'username':field('username',maxlen=50)} if role=='staff' else {'email':email()};password=request.form.get('password','')
            confirmed(password)
            data['password']=hash_password(password)
            if role=='customer':
                for key,size in [('name',50),('building_number',30),('street',30),('city',30),('state',30),('phone_number',30),('passport_number',30),('passport_country',50)]:data[key]=field(key,maxlen=size)
                data['date_of_birth']=date_value('date_of_birth');data['passport_expiration']=date_value('passport_expiration',future=True)
                check_customer(data)
            elif role=='agent':data['booking_agent_id']=integer('booking_agent_id')
            else:
                data.update(first_name=field('first_name',maxlen=50),last_name=field('last_name',maxlen=50),date_of_birth=date_value('date_of_birth'),airline=field('airline'))
                if data['airline'] not in [a['airline_name'] for a in airlines]:raise InputError('airline','Choose an existing airline.')
            with transaction():execute(Q['register_'+role],data)
            flash('Account created. Sign in to continue.'+(' Your airline Admin must grant access before you can manage flights.' if role=='staff' else ' An airline Admin must assign you before you can book for customers.' if role=='agent' else ''),'success')
            return redirect(url_for('auth_routes.login',role=role))
        except InputError as e:g.errors[e.field]=str(e)
        except pymysql.err.IntegrityError as exc:
            if 'uq_passport' in str(exc):
                g.errors['passport_number']='This passport is already registered for that issuing country.'
            else:
                g.errors['username' if role=='staff' else 'email']='That username or email is already registered. Use a different one or sign in.'
    return render_template('register.html',mode='register',role=role,airlines=airlines,
        countries=directory()[0] if role=='customer' else [], tomorrow=(today()+timedelta(days=1)).isoformat(),
        password_hint=PASSWORD_HINT,passport_hint=PASSPORT_HINT,phone_hint=PHONE_HINT),400 if g.errors else 200


@bp.post('/logout')
def logout():
    end_session()
    return redirect(url_for('auth_routes.goodbye'))


@bp.get('/goodbye')
def goodbye():return render_template('goodbye.html')


def confirmed(password):
    check_password(password)
    if request.form.get('confirm_password')!=password:
        raise InputError('confirm_password','Passwords do not match. Enter the same password twice.')


def mailbox_pin():
    path=Path(current_app.instance_path)/'demo-inbox.key'
    pin=os.environ.get('WAYPOINT_MAILBOX_PIN',path.read_text().strip() if path.exists() else '')
    return pin if len(pin)>=12 else ''


@bp.route('/forgot',methods=['GET','POST'])
def forgot():
    role=request.values.get('role','customer')
    if role not in ROLE_QUERY:abort(400)
    enabled=bool(mailbox_pin())
    if request.method=='POST' and enabled:
        identity=field('identity',maxlen=50)
        with security.state() as db:
            user=one(Q[ROLE_QUERY[role]],{'identity':identity})
            if user:
                security.deliver(db,role,user['username' if role=='staff' else 'email'])
        flash('If the account exists, a link is in the local demo inbox. Only the newest link works, for 15 minutes.','success')
        return redirect(url_for('auth_routes.forgot',role=role))
    return render_template('recovery.html',mode='forgot',role=role,enabled=enabled)


@bp.route('/demo-inbox',methods=['GET','POST'])
def inbox():
    pin=mailbox_pin()
    if not pin or request.remote_addr not in ('127.0.0.1','::1'):abort(404)
    messages=None
    if request.method=='POST':
        supplied=request.form.get('pin','')
        if not hmac.compare_digest(pin.encode(),supplied.encode()):
            g.errors['pin']='Incorrect local inbox access key.'
        else:
            with security.state() as db:
                messages=db.execute('SELECT * FROM mail ORDER BY expires DESC').fetchall()
    return render_template('recovery.html',mode='inbox',messages=messages),403 if g.errors else 200


@bp.route('/reset',methods=['GET','POST'])
def reset():
    if not mailbox_pin():abort(404)
    if request.method=='POST':
        try:
            password=request.form.get('password','')
            confirmed(password)
            with security.state() as db:
                mail=db.execute('SELECT * FROM mail WHERE token=? AND expires>?',
                                (request.form.get('token',''),time.time())).fetchone()
                if not mail:
                    raise InputError('token','This link is invalid, expired or already used. Request a new link.')
                role=mail['role']
                user=one(Q[ROLE_QUERY[role]],{'identity':mail['recipient']})
                if not user:raise InputError('token','Request a new link.')
                if verify_password(password,user['password']):
                    raise InputError('password','Choose a password different from the current one.')
                execute(Q['reset_'+role],dict(identity=mail['recipient'],password=hash_password(password)))
                security.invalidate(db,mail['k'])
            end_session()
            flash('Password changed. Sign in again with your new password.','success')
            return redirect(url_for('auth_routes.login',role=role))
        except InputError as exc:
            g.errors[exc.field]=str(exc)
    return render_template('recovery.html',mode='reset',hint=PASSWORD_HINT),400 if g.errors else 200
