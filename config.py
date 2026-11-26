"""Environment-backed database credentials; no real passwords in source control."""
import os
class Config:
    SECRET_KEY=os.environ.get('SECRET_KEY')
    DB_HOST=os.environ.get('DB_HOST','127.0.0.1')
    DB_PORT=int(os.environ.get('DB_PORT','3306'))
    DB_NAME=os.environ.get('DB_NAME','waypoint_official')
    DB_USER=os.environ.get('DB_USER','waypoint')
    DB_PASSWORD=os.environ.get('DB_PASSWORD','')
    DB_SOCKET=os.environ.get('DB_SOCKET') or None
    SESSION_COOKIE_HTTPONLY=True
    SESSION_COOKIE_SAMESITE='Lax'
    SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE')=='1'
    PERMANENT_SESSION_LIFETIME=43200
    MAX_CONTENT_LENGTH=64*1024
