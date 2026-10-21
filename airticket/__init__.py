import os
import secrets
import sqlite3
from pathlib import Path
import pymysql
from flask import Flask, flash, redirect, render_template, request, url_for
from .db import close_db
from .auth import bp as auth_bp, load_user, csrf_token


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True, instance_path=os.environ.get('INSTANCE_PATH'))
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    secret = os.environ.get('SECRET_KEY') or (config or {}).get('SECRET_KEY')
    if not secret:
        secret_path = Path(app.instance_path)/'session-secret'
        if not secret_path.exists():
            try:
                fd = os.open(secret_path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
                with os.fdopen(fd, 'w') as f:
                    f.write(secrets.token_hex(32))
            except FileExistsError:
                pass
        secret = secret_path.read_text()
    app.config.update(SECRET_KEY=secret,
        DATABASE=os.environ.get('SQLITE_PATH', str(Path(app.instance_path)/'airticket.sqlite')),
        DB_ENGINE=os.environ.get('DB_ENGINE','sqlite'),DB_HOST=os.environ.get('DB_HOST','127.0.0.1'),
        DB_PORT=int(os.environ.get('DB_PORT','3306')),DB_USER=os.environ.get('DB_USER','airticket'),
        DB_PASSWORD=os.environ.get('DB_PASSWORD',''),DB_NAME=os.environ.get('DB_NAME','airticket_part3'),
        DB_SOCKET=os.environ.get('DB_SOCKET',''),SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE')=='1',
        MAX_CONTENT_LENGTH=64*1024)
    if config:
        app.config.update(config)
    if app.config['DB_ENGINE'] not in ('mysql','sqlite'):
        raise ValueError('DB_ENGINE must be sqlite or mysql.')
    app.teardown_appcontext(close_db)
    app.before_request(load_user)
    app.jinja_env.globals['csrf_token'] = csrf_token
    app.register_blueprint(auth_bp)
    from .web import bp
    app.register_blueprint(bp)
    from .seed import register_commands
    register_commands(app)

    @app.errorhandler(ValueError)
    def invalid(error):
        return render_template('error.html', code=400, message=str(error)),400

    @app.errorhandler(sqlite3.IntegrityError)
    @app.errorhandler(pymysql.err.IntegrityError)
    def conflict(error):
        return render_template('error.html', code=409, message='The record already exists or references an unavailable record. No changes were saved.'),409

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def http_error(error):
        return render_template('error.html',code=error.code,message=error.description),error.code

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'"
        if request.path != '/static':
            response.headers['Cache-Control']='no-store'
        return response
    return app
