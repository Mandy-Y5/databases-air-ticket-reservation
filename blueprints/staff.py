from datetime import timedelta
from dateutil.relativedelta import relativedelta
import pymysql
from flask import Blueprint,abort,flash,g,redirect,render_template,request,url_for
from auth import login_required,permission_required
from services import (STATUSES,FLIGHT_VIEWS,InputError,field,email,integer,date_time,price_value,now,today,date_range,
    source_filters,scope,report_params,dashboard_data,sales,total,buckets,normalize,flight_key)
from db import execute,one,transaction
from queries import Q

bp=Blueprint('staff',__name__,url_prefix='/staff')


@bp.get('/home')
@login_required('staff')
def home():return render_template('home.html',title='A clearer view of your airline.',subtitle='Keep your people, routes and operations moving.',**dashboard_data())


@bp.get('/flights')
@login_required('staff')
def flights():
    view=request.args.get('view','upcoming')
    if view not in FLIGHT_VIEWS:raise InputError('view','Choose a valid flight view.')
    defaults=(today(),today()+timedelta(days=30)) if view=='upcoming' else (None,None)
    start,end,_=date_range(*defaults)
    rows=execute(Q['staff_flights'],dict(scope(),**source_filters(),view=view,start=start,end=end))
    return render_template('staff_flights.html',title='Flight operations',subtitle='Your airline. Every flight. One place.',rows=rows,view=view,statuses=STATUSES)


@bp.get('/flights/<number>/passengers')
@login_required('staff')
def passengers(number):
    p=dict(scope(),**{'number':flight_key(g.user['airline_name'],number)['number']});flight=one(Q['own_flight'],p)
    if not flight:abort(404,'This flight is not part of your airline.')
    return render_template('passengers.html',title='Passenger manifest',subtitle=flight['airline_name']+' / '+number,flight=flight,rows=execute(Q['passengers'],p),
        waiting=one(Q['waitlist_count'],p)['n'], history=execute(Q['status_history'],p))


def check_schedule(p):
    overlap = one(Q['schedule_conflict'], p)
    if overlap:
        raise InputError('plane', f"This airplane is already assigned to flight {overlap['flight_num']} during that time.")


@bp.post('/flights/status')
@login_required('staff')
@permission_required('Operator')
def status():
    p=dict(scope(),number=flight_key(g.user['airline_name'],field('number',maxlen=50))['number'],status=field('status',maxlen=50))
    if p['status'] not in STATUSES:raise InputError('status','Choose a valid flight status.')
    with transaction():
        flight = one(Q['lock_flight'], p)
        if not flight:
            abort(404, 'This flight is not part of your airline.')
        instant=now()
        if p['status'] in ('Upcoming','Delayed') and flight['departure_time']<=instant:
            raise InputError('status','Scheduled departure has passed. Choose In progress, Arrived or Cancelled as appropriate.')
        if p['status']=='In progress' and flight['arrival_time']<=instant:
            raise InputError('status','Scheduled arrival has passed. Choose Arrived or Cancelled.')
        if flight['status'].lower() == 'cancelled' and p['status'] != 'Cancelled':
            check_schedule(dict(p, plane=flight['airplane_id'], departure=flight['departure_time'], arrival=flight['arrival_time']))
        execute('SET @waypoint_staff=%(identity)s', p)
        try:
            execute(Q['status_update'],p)
        finally:
            execute('SET @waypoint_staff=NULL')
    flash('Flight '+str(p['number'])+' is now '+p['status']+'.','success')
    filters={k:request.args[k] for k in ('view','source','destination','start','end','month') if k in request.args}
    return redirect(url_for('staff.flights',**filters))


@bp.route('/flights/new',methods=['GET','POST'])
@login_required('staff')
@permission_required('Admin')
def create_flight():
    p=scope()
    if request.method=='POST':
        try:
            p.update(number=integer('number'),source=field('source',maxlen=50),destination=field('destination',maxlen=50),
                departure=date_time('departure'),arrival=date_time('arrival'),price=price_value(),plane=integer('plane'),status=field('status',maxlen=50))
            if p['departure']<=now():raise InputError('departure','New flights must depart in the future.')
            if p['arrival']<=p['departure']:raise InputError('arrival','Arrival must be later than departure (UTC).')
            if p['status'] not in STATUSES:raise InputError('status','Choose a valid status.')
            for key in ('source','destination'):
                airport = one(Q['airport'], {'airport':p[key]})
                if not airport:raise InputError(key,'Choose an existing airport.')
                p[key] = airport['airport_name']
            if p['source']==p['destination']:raise InputError('destination','Choose a different arrival airport.')
            with transaction():
                if not one(Q['lock_plane'], p):
                    raise InputError('plane', 'Choose an airplane owned by your airline.')
                if p['status'] != 'Cancelled':
                    check_schedule(p)
                execute(Q['create_flight'],p)
            flash('Flight '+str(p['number'])+' created. Your schedule is up to date.','success')
            return redirect(url_for('staff.flights'))
        except InputError as e:g.errors[e.field]=str(e)
        except pymysql.err.IntegrityError:g.errors['number']='That flight number already exists in your airline.'
    return render_template('create_flight.html',title='Create a flight',subtitle='Add a new departure to your airline’s schedule.',planes=execute(Q['planes'],scope()),airports=execute(Q['airports']),statuses=STATUSES,
        upcoming=execute(Q['staff_flights'],dict(scope(),source='',destination='',view='upcoming',start=today(),end=today()+timedelta(days=30)))),400 if g.errors else 200


@bp.route('/airplanes',methods=['GET','POST'])
@login_required('staff')
@permission_required('Admin')
def airplanes():
    if request.method=='POST':
        try:
            p=dict(scope(),plane=integer('plane'),seats=integer('seats',maximum=1000))
            with transaction():execute(Q['add_plane'],p)
            flash('Airplane added. Your complete fleet is listed below.','success')
            return redirect(url_for('staff.airplanes'))
        except InputError as e:g.errors[e.field]=str(e)
        except pymysql.err.IntegrityError:g.errors['plane']='That airplane ID already exists in your airline.'
    return render_template('airplanes.html',title='Your fleet',subtitle='The aircraft behind every journey.',rows=execute(Q['planes'],scope())),400 if g.errors else 200


@bp.route('/airports',methods=['GET','POST'])
@login_required('staff')
@permission_required('Admin')
def airports():
    if request.method=='POST':
        try:
            p={'name':field('name',maxlen=50).upper(),'city':field('city',maxlen=50)}
            with transaction():execute(Q['add_airport'],p)
            flash('Airport added to the shared airport directory.','success')
            return redirect(url_for('staff.airports'))
        except InputError as e:g.errors[e.field]=str(e)
        except pymysql.err.IntegrityError:g.errors['name']='That airport already exists in the directory.'
    return render_template('airports.html',title='Airport directory',subtitle='Connect your travelers to more places.',rows=execute(Q['airports'])),400 if g.errors else 200


@bp.get('/agents')
@login_required('staff')
def agents():
    end=today()+timedelta(days=1);sections=[]
    for months,label in [(1,'Past month'),(12,'Past year')]:
        sections.append({'title':'Top agents by ticket sales','subtitle':label+' · tickets','kind':'bar','rows':normalize(execute(Q['top_agents_tickets'],report_params(today()-relativedelta(months=months),end)))})
    sections.append({'title':'Top agents by commission','subtitle':'Past year · USD','kind':'bar','rows':normalize(execute(Q['top_agents_commission'],report_params(today()-relativedelta(years=1),end)))})
    return render_template('agent_rankings.html',title='Booking agent performance',subtitle='The partners helping your airline go further.',sections=sections,metrics=[],filters=False)


@bp.get('/customers')
@login_required('staff')
def customers():
    p=report_params(today()-relativedelta(years=1),today()+timedelta(days=1));frequent=execute(Q['frequent'],p)
    leaders=[r for r in frequent if r['value']==frequent[0]['value']] if frequent else []
    customer=request.args.get('customer','').strip().lower()
    history=execute(Q['customer_history'],dict(scope(),customer=customer)) if customer else []
    return render_template('staff_customers.html',title='Frequent travelers',subtitle='Get to know the people choosing your airline.',leaders=leaders,history=history,customer=customer)


@bp.get('/reports')
@login_required('staff')
def reports():
    end=today()+timedelta(days=1);start,selected_end,_=date_range(today()-relativedelta(years=1),end);rows=sales(start,selected_end)
    recent=sales(today()-relativedelta(months=1),end);year=sales(today()-relativedelta(years=1),end)
    return render_template('reports.html',title='Sales reports',subtitle='From the latest month to your next big milestone.',filters=True,start=start,end=selected_end,
        metrics=[('Tickets · past month',len(recent),'Rolling calendar month'),('Tickets · past year',len(year),'Rolling calendar year'),('Tickets · selected period',len(rows),'Filtered purchases'),('Gross revenue',total(rows,'price'),'USD · selected period')],
        sections=[{'title':'Monthly ticket sales','subtitle':'Selected period · tickets','kind':'bar','rows':buckets(rows,start,selected_end,'count')},
                  {'title':'Flight status breakdown','subtitle':'Selected departure dates · flights','kind':'bar','rows':normalize(execute(Q['status_counts'],report_params(start,selected_end)))}])


@bp.get('/revenue')
@login_required('staff')
def revenue():
    sections=[]
    for months,label in [(1,'Past month'),(12,'Past year')]:
        rows=normalize(execute(Q['revenue'],report_params(today()-relativedelta(months=months),today()+timedelta(days=1))))
        by_name={r['name']:r['value'] for r in rows}
        sections.append({'title':label+' revenue mix','subtitle':'Direct vs agent-assisted · gross USD','kind':'doughnut','rows':[{'name':key,'value':by_name.get(key,0)} for key in ['Direct','Agent-assisted']]})
    return render_template('revenue.html',title='Revenue comparison',subtitle='See how travelers find their way to your airline.',sections=sections,metrics=[],filters=False)


@bp.get('/destinations')
@login_required('staff')
def destinations():
    sections=[]
    for months,label in [(3,'Past 3 months'),(12,'Past year')]:
        sections.append({'title':'Top destination cities','subtitle':label+' · completed journeys','kind':'bar','rows':normalize(execute(Q['destinations'],report_params(today()-relativedelta(months=months),today()+timedelta(days=1))))})
    return render_template('top_destinations.html',title='Top destinations',subtitle='The places your passengers love to land.',sections=sections,metrics=[],filters=False)


@bp.route('/permissions',methods=['GET','POST'])
@login_required('staff')
@permission_required('Admin')
def permissions():
    if request.method=='POST':
        try:
            target=field('target');permissions=request.form.getlist('permissions')
            if not permissions or any(p not in ('Admin','Operator') for p in permissions):raise InputError('permissions','Select Admin, Operator or both.')
            if not one(Q['same_airline_staff'],dict(scope(),target=target)):abort(403,'You can grant permissions only to colleagues in your airline.')
            with transaction():
                for perm in set(permissions):execute(Q['grant'],{'target':target,'permission':perm})
            flash('Permissions granted. They take effect on the colleague’s next request.','success')
            return redirect(url_for('staff.permissions'))
        except InputError as e:g.errors[e.field]=str(e)
    return render_template('permissions.html',title='Staff permissions',subtitle='The right access for the people you trust.',colleagues=execute(Q['colleagues'],scope()),grants=execute(Q['grants'],scope())),400 if g.errors else 200


@bp.route('/agent-access',methods=['GET','POST'])
@login_required('staff')
@permission_required('Admin')
def agent_access():
    if request.method=='POST':
        try:
            address=email()
            if not one(Q['agent_user'],{'identity':address}):raise InputError('email','This booking agent must register before you can assign them.')
            with transaction():execute(Q['assign_agent'],dict(scope(),email=address))
            flash('Agent assigned to '+g.user['airline_name']+'.','success')
            return redirect(url_for('staff.agent_access'))
        except InputError as e:g.errors[e.field]=str(e)
    return render_template('agent_access.html',title='Booking agent access',subtitle='Build your airline’s trusted booking network.',rows=execute(Q['assigned_agents'],scope())),400 if g.errors else 200


@bp.get('/flights/<int:number>/delay-preview')
@login_required('staff')
def delay_preview(number):
    key = dict(scope(), number=number)
    flight = one(Q['own_flight'], key)
    if not flight:
        abort(404)
    try:
        delay = int(request.args.get('minutes','90'))
        if not 0 <= delay <= 1440:
            raise ValueError
    except ValueError:
        raise InputError('minutes','Choose a delay between 0 and 1,440 minutes.')
    groups = execute(Q['connection_impact'], dict(key, arrival=flight['arrival_time'],
                                                  destination=flight['arrival_airport']))
    for group in groups:
        group['revised'] = group['scheduled_minutes'] - delay
    affected = sum(row['travelers'] for row in groups if row['revised'] < 60)
    return render_template('delay_preview.html', title='Connection impact', flight=flight, delay=delay,
                           affected=affected, groups=groups)


@bp.get('/flights/<int:number>/capacity-preview')
@login_required('staff')
@permission_required('Admin')
def capacity_preview(number):
    key = dict(scope(), number=number)
    flight = one(Q['flight'], key)
    if not flight:
        abort(404)
    planes = execute(Q['planes'], key)
    selected = request.args.get('plane', str(flight['airplane_id']))
    candidate = next((p for p in planes if str(p['airplane_id'])==selected), None)
    if not candidate:
        raise InputError('plane','Choose an airplane from your own fleet.')
    sold = flight['seats']-flight['remaining']
    waiting = one(Q['waitlist_count'],key)['n']
    conflict = one(Q['schedule_conflict'],dict(key, plane=candidate['airplane_id'],
                   departure=flight['departure_time'], arrival=flight['arrival_time']))
    eligible = (not conflict and candidate['seats']>=sold and flight['departure_time']>now()
                and flight['status'].lower() in ('upcoming','delayed'))
    fits = min(waiting, max(0,candidate['seats']-sold)) if eligible else 0
    return render_template('capacity_preview.html',title='Aircraft capacity preview',flight=flight, sold=sold,
        waiting=waiting, planes=planes, candidate=candidate, conflict=conflict, fits=fits, eligible=eligible)
