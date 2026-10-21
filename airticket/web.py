from datetime import datetime,timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from collections import defaultdict
from dateutil.relativedelta import relativedelta
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from .auth import require, now, stamp, field
from .db import run, one, transaction, lock_suffix
from .queries import Q

bp=Blueprint('web',__name__)
STATUSES=('upcoming','in-progress','delayed','completed','cancelled')


def execute(name,params):
    return run(Q[name],params)


def args():
    return {k:request.args.get(k,'').strip() for k in ('source','destination','start','end')}


def day(v):
    return datetime.strptime(v,'%Y-%m-%d')


def window(default_start,default_end):
    s,e=request.args.get('start',''),request.args.get('end','')
    if bool(s)!=bool(e):
        raise ValueError('Choose both start and end dates.')
    if s:
        start,end=day(s),day(e)+timedelta(days=1)
        if end<=start or end-start>timedelta(days=3660):
            raise ValueError('Use an ordered date range of at most ten years.')
        return start,end,True
    return default_start,default_end,False


def scope():
    return {'role':g.user['role'],'identity':g.user['identity'],'airline':g.user.get('airline_name',''),'now':stamp(now())}


def money(value):
    try:
        n=Decimal(str(value)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ValueError('Enter a valid price.')
    if not n.is_finite() or n<0 or n>Decimal('99999999.99'):
        raise ValueError('Price must be between 0 and 99,999,999.99.')
    return n


@bp.get('/')
def home():
    p=args();date=request.args.get('date','')
    p.update(now=stamp(now()),start=stamp(day(date)) if date else '',end=stamp(day(date)+timedelta(days=1)) if date else '')
    return render_template('search.html',flights=execute('search',p),date=date)


@bp.get('/status')
def status():
    rows=[]
    number=request.args.get('number','').strip();date=request.args.get('date','')
    if number:
        if not date:
            raise ValueError('Choose an arrival or departure date.')
        rows=execute('status',{'number':number,'airline':request.args.get('airline','').strip(),'start':stamp(day(date)),'end':stamp(day(date)+timedelta(days=1))})
    return render_template('status.html',flights=rows)


@bp.get('/dashboard')
@require('customer','agent','staff')
def dashboard():
    return render_template('dashboard.html')


@bp.get('/my-flights')
@require('customer','agent')
def my_flights():
    view=request.args.get('view','upcoming')
    if view not in ('upcoming','past','all'):
        raise ValueError('Unknown flight view.')
    p=scope();p.update(args(),view=view)
    if p['start'] or p['end']:
        start,end,_=window(now(),now());p.update(start=stamp(start),end=stamp(end))
    return render_template('my_flights.html',tickets=execute('my_tickets',p),view=view)


@bp.route('/purchase',methods=['GET','POST'])
@require('customer','agent')
def purchase():
    airline=request.values.get('airline','');number=request.values.get('number','')
    p={'airline':airline,'number':number}
    if request.method=='GET':
        flight=one(Q['purchase_flight'],p)
        if not flight:
            abort(404,'Flight not found.')
        return render_template('purchase.html',flight=flight)
    customer=g.user['identity'] if g.user['role']=='customer' else field('customer').lower()
    with transaction():
        # All booking transactions take this shared mutex first. It also protects
        # the original Part 2 integer ticket ID, which has no AUTO_INCREMENT.
        sequence=one('SELECT next_ticket FROM app_lock WHERE id=1'+lock_suffix())
        flight=one(Q['purchase_flight']+lock_suffix(),p)
        if not flight:
            abort(404,'Flight not found.')
        if str(flight['departure_time'])<=stamp(now()) or flight['status'] not in ('upcoming','delayed'):
            raise ValueError('Only future upcoming or delayed flights can be purchased.')
        if not one('SELECT email FROM customer WHERE email=:c',{'c':customer}):
            raise ValueError('The customer must register before a ticket can be purchased.')
        if g.user['role']=='agent' and not one(Q['agent_authorized'],dict(p,identity=g.user['identity'])):
            abort(403,'Your agent account has not been assigned to this airline.')
        if one(Q['sold'],p)['n']>=flight['seats']:
            raise ValueError('This flight is sold out.')
        ticket=sequence['next_ticket']
        run('UPDATE app_lock SET next_ticket=:n WHERE id=1',{'n':ticket+1})
        price=money(flight['price']);agent=g.user['identity'] if g.user['role']=='agent' else None
        commission=money(price*Decimal('.10')) if agent else Decimal('0')
        values=dict(p,ticket=ticket,customer=customer,agent=agent,now=stamp(now()),price=str(price),commission=str(commission))
        execute('insert_ticket',values);execute('insert_sale',values)
    flash(f'Ticket #{ticket} confirmed for {customer}. Total: USD {price:.2f}.','success')
    return redirect(url_for('web.my_flights'))


def monthly(rows,start,end,metric):
    buckets=defaultdict(Decimal)
    for r in rows:
        buckets[str(r['purchased_at'])[:7]]+=Decimal(str(r[metric])) if metric!='count' else 1
    cursor=start.replace(day=1,hour=0,minute=0,second=0)
    result=[]
    while cursor<end:
        key=cursor.strftime('%Y-%m');result.append({'name':key,'value':buckets[key]});cursor+=relativedelta(months=1)
    return result


def sales_for(start,end):
    return execute('sales',dict(scope(),start=stamp(start),end=stamp(end)))


@bp.get('/reports')
@require('customer','agent','staff')
def reports():
    current=now();role=g.user['role'];sections=[];metrics=[]
    if role=='customer':
        start,end,custom=window(current-relativedelta(years=1),current)
        rows=sales_for(start,end)
        metrics=[('Total spending',f"USD {sum(Decimal(str(r['paid_price'])) for r in rows):,.2f}"),('Tickets',len(rows))]
        chart_start=start if custom else current.replace(day=1,hour=0,minute=0,second=0)-relativedelta(months=5)
        sections.append({'title':'Monthly spending · purchase date','rows':monthly(sales_for(chart_start,end),chart_start,end,'paid_price'),'chart':'bar'})
    elif role=='agent':
        start,end,custom=window(current-timedelta(days=30),current)
        rows=sales_for(start,end);total=sum((Decimal(str(r['commission'])) for r in rows),Decimal(0))
        metrics=[('Commission',f'USD {total:,.2f}'),('Average per ticket',f'USD {total/len(rows) if rows else 0:,.2f}'),('Tickets sold',len(rows))]
        for name,title,months in [('top_customers_count','Top 5 customers · tickets in last 6 months',6),('top_customers_commission','Top 5 customers · commission in last year',12)]:
            sections.append({'title':title,'rows':execute(name,dict(scope(),start=stamp(current-relativedelta(months=months)),end=stamp(current))),'chart':'bar'})
    else:
        start,end,custom=window(current-relativedelta(years=1),current)
        rows=sales_for(start,end)
        metrics=[('Tickets sold',len(rows)),('Gross revenue',f"USD {sum(Decimal(str(r['paid_price'])) for r in rows):,.2f}")]
        sections.append({'title':'Monthly ticket sales · selected period','rows':monthly(rows,start,end,'count'),'chart':'bar'})
        for months,label in [(1,'last month'),(12,'last year')]:
            p=dict(scope(),start=stamp(current-relativedelta(months=months)),end=stamp(current))
            sections.append({'title':'Top 5 agents · ticket sales · '+label,'rows':execute('top_agents_count',p),'chart':'bar'})
            sections.append({'title':'Direct / indirect gross revenue · '+label,'rows':execute('revenue',p),'chart':'pie'})
            period_rows=sales_for(current-relativedelta(months=months),current)
            sections.append({'title':'Ticket count · '+label,'rows':[{'name':'Tickets sold','value':len(period_rows)}],'chart':None})
        p=dict(scope(),start=stamp(current-relativedelta(years=1)),end=stamp(current))
        sections.append({'title':'Top 5 agents · commission · last year','rows':execute('top_agents_commission',p),'chart':'bar'})
        frequent=execute('frequent_customers',p)
        sections.append({'title':'Most frequent customers · completed journeys · last year','rows':[r for r in frequent if r['value']==frequent[0]['value']] if frequent else [],'chart':'bar'})
        for months in (3,12):
            p=dict(scope(),start=stamp(current-relativedelta(months=months)),end=stamp(current))
            sections.append({'title':f'Top 3 destination cities · last {months} months','rows':execute('destinations',p),'chart':'bar'})
    return render_template('reports.html',sections=sections,metrics=metrics,start=start,end=end)


@bp.get('/staff/flights')
@require('staff')
def staff_flights():
    start,end,_=window(now(),now()+timedelta(days=30));p=dict(scope(),**args());p.update(start=stamp(start),end=stamp(end))
    rows=execute('staff_flights',p)
    return render_template('staff_flights.html',flights=rows,statuses=STATUSES)


@bp.get('/staff/passengers/<number>')
@require('staff')
def passengers(number):
    p=dict(scope(),number=number)
    if not one('SELECT flight_num FROM flight WHERE airline_name=:airline AND flight_num=:number',p):
        abort(404,'Flight not found in your airline.')
    return render_template('table.html',title=f'Passenger manifest · {number}',rows=execute('passengers',p))


@bp.get('/staff/customer')
@require('staff')
def customer_history():
    customer=request.args.get('customer','').strip().lower()
    return render_template('customer_history.html',rows=execute('customer_history',dict(scope(),customer=customer)) if customer else [])


@bp.post('/staff/status')
@require('staff',permission='Operator')
def change_status():
    status=field('status',20)
    if status not in STATUSES:
        raise ValueError('Choose a valid flight status.')
    p=dict(scope(),number=field('number',10),status=status)
    with transaction():
        if not one('SELECT flight_num FROM flight WHERE airline_name=:airline AND flight_num=:number'+lock_suffix(),p):
            abort(404,'Flight not found in your airline.')
        execute('change_status',p)
    flash('Flight status updated.','success');return redirect(url_for('web.staff_flights'))


@bp.route('/staff/manage',methods=['GET','POST'])
@require('staff',permission='Admin')
def manage():
    if request.method=='POST':
        action=field('action');p=scope()
        with transaction():
            if action=='flight':
                p.update(number=field('number',10),source=field('source',100),destination=field('destination',100),
                         departure=stamp(datetime.strptime(field('departure',16),'%Y-%m-%dT%H:%M')),
                         arrival=stamp(datetime.strptime(field('arrival',16),'%Y-%m-%dT%H:%M')),
                         price=str(money(field('price',20))),plane=int(field('plane',10)))
                if p['arrival']<=p['departure'] or p['departure']<=stamp(now()) or p['source']==p['destination']:
                    raise ValueError('Use different airports, future departure, and arrival after departure (UTC).')
                if not one('SELECT id FROM airplane WHERE airline_name=:airline AND id=:plane',p):
                    raise ValueError('Choose an airplane owned by your airline.')
                execute('insert_flight',p)
            elif action=='plane':
                p.update(id=int(field('id',10)),seats=int(field('seats',10)))
                if not 0<p['id']<=2147483647 or not 0<p['seats']<=1000:
                    raise ValueError('Use a positive 32-bit plane ID and capacity from 1 to 1000.')
                execute('insert_plane',p)
            elif action=='airport':
                p.update(name=field('name',100),city=field('city',100))
                airport=one('SELECT * FROM airport WHERE name=:name',p)
                if airport and airport['city']!=p['city']:
                    raise ValueError('An airport with that name already belongs to another city.')
                if not airport:
                    execute('insert_airport',p)
                if not one('SELECT * FROM airline_airport WHERE airline_name=:airline AND airport_name=:name',p):
                    execute('airport_link',p)
            elif action=='grant':
                p.update(username=field('username',50),permission=field('permission',20))
                if p['permission'] not in ('Admin','Operator'):
                    raise ValueError('Permission must be Admin or Operator.')
                if not one('SELECT username FROM airline_staff WHERE username=:username AND airline_name=:airline',p):
                    abort(403,'You can grant permissions only to staff of your airline.')
                if not one('SELECT username FROM staff_permission WHERE username=:username AND permission=:permission',p):
                    execute('grant',p)
            elif action=='agent':
                p['email']=field('email').lower()
                if not one('SELECT email FROM booking_agent WHERE email=:email',p):
                    raise ValueError('The booking agent must register first.')
                if not one('SELECT * FROM agent_works_for WHERE booking_agent_email=:email AND airline_name=:airline',p):
                    execute('assign_agent',p)
            else:
                raise ValueError('Unknown management action.')
        flash('Changes saved for your airline. Current records appear below.','success')
        return redirect(url_for('web.manage'))
    p=scope()
    return render_template('manage.html',planes=run('SELECT * FROM airplane WHERE airline_name=:airline ORDER BY id',p),
        airports=run('SELECT * FROM airport ORDER BY name'),staff=run('SELECT username FROM airline_staff WHERE airline_name=:airline ORDER BY username',p),
        agents=run('SELECT booking_agent_email FROM agent_works_for WHERE airline_name=:airline ORDER BY booking_agent_email',p),
        permissions=run('SELECT p.username,p.permission FROM staff_permission p JOIN airline_staff s ON p.username=s.username WHERE s.airline_name=:airline ORDER BY p.username,p.permission',p),
        airline_airports=run('SELECT airport_name FROM airline_airport WHERE airline_name=:airline ORDER BY airport_name',p))
