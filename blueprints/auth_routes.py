import hmac
import pymysql
from flask import Blueprint,g,flash,render_template,request,redirect,session,url_for,abort
from auth import hash_password,ROLE_QUERY,csrf_token,home_endpoint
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
            agent_id=integer('booking_agent_id') if role=='agent' else None
            user=one(Q[ROLE_QUERY[role]],{'identity':identity})
            if not user or not hmac.compare_digest(user['password'].lower(),hash_password(password)):
                raise InputError('password','The email or password does not match. Check your account type and try again.')
            if role=='agent' and user['booking_agent_id']!=agent_id:
                raise InputError('booking_agent_id','The booking agent ID does not match this email account.')
            session.clear();session.permanent=True
            session.update(identity=identity,email=identity,username=identity,role=role)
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
            if not 8<=len(password)<=128:raise InputError('password','Use a password of 8 to 128 characters.')
            data['password']=hash_password(password)
            if role=='customer':
                for key,size in [('name',100),('building_number',20),('street',100),('city',100),('state',100),('phone_number',30),('passport_number',30),('passport_country',100)]:data[key]=field(key,maxlen=size)
                data['date_of_birth']=date_value('date_of_birth');data['passport_expiration']=date_value('passport_expiration',future=True)
            elif role=='agent':data['booking_agent_id']=integer('booking_agent_id')
            else:
                data.update(first_name=field('first_name',maxlen=50),last_name=field('last_name',maxlen=50),date_of_birth=date_value('date_of_birth'),airline=field('airline'))
                if data['airline'] not in [a['airline_name'] for a in airlines]:raise InputError('airline','Choose an existing airline.')
            with transaction():execute(Q['register_'+role],data)
            flash('Account created. Sign in to continue.'+(' Your airline Admin must grant access before you can manage flights.' if role=='staff' else ' An airline Admin must assign you before you can book for customers.' if role=='agent' else ''),'success')
            return redirect(url_for('auth_routes.login',role=role))
        except InputError as e:g.errors[e.field]=str(e)
        except pymysql.err.IntegrityError:g.errors['username' if role=='staff' else 'email']='That username or email is already registered. Use a different one or sign in.'
    return render_template('register.html',mode='register',role=role,airlines=airlines),400 if g.errors else 200


@bp.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth_routes.goodbye'))


@bp.get('/goodbye')
def goodbye():return render_template('goodbye.html')
