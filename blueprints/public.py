from datetime import datetime,timedelta
from flask import Blueprint,g,render_template,request
from services import InputError,now,source_filters,parse_date,flight_key
from db import execute
from queries import Q

bp=Blueprint('public',__name__)
@bp.get('/')
def home():
    rows=[];date=request.args.get('date','');p=dict(source_filters(),start=None,end=None,now=now())
    try:
        if date:
            p['start']=parse_date(date);p['end']=p['start']+timedelta(days=1)
        rows=execute(Q['search'],p)
    except (ValueError,OverflowError):g.errors['date']='Choose a valid departure date.'
    return render_template('search.html',flights=rows,mode='search',airports=execute(Q['airports']))

@bp.get('/status')
def status():
    rows=[];number=request.args.get('number','').strip();date=request.args.get('date','')
    if number:
        try:
            start=parse_date(date) if date else None
            if not start and not request.args.get('airline','').strip():raise ValueError('Airline or date required')
            key=flight_key(request.args.get('airline','').strip(),number)
            rows=execute(Q['status'],dict(key,start=start,end=start+timedelta(days=1) if start else None))
        except InputError as error:g.errors[error.field]=str(error)
        except (ValueError,OverflowError):g.errors['date']='Choose an airline or an arrival/departure date.'
    return render_template('status.html',flights=rows,mode='status',airports=execute(Q['airports']))


@bp.get('/alternatives/<airline>/<int:number>')
def alternatives(airline, number):
    from db import one
    from flask import abort
    key = dict(airline=airline, number=number, now=now(),
               agent=g.user['identity'] if g.user and g.user['role']=='agent' else None)
    flight = one(Q['flight'], key)
    if not flight:
        abort(404)
    return render_template('alternatives.html', flight=flight, rows=execute(Q['alternatives'], key))


@bp.get('/weekend')
def weekend():
    from decimal import Decimal, InvalidOperation
    from secrets import SystemRandom
    from services import today

    day = today()
    friday = day + timedelta(days=4-day.weekday())
    selected = request.args.get('friday', friday.isoformat())
    origin = request.args.get('origin', '').strip()
    deadline = request.args.get('deadline', '22:00')
    budget = request.args.get('budget', '800')
    rows = []
    error = None
    if request.args:
        try:
            start = parse_date(selected)
            if start.weekday()!=4:
                raise ValueError('Select a Friday for your departure weekend.')
            cutoff = datetime.strptime(deadline, '%H:%M').time()
            end = datetime.combine(start+timedelta(days=2), cutoff)
            amount = Decimal(budget)
            if not amount.is_finite() or not 0 < amount <= 199999999 or amount.as_tuple().exponent < -2:
                raise ValueError('Enter a positive total budget with up to two decimal places.')
            if not origin or len(origin)>50:
                raise ValueError('Enter a departure airport or city.')
            rows = execute(Q['weekend_pairs'], dict(start=start, end=end, budget=amount, origin=origin,
                now=now(), agent=g.user['identity'] if g.user and g.user['role']=='agent' else None))
            SystemRandom().shuffle(rows)
        except (InvalidOperation, OverflowError):
            error = 'Check the weekend dates and total budget.'
        except ValueError as exc:
            error = str(exc) if str(exc).startswith(('Select ', 'Enter ')) else 'Choose a valid Friday and Sunday return time.'
    return render_template('weekend.html', selected=selected, origin=origin, budget=budget, deadline=deadline,
                           rows=rows, searched=bool(request.args), error=error), 400 if error else 200
