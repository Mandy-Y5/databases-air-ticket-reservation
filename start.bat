@echo off
cd /d "%~dp0"
py -3 -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
if not defined DB_ENGINE set DB_ENGINE=sqlite
if "%DB_ENGINE%"=="sqlite" (
  if not defined SQLITE_PATH set SQLITE_PATH=instance\airticket.sqlite
)
if "%DB_ENGINE%"=="sqlite" (
  if not exist "%SQLITE_PATH%" (
    .venv\Scripts\python -m flask --app run init-db
    if errorlevel 1 exit /b 1
    .venv\Scripts\python -m flask --app run seed-demo
    if errorlevel 1 exit /b 1
  )
)
.venv\Scripts\python run.py
