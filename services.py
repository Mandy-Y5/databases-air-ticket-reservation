"""Shared validation, date windows, reservations and report aggregation."""
from datetime import datetime,timedelta,timezone
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from collections import defaultdict
import re, hashlib
from flask import current_app
from itsdangerous import TimestampSigner, BadSignature
from dateutil.relativedelta import relativedelta
from flask import abort,flash,g,redirect,render_template,request,url_for
from db import execute,one,transaction
from queries import Q

STATUSES=('Upcoming','In progress','Delayed','Arrived','Cancelled')
FLIGHT_VIEWS={'upcoming':'Upcoming','current':'In progress','past':'Past flights',
              'cancelled':'Cancelled','all':'All'}

def refresh_flights():
    """Advance the demo timetable on page access, using one UTC snapshot."""
    if request.blueprint not in ('public','customer','agent','staff'):
        return
    at=now()
    due=execute(Q['due_flights'],dict(at=at))
    if not due:
        return
    execute("SET @waypoint_staff='Automatic (UTC)'")
    try:
        for flight in due:
            execute(Q['advance_flight'],dict(flight,at=at))
    finally:
        execute('SET @waypoint_staff=NULL')

class InputError(ValueError):
    def __init__(self,field,message):self.field=field;super().__init__(message)


def now():return datetime.now(timezone.utc).replace(tzinfo=None,microsecond=0)
def today():return now().date()
def field(name,label=None,maxlen=254,required=True):
    v=request.form.get(name,'').strip()
    if required and not v:raise InputError(name,(label or name.replace('_',' ').capitalize())+' is required.')
    if len(v)>maxlen:raise InputError(name,'Use no more than '+str(maxlen)+' characters.')
    return v

def email(name='email'):
    v=field(name,maxlen=50).lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v):raise InputError(name,'Enter a valid email address.')
    return v

def integer(name,maximum=2147483647):
    try:v=int(field(name))
    except ValueError:raise InputError(name,'Enter a positive whole number.')
    if not 0<v<=maximum:raise InputError(name,'Enter a whole number between 1 and '+str(maximum)+'.')
    return v

def parse_date(value):
    d=datetime.strptime(value,'%Y-%m-%d').date()
    if d.year<1000:raise ValueError('Date is outside the MySQL DATE domain.')
    return d

def date_value(name,future=False):
    try:d=parse_date(field(name))
    except ValueError:raise InputError(name,'Choose a valid date.')
    if future and d<=today():raise InputError(name,'Choose a future date.')
    if not future and d>=today():raise InputError(name,'Choose a date in the past.')
    return d

def date_time(name):
    try:return datetime.strptime(field(name),'%Y-%m-%dT%H:%M')
    except ValueError:raise InputError(name,'Choose a valid date and time (UTC).')

def price_value():
    try:v=Decimal(field('price'))
    except InvalidOperation:raise InputError('price','Enter a valid price.')
    if not v.is_finite() or v<0 or v>Decimal('99999999.99') or v!=v.quantize(Decimal('.01')):raise InputError('price','Use a nonnegative price with at most two decimals.')
    return v

def date_range(default_start,default_end):
    s=request.args.get('start','');e=request.args.get('end','');month=request.args.get('month','')
    if month and not s and not e:
        try:
            start=parse_date(month+'-01');end=start+relativedelta(months=1)
        except (ValueError,OverflowError):raise InputError('month','Choose a month from 1000-01 through 9999-11.')
        return start,end,True
    if bool(s)!=bool(e):raise InputError('start','Choose both a start date and an end date.')
    if not s:return default_start,default_end,False
    try:start=parse_date(s);end=parse_date(e)+timedelta(days=1)
    except (ValueError,OverflowError):raise InputError('start','Choose valid dates from year 1000, with the end before 9999-12-31.')
    if end<=start or (end-start).days>3660:raise InputError('end','Use an ordered date range of no more than ten years.')
    return start,end,True

def source_filters():return {k:request.args.get(k,'').strip() for k in ('source','destination')}
def scope():
    return {'identity':g.user['identity'],'role':g.user['role'],'agent_id':g.user.get('booking_agent_id'),
            'airline':g.user.get('airline_name',''),'now':now()}

def report_params(start,end):return dict(scope(),start=start,end=end)
def sales(start,end):return execute(Q['sales'],report_params(start,end))
def total(rows,key):return sum((Decimal(str(r[key])) for r in rows),Decimal(0))
def buckets(rows,start,end,metric):
    data=defaultdict(Decimal)
    for r in rows:data[r['purchase_date'].strftime('%Y-%m')]+=1 if metric=='count' else Decimal(str(r[metric]))
    result=[];cursor=start.replace(day=1)
    while cursor<end:
        label=cursor.strftime('%Y-%m');result.append({'name':label,'value':float(data[label])})
        if cursor.year==9999 and cursor.month==12:break
        cursor+=relativedelta(months=1)
    return result

def normalize(rows):return [{'name':r.get('name') or r.get('email'),'value':float(r['value']),'email':r.get('email','')} for r in rows]

def flight_key(airline,number):
    text=str(number).strip()
    if re.fullmatch(r'[0-9]+',text):
        digits=text.lstrip("0")
        value=int(digits) if 0<len(digits)<=10 else 0
        if 0<value<=2147483647:return {'airline':airline,'number':value}
    else:
        rows=execute(Q['legacy_number'],{'airline':airline,'number':text})
        if len(rows)==1:return {'airline':rows[0]['airline_name'],'number':rows[0]['flight_num']}
    raise InputError('number','Enter a valid numeric flight number, or a known migrated flight code.')


def ticket_list():
    view=request.args.get('view','upcoming')
    if view not in FLIGHT_VIEWS:raise InputError('view','Choose a valid flight view.')
    start,end,_=date_range(None,None)
    rows=execute(Q['tickets'],dict(scope(),**source_filters(),view=view,start=start,end=end))
    instant=now()
    for row in rows:
        row['within_cutoff']=row['departure_time']-instant<timedelta(hours=24)
    booked=None
    previous=[]
    if g.user['role']=='customer' and view=='upcoming':
        selected=request.args.get('booked',type=int)
        booked=next((r for r in rows if r['ticket_id']==selected),None)
        if booked:
            previous=[r for r in rows if r['ticket_id']!=selected
                      and r['departure_time']<booked['arrival_time']
                      and r['arrival_time']>booked['departure_time']]
    return render_template('my_flights.html',booked=booked,previous=previous,title='My flights',subtitle='Every reservation, one clear view.',rows=rows,view=view)

def purchase_page():
    airline=request.values.get('airline','');number=request.values.get('number','');p=flight_key(airline,number)
    flight=one(Q['flight'],p)
    if not flight:abort(404,'We could not find this flight. Please choose a flight from search results.')
    if request.method=='POST':
        try:
            customer=g.user['identity'] if g.user['role']=='customer' else email('customer')
            with transaction():
                # The very first read in this transaction locks the flight/airplane.
                # A second request waits here, then counts the committed inventory.
                locked=one(Q['lock_flight'],p)
                if locked['departure_time']<=now() or locked['status'].lower() not in ('upcoming','delayed'):
                    raise InputError('purchase','This flight has departed or is no longer available for purchase.')
                passenger=one(Q['lock_customer'],{'identity':customer})
                if not passenger:raise InputError('customer','This customer must register before you can reserve a ticket.')
                if g.user['role']=='agent' and not one(Q['agent_assignment'],dict(p,identity=g.user['identity'])):
                    abort(403,'Your agent account has not been assigned to this airline. Ask an airline Admin for access.')
                customer=passenger['email']
                conflicts=execute(Q['booking_conflicts'],dict(p,customer=customer,
                    departure=locked['departure_time'],arrival=locked['arrival_time']))
                if conflicts and conflicts[0]['same_flight']:
                    message=('You already have a ticket for this flight.' if g.user['role']=='customer'
                             else 'Your customer already has a ticket for this flight.')
                    raise InputError('purchase',message)
                if one(Q['count_sold'],p)['sold']>=locked['seats']:raise InputError('purchase','This flight is sold out. Please choose another departure.')
                if conflicts:
                    # Bind consent to the exact itinerary. Never hold locks while the user decides.
                    context=(g.user['role'],g.user['identity'],customer,locked,conflicts)
                    digest=hashlib.sha256(repr(context).encode()).hexdigest().encode()
                    signer=TimestampSigner(current_app.secret_key,salt='booking-overlap')
                    try:
                        accepted=signer.unsign(request.form.get('ack',''),max_age=600)==digest
                    except BadSignature:
                        accepted=False
                    if not accepted:
                        visible=conflicts
                        if g.user['role']=='agent':
                            allowed={a for a in {f['airline_name'] for f in conflicts}
                                     if one(Q['agent_assignment'],dict(identity=g.user['identity'],airline=a))}
                            visible=[f if f['airline_name'] in allowed else None for f in conflicts]
                        return render_template('purchase.html',title='Review schedule conflict',
                            subtitle='No ticket has been issued.',flight=flight,customer=customer,
                            conflicts=visible,cutoff=now()+timedelta(hours=24),ack=signer.sign(digest).decode())
                available=one(Q['available_ticket'],p)
                ticket_id=available['ticket_id'] if available else execute(Q['insert_ticket'],p)['lastrowid']
                data=dict(p,ticket_id=ticket_id,customer=customer,purchase_date=today(),
                    agent_id=g.user.get('booking_agent_id') if g.user['role']=='agent' else None,
                    agent_email=g.user['identity'] if g.user['role']=='agent' else None)
                execute(Q['insert_purchase'],data)
                execute(Q['waitlist_leave'],dict(p,identity=customer))
                if data['agent_email']:execute(Q['insert_agent_identity'],data)
            flash('Reservation confirmed. Ticket #'+str(ticket_id)+' is ready in My flights.','success')
            if conflicts and g.user['role']=='customer':
                return redirect(url_for('customer.flights',booked=ticket_id))
            return redirect(url_for(g.user['role']+'.flights'))
        except InputError as error:
            g.errors[error.field]=str(error)
            flight=one(Q['flight'],p)
    return render_template('purchase.html',title='Confirm your flight',subtitle='A little closer to your next destination.',flight=flight),400 if g.errors else 200

def dashboard_data():
    start=today()-relativedelta(years=1);end=today()+timedelta(days=1)
    recent_sales=sales(start,end)
    if g.user['role']=='staff':
        upcoming=execute(Q['staff_flights'],dict(scope(),source='',destination='',view='upcoming',start=today(),end=today()+timedelta(days=30)))
        return dict(upcoming=upcoming,metrics=[('Upcoming flights',len(upcoming),'Next 30 days'),('Tickets sold',len(recent_sales),'Last 12 months'),('Gross revenue',total(recent_sales,'price'),'USD · last 12 months')])
    tickets=execute(Q['tickets'],dict(scope(),source='',destination='',start=None,end=None,view='upcoming'))
    if g.user['role']=='agent':
        rows=sales(today()-timedelta(days=29),end)
        metrics=[('Upcoming bookings',len(tickets),'Flights ahead'),('Commission',total(rows,'commission'),'USD · last 30 days'),('Tickets sold',len(rows),'Last 30 days')]
    else:metrics=[('Upcoming flights',len(tickets),'Your next journeys'),('Total spending',total(recent_sales,'price'),'USD · last 12 months'),('Tickets purchased',len(recent_sales),'Last 12 months')]
    return dict(upcoming=tickets,metrics=metrics)
