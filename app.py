"""Waypoint Flask factory and blueprint registration."""
import os,secrets
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
import pymysql
from flask import Flask,render_template,g,request,flash
from config import Config
from db import close_db
from auth import load_identity,csrf_token,home_endpoint


def create_app(config=None):
    app=Flask(__name__,instance_relative_config=True,instance_path=os.environ.get('INSTANCE_PATH'))
    app.config.from_object(Config)
    if config:app.config.update(config)
    if not app.config.get('SECRET_KEY'):
        Path(app.instance_path).mkdir(parents=True,exist_ok=True)
        path=Path(app.instance_path)/'session-secret'
        if not path.exists():
            try:
                fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
                with os.fdopen(fd,'w') as f:f.write(secrets.token_hex(32))
            except FileExistsError:pass
        app.config['SECRET_KEY']=path.read_text()
    app.before_request(load_identity);app.teardown_appcontext(close_db)
    from blueprints import public,auth_routes,customer,agent,staff
    for module in [public,auth_routes,customer,agent,staff]:app.register_blueprint(module.bp)
    from cli import register_cli
    register_cli(app)
    app.jinja_env.globals.update(csrf_token=csrf_token,home_endpoint=home_endpoint)
    app.jinja_env.filters['inclusive_end']=lambda end:end-timedelta(days=1)
    app.jinja_env.filters['commission']=lambda value:Decimal(str(value))*Decimal('0.10')
    app.jinja_env.filters['usd']=lambda value:format(value or 0,',.2f')
    app.jinja_env.filters['duration']=lambda minutes:str(int(minutes)//60)+'h '+str(int(minutes)%60).zfill(2)+'m'
    app.jinja_env.filters['status_class']=lambda status:{'completed':'arrived'}.get(status.lower().replace(' ','-'),status.lower().replace(' ','-'))

    @app.after_request
    def private_pages(response):
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.context_processor
    def context():return {'errors':getattr(g,'errors',{})}

    from services import InputError,FLIGHT_VIEWS,refresh_flights
    app.before_request(refresh_flights)
    app.jinja_env.globals.update(flight_views=FLIGHT_VIEWS)

    @app.errorhandler(InputError)
    def validation(error):
        return render_template('error.html',title='Check your entries',code=400,message=str(error)),400

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(409)
    @app.errorhandler(404)
    def error(error):return render_template('error.html',title='Let’s get you back on course',code=error.code,message=error.description),error.code

    @app.errorhandler(pymysql.err.IntegrityError)
    def conflict(error):return render_template('error.html',title='This record could not be saved',code=409,message='A record already exists or one of its related records is unavailable. Return to the form and check your entries.'),409

    @app.after_request
    def headers(response):
        response.headers['Cache-Control']='no-store' if request.endpoint!='static' else 'public, max-age=3600'
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
        response.headers['Referrer-Policy']='same-origin'
        return response
    return app

if __name__=='__main__':create_app().run(host='127.0.0.1',port=int(os.environ.get('PORT','5001')),debug=False)
