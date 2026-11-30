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
