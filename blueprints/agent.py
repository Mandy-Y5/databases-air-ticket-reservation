from datetime import timedelta
from dateutil.relativedelta import relativedelta
from flask import Blueprint,g,render_template
from auth import login_required
from services import dashboard_data,ticket_list,purchase_page,today,date_range,sales,total,report_params,normalize
from db import execute
from queries import Q

bp=Blueprint('agent',__name__,url_prefix='/agent')
@bp.get('/home')
@login_required('agent')
def home():
    airlines=execute(Q['authorized_airlines'],dict(identity=g.user['identity']))
    return render_template('home.html',title='Great journeys, expertly arranged.',
        subtitle='Your bookings, customers and earnings in one place.',
        authorized_airlines=airlines,**dashboard_data())
@bp.get('/flights')
@login_required('agent')
def flights():return ticket_list()
@bp.route('/purchase',methods=['GET','POST'])
@login_required('agent')
def purchase():return purchase_page()
@bp.get('/commission')
@login_required('agent')
def commission():
    start,end,_=date_range(today()-timedelta(days=29),today()+timedelta(days=1));rows=sales(start,end);amount=total(rows,'commission')
    return render_template('commission.html',title='My commission',subtitle='A clear picture of what you’ve earned.',filters=True,start=start,end=end,
        metrics=[('Total commission',amount,'USD · selected period'),('Average per ticket',amount/len(rows) if rows else 0,'USD · 10% commission'),('Tickets sold',len(rows),'Selected period')],
        sections=[],sale_rows=rows)
@bp.get('/customers')
@login_required('agent')
def customers():
    end=today()+timedelta(days=1)
    sections=[{'title':'Top customers by tickets','subtitle':'Past 6 months · tickets booked','kind':'bar','rows':normalize(execute(Q['top_customers_tickets'],report_params(today()-relativedelta(months=6),end)))},
              {'title':'Top customers by commission','subtitle':'Past year · USD commission','kind':'bar','rows':normalize(execute(Q['top_customers_commission'],report_params(today()-relativedelta(years=1),end)))}]
    return render_template('top_customers.html',title='Your top customers',subtitle='The travelers who keep your business moving.',sections=sections,metrics=[],filters=False)
