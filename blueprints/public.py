from datetime import datetime,timedelta
from flask import Blueprint,g,render_template,request
from services import InputError,now,source_filters,parse_date,flight_key
from db import execute
from queries import Q

bp=Blueprint('public',__name__)
def requested_day(message):
    try:
        raw = request.args.get('date', '').strip()
        start = parse_date(raw)
        if start.isoformat() != raw:
            raise ValueError
        return start, start + timedelta(days=1)
    except (ValueError, OverflowError):
        g.errors['date'] = message
        return None, None


@bp.get('/')
def home():
    # Only a bare visit browses inventory. Never broaden a partial search.
    params = dict(source_filters(), start=None, end=None, now=now())
    if any(k in request.args for k in ('source', 'destination', 'date')):
        for key, label in [('source', 'departure'), ('destination', 'destination')]:
            if not params[key]:
                g.errors[key] = f'Enter a {label} city or airport.'
        params['start'], params['end'] = requested_day('Choose a valid departure date.')
    rows = [] if g.errors else execute(Q['search'], params)
    return render_template('search.html', flights=rows, mode='search', airports=execute(Q['airports']))


@bp.get('/status')
def status():
    rows = []
    if request.args:
        start, end = requested_day('Choose a valid departure or arrival date.')
        number = request.args.get('number', '').strip()
        airline = request.args.get('airline', '').strip()
        if not number:
            g.errors['number'] = 'Enter a flight number.'
        if not g.errors:
            try:
                key = flight_key(airline, number)
                rows = execute(Q['status'], dict(key, start=start, end=end))
            except InputError as exc:
                g.errors['number'] = str(exc)
    return render_template('search.html', flights=rows, mode='status', airports=execute(Q['airports']))


@bp.get('/alternatives/<airline>/<int:number>')
def alternatives(airline, number):
    from db import one
    from flask import abort
    key = dict(airline=airline, number=number, now=now(),
               agent=g.user['identity'] if g.user and g.user['role']=='agent' else None)
    flight = one(Q['flight'], key)
    if not flight:
        abort(404)
    exact=request.args.get('match')=='exact'
    return render_template('alternatives.html', title='Compare prices' if exact else 'Alternative departures',
        exact=exact,flight=flight,rows=execute(Q['same_time' if exact else 'alternatives'],key))


@bp.get('/weekend')
def weekend():
    from decimal import Decimal, InvalidOperation
    from secrets import SystemRandom
    from services import today

    day = today()
    friday = day + timedelta(days=(4-day.weekday()) % 7)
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
