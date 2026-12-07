from urllib.parse import urlsplit
from datetime import timedelta
from dateutil.relativedelta import relativedelta
from flask import Blueprint,abort,g,redirect,render_template,request,url_for
from db import execute,one,transaction
from queries import Q
from auth import login_required
from services import dashboard_data,ticket_list,purchase_page,today,date_range,sales,total,buckets,InputError,now

bp=Blueprint('customer',__name__,url_prefix='/customer')
@bp.get('/home')
@login_required('customer')
def home():return render_template('home.html',title='Your next journey starts here.',subtitle='Good to see you. Let’s make room for somewhere new.',waitlist_entries=execute(Q['my_waitlist'],{'identity':g.user['identity']}),**dashboard_data())
@bp.get('/flights')
@login_required('customer')
def flights():return ticket_list()
@bp.route('/purchase',methods=['GET','POST'])
@login_required('customer')
def purchase():return purchase_page()
@bp.get('/spending')
@login_required('customer')
def spending():
    start,end,custom=date_range(today()-relativedelta(years=1),today()+timedelta(days=1))
    rows=sales(start,end);chart_start=start if custom else today().replace(day=1)-relativedelta(months=5)
    return render_template('spending.html',title='Track my spending',subtitle='See where your travels take you, and what they cost.',
        metrics=[('Total spending',total(rows,'price'),'USD · selected period'),('Tickets purchased',len(rows),'Selected period')],
        sections=[{'title':'Monthly spending','subtitle':'Purchase month · USD','kind':'bar','rows':buckets(sales(chart_start,end),chart_start,end,'price')}],
        filters=True,start=start,end=end)


def waitlist_origin(airline, number):
    # Keep a safe GET destination across join/leave redirects, including search filters.
    fallback=(url_for('public.home'), 'Back to flights')
    raw=request.values.get('origin') or request.referrer or ''
    try:
        target=urlsplit(raw)
    except ValueError:
        return fallback
    if target.netloc and (target.scheme,target.netloc)!=(request.scheme,request.host):
        return fallback
    if target.scheme and not target.netloc:
        return fallback
    labels={url_for('public.home'):'Back to flights',
            url_for('public.status'):'Back to flight status',
            url_for('public.weekend'):'Back to weekend roulette',
            url_for('customer.home'):'Back to overview',
            url_for('customer.flights'):'Back to my flights',
            url_for('public.alternatives',airline=airline,number=number):'Back to alternatives'}
    if target.path==url_for('customer.purchase'):
        return url_for('customer.purchase',airline=airline,number=number),'Back to reservation'
    if target.path not in labels:
        return fallback
    return target.path+('?' + target.query if target.query else ''),labels[target.path]


@bp.route('/waitlist/<airline>/<int:number>', methods=['GET', 'POST'])
@login_required('customer')
def waitlist(airline, number):
    origin,back_label=waitlist_origin(airline,number)
    key = dict(airline=airline, number=number, identity=g.user['identity'])
    if request.method == 'POST':
        with transaction():
            flight = one(Q['lock_flight'], key)
            if not flight:
                abort(404)
            if request.form.get('action') == 'leave':
                execute(Q['waitlist_leave'], key)
            else:
                if flight['departure_time'] <= now() or flight['status'].lower() not in ('upcoming', 'delayed'):
                    abort(400, 'This flight is no longer open for standby.')
                if one(Q['count_sold'], key)['sold'] < flight['seats']:
                    abort(400, 'Seats are available. Select this flight to book.')
                if one(Q['already_booked'], key):
                    abort(400, 'You already have a ticket for this flight.')
                execute(Q['waitlist_join'], key)
        return redirect(url_for('.waitlist', airline=airline, number=number, origin=origin))
    flight = one(Q['flight'], key)
    if not flight:
        abort(404)
    return render_template('waitlist.html', title='Flight waitlist', flight=flight, origin=origin, back_label=back_label,
                           open_flight=flight['departure_time']>now() and flight['status'].lower() in ('upcoming','delayed'),
                           place=one(Q['waitlist_position'], key))

@bp.get('/calendar')
@login_required('customer')
def calendar_view():
    import calendar
    from datetime import datetime
    from services import scope
    try:
        first=datetime.strptime(request.args.get('month',today().strftime('%Y-%m')), '%Y-%m').date()
        if not 1001 <= first.year <= 9998:
            abort(400)
    except ValueError:
        abort(400,'Choose a valid month.')
    step=relativedelta(months=1)
    trips={}
    for row in execute(Q['tickets'],dict(scope(),view='all',source='',destination='',start=first,end=first+step)):
        trips.setdefault(row['departure_time'].date(),[]).append(row)
    return render_template('trip_calendar.html',title='Flight calendar',first=first,prev=first-step,
        following=first+step,weeks=calendar.Calendar().monthdatescalendar(first.year,first.month),
        trips=trips,today=today())


@bp.route('/tickets/<int:ticket_id>/cancel',methods=['GET','POST'])
@login_required('customer')
def cancel(ticket_id):
    from flask import flash
    key=dict(identity=g.user['identity'],id=ticket_id)
    trip=one(Q['owned_trip'],key)
    if not trip:
        abort(404)
    if request.method=='GET':
        return render_template('cancel_trip.html',title='Review cancellation',trip=trip,
            deadline=trip['departure_time']-timedelta(hours=24),allowed=can_cancel(trip,now()))
    if request.form.get('confirm')!='yes':
        abort(400,'Confirm cancellation first.')
    with transaction():
        one(Q['lock_flight'],dict(airline=trip['airline_name'],number=trip['flight_num']))
        one(Q['lock_customer'],key)
        current=one(Q['locked_trip'],key)
        if not current or any(current[k]!=trip[k] for k in ('airline_name','flight_num')):
            abort(409,'Reservation changed. Refresh My flights.')
        if not can_cancel(current,now()):
            abort(409,'Cancellation requires an upcoming or delayed flight at least 24 hours away.')
        execute(Q['unlink_agent'],key)
        execute(Q['cancel_trip'],key)
        execute(Q['release_ticket'],key)
    flash(f'Ticket #{ticket_id} cancelled. No payment was processed.','success')
    return redirect(url_for('.flights'),303)


def can_cancel(trip,instant):
    return trip['status'].lower() in ('upcoming','delayed') and trip['departure_time']-instant>=timedelta(hours=24)
