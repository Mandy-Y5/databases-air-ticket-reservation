from datetime import timedelta
from dateutil.relativedelta import relativedelta
from flask import Blueprint,g,render_template
from auth import login_required
from services import dashboard_data,ticket_list,purchase_page,today,date_range,sales,total,buckets,InputError

bp=Blueprint('customer',__name__,url_prefix='/customer')
@bp.get('/home')
@login_required('customer')
def home():return render_template('home.html',title='Your next journey starts here.',subtitle='Good to see you. Let’s make room for somewhere new.',**dashboard_data())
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
