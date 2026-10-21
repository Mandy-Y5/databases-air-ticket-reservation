# Databases Project — Air Ticket Reservation System

**Course:** Databases (CSCI-SHU 213), NYU Shanghai  
**Project:** Web-based Air Ticket Reservation System · Part 3

Runnable CSCI-SHU 213 Project Part 3 application: Flask, server-rendered HTML/CSS/JavaScript, MySQL/MariaDB, plus a SQLite quick-demo mode. English interface; Chinese startup guide below.

## Schema provenance - please read

The professor's **Part 1 v1 ER diagram** was retrieved and visually inspected. The prior chat's final Part 2 relational conversion was also retrieved. A separate professor-authored **Part 2 SQL solution was not available**. This implementation uses the v1-derived conversion as its current baseline; it must not be represented as verified against the unavailable professor Part 2 solution. Future adaptation is isolated in `sql/`, `airticket/queries.py`, `airticket/auth.py`, and the fixture/import layer. See `docs/SCHEMA.md`.

## Quick start (Python 3.10 or later)

macOS/Linux, from the extracted folder:

```sh
bash start.sh
```

Windows: run `start.bat` from Command Prompt. Python and an internet connection for the initial package installation are required. Open **http://127.0.0.1:5001**. Initial launch creates fictional demo data. Existing data is never dropped or reseeded by the launcher. Stop the server with Ctrl+C.

Manual alternative:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app run init-db
python -m flask --app run seed-demo
python run.py
```

On Windows, activate with `.venv\Scripts\activate`. Run initialization only once in an empty dedicated database. If the default SQLite file already exists, skip `init-db` and `seed-demo`.

## Demo accounts

All seeded passwords: **DemoPass123!**. All details are fictional.

| Role | Email / username | Agent ID | Permissions / airline |
|---|---|---|---|
| Customer | alice@example.com | - | Own tickets/spending |
| Customer | bob@example.com | - | Own tickets/spending |
| Booking agent | agent@example.com | 1001 | China Eastern |
| Booking agent | unassigned@example.com | 1002 | No airline; cannot book |
| Booking agent | other-agent@example.com | 1003 | Demo Air |
| Airline staff | admin | - | Admin + Operator, China Eastern |
| Airline staff | operator | - | Operator only, China Eastern |
| Airline staff | staff | - | No permissions, China Eastern |
| Airline staff | otheradmin | - | Admin + Operator, Demo Air |

Choose the correct role on the sign-in form. Staff use a username; customers and agents use email. Agents must also enter their ID.

Seed dates move with the initialization date: 12 months of completed flights, recent purchases, and five future flights per airline. MU105 has one remaining seat for a sold-out demonstration. Flight numbers are unique **within an airline**, as in the v1-derived key.

## MySQL / MariaDB (course database mode)

1. Start a MySQL 8+ or MariaDB 10.4+ server. XAMPP MariaDB works.
2. With your database administrator account, create a **new** database and a dedicated account. Do not drop your existing Part 2 tables.

```sql
CREATE DATABASE airticket_part3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'airticket'@'localhost' IDENTIFIED BY 'choose-a-local-password';
GRANT ALL PRIVILEGES ON airticket_part3.* TO 'airticket'@'localhost';
```

3. Set environment variables in the terminal where you will run Flask. The application reads environment variables; it does **not** auto-load `.env` files.

```sh
export DB_ENGINE=mysql
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_NAME=airticket_part3
export DB_USER=airticket
export DB_PASSWORD='choose-a-local-password'
# Optional XAMPP local socket; use the actual socket on your computer:
# export DB_SOCKET=/Applications/XAMPP/xamppfiles/var/mysql/mysql.sock
python -m flask --app run init-db
python -m flask --app run seed-demo
python -m flask --app run check-db
python run.py
```

Use `set NAME=value` in Windows Command Prompt or `$env:NAME='value'` in PowerShell. After activation, `python` refers to your virtual environment. The schema is also available directly in `sql/schema_mysql.sql`; use **either** SQL import **or** `init-db`, not both. SQLite SQL is in `sql/schema_sqlite.sql`.

The application never creates a MySQL database or drops tables. Initializers refuse existing table names. Test fixtures create and remove only random `air213_test_*` databases.

## Features

- Public source/destination city-or-airport search, departure date search, and flight status by number plus arrival/departure day.
- Customer: registration, sign-in, upcoming/past/all purchased flights, purchase, yearly/custom spending, monthly chart.
- Agent: separate sign-in including ID, purchases for registered customers only on assigned airlines, own tickets, commission total/average/count, top customers by sales and commission.
- Staff: own-airline 30-day schedule and date/route filters, passenger manifests, customer history, sales reports, agent rankings, most frequent customers, destination rankings, direct/indirect revenue pie charts.
- Admin: create flights, add airplanes/airports, grant Admin/Operator within own airline, assign registered agents.
- Operator: update status within own airline. Admin does not implicitly confer Operator; the demo admin has both.
- Server-side role/permission checks, database-backed revocable sessions, CSRF protection, parameter binding, escaped output, atomic inventory and sale writes.

A ticket purchase is a simulated reservation, not a payment transaction. No money is collected. All prices are USD and flight/report times are UTC.

## Submission documents

- `docs/FILE_LIST.md`: every application file and its purpose.
- `docs/USE_CASES_AND_QUERIES.md`: every required use case, query, parameter source, authorization, and report semantics.
- `docs/SCHEMA.md`: provenance, original keys, Part 3 additions, future professor-schema adaptation, import instructions.
- `docs/TESTING_AND_DEMO.md`: executed checks and a professor-demo walkthrough.
- `docs/CONTRIBUTIONS.md`: individual-work/AI-assistance statement; no invented teammate contributions.
- `docs/PROJECT_REPORT.pdf`: readable combined documentation.

## Tests

```sh
python -m pytest tests -q
```

Optional full MySQL/MariaDB suite against **isolated random test databases** (the test user needs CREATE/DROP DATABASE):

```sh
TEST_DB_ENGINE=mysql DB_ENGINE=mysql DB_USER=root DB_SOCKET=/actual/local/mysql.sock python -m pytest tests -q
```

Normal application accounts do not need CREATE/DROP DATABASE. For TCP tests, set DB_HOST/DB_PORT/DB_PASSWORD instead of DB_SOCKET. Use a disposable/local test service.

## 中文启动说明

1. 解压完整文件夹，不要只复制 `run.py`。
2. 安装 Python 3.10 或更高版本。
3. macOS 在文件夹内运行 `bash start.sh`；Windows 运行 `start.bat`。
4. 浏览器打开 http://127.0.0.1:5001，使用上面的演示账号。所有演示密码都是 `DemoPass123!`。
5. 默认 SQLite 便于立即演示；数据库课程演示建议按上文切换 MySQL/MariaDB，两个模式使用相同业务代码。
6. 老师的 Part 1 v1 原图已经核对；独立的 Part 2 标准 SQL 尚未取得。收到后需做字段映射、测试数据迁移和回归测试，再确定最终提交版本。

## Practical limits

This is a local classroom application, not an airline payment service. No cancellation/refund, payment gateway, seat assignment, connecting itinerary, or multi-currency feature was required. Registration stores the required customer profile but does not integrate external identity verification. Airports are global v1 entities; a small association table records which airline an Admin adds an airport for. Aircraft scheduling conflicts and per-seat maps are outside this assignment. A global purchase mutex favors correctness and understandable coursework code over high-volume throughput. Raw SQL writes outside the application can bypass application business rules; use the app for bookings and run `check-db` after controlled imports.

For remote hosting, configure a production WSGI server and HTTPS, set `COOKIE_SECURE=1` and a stable `SECRET_KEY`; do not publish the seeded credentials or use Flask's development server as a production host. No remote site has been deployed in this task.
