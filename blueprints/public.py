from datetime import datetime,timedelta
from flask import Blueprint,g,render_template,request
from services import InputError,now,source_filters
from db import execute
from queries import Q

bp=Blueprint('public',__name__)
@bp.get('/')
def home():
    rows=[];date=request.args.get('date','');p=dict(source_filters(),start=None,end=None,now=now())
    try:
        if date:
            p['start']=datetime.strptime(date,'%Y-%m-%d').date();p['end']=p['start']+timedelta(days=1)
        rows=execute(Q['search'],p)
    except ValueError:g.errors['date']='Choose a valid departure date.'
    return render_template('search.html',flights=rows,mode='search',airports=execute(Q['airports']))

@bp.get('/status')
def status():
    rows=[];number=request.args.get('number','').strip();date=request.args.get('date','')
    if number:
        try:
            start=datetime.strptime(date,'%Y-%m-%d').date() if date else None
            if not start and not request.args.get('airline','').strip():raise ValueError('Airline or date required')
            rows=execute(Q['status'],{'number':number,'start':start,'end':start+timedelta(days=1) if start else None,'airline':request.args.get('airline','').strip()})
        except ValueError:g.errors['date']='Choose an airline or an arrival/departure date.'
    return render_template('status.html',flights=rows,mode='status',airports=execute(Q['airports']))
