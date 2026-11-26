# Waypoint · Databases Project

**NYU Shanghai · Databases CSCI-SHU 213 · Project Part 3**  
A complete Flask/Jinja2 air ticket reservation application backed by **real MySQL**, with customer, booking-agent and airline-staff workspaces.

Waypoint includes all 27 use cases in the supplied build brief: public search/status, all three registrations and logins, atomic ticket purchases, spending/commission reports, customer/agent rankings, airline operations, permission grants and agent assignments. The interface uses IBM Plex Sans/Mono, custom CSS, inline SVG icons and Chart.js.

## Professor Part 1 v1 baseline

This revision uses the user-supplied **full-mark Project 2 submission** as the authoritative relational schema: `reference/project2_submission/01_create_tables-2.sql`, accompanied by its PDF diagram, insert script and query results. Its ten core CREATE TABLE definitions match this application, except the documented ticket AUTO_INCREMENT allocator. The professor Project 1 text and v1 ER remain supporting references. The submission is the user's work, not a separately retrieved professor Part 2 solution.

- Airline/airport identifiers are `airline.name` and `airport.name`; airplane is keyed by `(airline_name, id)` and flight by `(airline_name, flight_num)`.
- `booking_agent.email` is the primary key. `booking_agent_ID` is an additional credential and is not assigned an unsupported global UNIQUE constraint.
- `ticket` holds the customer email and nullable assisting agent email, mapping v1's purchases, assist_by and for relationships. Direct tickets have no assisting agent. Agent IDs are displayed by joining the email-keyed agent.
- Staff's multivalued permission is `staff_permission`; airline assignments are `agent_works_for`. Staff may have Admin, Operator, both or neither.
- A small **date-only `ticket_purchase` table** supports Part 3's purchase-date reports. It is explicitly an application extension, not an attribute shown in the professor's v1 ER diagram. AUTO_INCREMENT allocates the original integer ticket key without changing its meaning.

Agent sign-in now requires **email + password + agent ID**, as stated in Project 1. Staff sign in with a unique **username**, which need not be an email. Public flight status accepts airline + flight number without requiring a date; the Part 3 arrival/departure-date option is also retained. Staff reports include flight-status counts required by Project 1.

Existing data can be copied from the previous pasted-schema version into an empty new database using `migrate_legacy.py`. The source is never modified; no purchase dates are fabricated. See `docs/TEACHER_ALIGNMENT.md` and `docs/SCHEMA_AND_CONVENTIONS.md`.

## 1. Install dependencies

Python 3.10+ and a running MySQL 8.0+ server are required. MariaDB 10.4+ also works and was tested.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows: `py -3 -m venv .venv`, then `.venv\Scripts\activate`. PyMySQL's RSA extra supports MySQL 8 password authentication. No SQLite fallback is used in this revision.

## 2. Create a new database

Connect with a MySQL administrator account. Use a **new** database rather than overwriting the earlier project database:

```sql
CREATE DATABASE waypoint_v1 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'waypoint'@'localhost' IDENTIFIED BY 'choose-your-local-password';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, REFERENCES ON waypoint_v1.* TO 'waypoint'@'localhost';
```

For a remote application host, use an appropriately restricted host for that account. Database creation is an administrator operation; the application does not create or drop databases.

## 3. Configure credentials

`config.py` reads environment variables. `.env.example` is a reference, not an auto-loaded configuration file. Export variables in the same terminal where you start the app:

```sh
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_NAME=waypoint_v1
export DB_USER=waypoint
export DB_PASSWORD='choose-your-local-password'
# Optional local socket, if using one instead of TCP:
# export DB_SOCKET=/actual/path/to/mysql.sock
```

Windows Command Prompt: `set DB_NAME=waypoint_v1` (and similarly for the other variables). PowerShell: `$env:DB_NAME='waypoint_v1'`. Never commit real database passwords.

## 4. Initialize and launch

Run initialization and seeding **once** in the empty database:

```sh
python -m flask --app app init-db
python -m flask --app app seed-demo
python -m flask --app app check-db
python app.py
```

Open **http://127.0.0.1:5001/**. Later launches can use `bash start.sh` or Windows `start.bat` after the database variables are exported. The launchers never drop tables, reinitialize or reseed existing data. Use Ctrl+C to stop the local web server.

Alternatively, use your MySQL client to import `schema.sql` then `seed.sql` into the selected database. Use either the CLI initializers or direct SQL import, not both. `schema.sql` deliberately contains no DROP commands.

For a production WSGI process on macOS/Linux:

```sh
export SECRET_KEY='a-long-random-secret-kept-out-of-source-control'
export COOKIE_SECURE=1
.venv/bin/gunicorn 'app:create_app()' --bind 127.0.0.1:5001 --workers 2
```

Terminate HTTPS at your reverse proxy and keep MySQL private. Use `COOKIE_SECURE=1` only with HTTPS; localhost HTTP demonstrations use the default. Without an explicit secret, a random secret is generated once in the local `instance/` folder. `INSTANCE_PATH` can relocate that state, and `PORT` can change the development-server port.

## Demo accounts

**All rolling-demo seeded passwords are `password123`, stored as MD5 as explicitly required.** Customers sign in with email/password. Agents must also enter their listed agent ID. Staff use the username field; seeded staff happen to have email-shaped usernames.

| Account type | Email / username | Details |
|---|---|---|
| Customer | alice@example.com | Rich travel history and spending charts |
| Customer | bob@example.com | Also available as an agent booking target |
| Customer | clara@example.com | Registered traveler |
| Customer | dan@example.com | Registered traveler |
| Customer | ethan@example.com | Registered traveler |
| Customer | fatima@example.com | Registered traveler |
| Booking agent | agent@example.com | ID 1001, assigned to China Eastern |
| Booking agent | global@example.com | ID 1002, assigned to Waypoint Air |
| Booking agent | newagent@example.com | ID 1003, unassigned; cannot purchase |
| Airline staff | admin@ce.example | China Eastern, Admin + Operator |
| Airline staff | operator@ce.example | China Eastern, Operator only |
| Airline staff | staff@ce.example | China Eastern, no permissions |
| Airline staff | admin@wa.example | Waypoint Air, Admin + Operator |
| Airline staff | operator@wa.example | Waypoint Air, Operator only |
| Airline staff | staff@wa.example | Waypoint Air, no permissions |

Agent purchase target example: `bob@example.com`. Staff usernames are unique strings; they are not required to be email addresses. New staff receive no permissions; new agents have no airline assignments. Admin does not imply Operator: the seeded Admin accounts are explicitly granted both.

## Fixture data

`seed.sql` inserts **2 airlines, 5 airports, 6 airplanes, 24 flights, 6 customers, 3 agents, 6 staff and 60 purchases**. Dates move relative to `UTC_DATE()`/`UTC_TIMESTAMP()` when the file is imported. It includes 12 months of historical activity, upcoming/delayed flights, current flights and a cancelled historical flight. Both MU103 and WP103 have capacity 2 with 1 ticket already sold, for a last-seat demonstration.

All fixture identities and passport data are fictional. A reservation records a classroom ticket and does not collect payment.

## Feature guide

- **Public:** search by airport/city and departure date; check status by flight number plus arrival/departure day.
- **Customer:** overview, upcoming/past/all tickets, route/date filters, purchase, past-year/custom spending and six-month bar chart.
- **Agent:** overview, own bookings, purchase for existing customers only on assigned airlines, 30-day/custom commission and top-five customer charts.
- **Staff:** own-airline schedule, past/current/future filters, manifests, frequent travelers/history, ticket reports, agent rankings, revenue pies and top destinations.
- **Admin:** create flights, add aircraft and airports, grant same-airline permissions, assign registered agents.
- **Operator:** change only own-airline flight statuses.
- **Every mutation:** POST + CSRF; all request values use bound SQL parameters. Every protected request reloads the user and live staff permissions. Bookings lock the flight and write ticket + purchase in one transaction.

Chart.js is loaded from a pinned jsDelivr CDN. Google Fonts supplies IBM Plex Sans and Mono. If those services are unavailable, readable font fallbacks and complete data tables remain; no report values depend on the chart loading.

## Submission documentation

- `FILES.md`: every delivered file and its purpose.
- `USE_CASES.md`: all 27 use cases mapped to routes, authorization and exact SQL catalog entries.
- `MANUAL_TESTS.md`: each use case plus permission-denial and boundary checks.
- `docs/SCHEMA_AND_CONVENTIONS.md`: schema provenance, transactions, dates, commissions and limitations.
- `docs/CONTRIBUTIONS.md`: individual implementation and AI-assistance statement.
- `docs/TEST_RESULTS.txt`: executed MySQL/MariaDB validation results.

## Automated tests

Create a **dedicated** test database with an administrator account:

```sql
CREATE DATABASE waypoint_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON waypoint_test.* TO 'waypoint'@'localhost';
```

With your normal DB credentials exported:

```sh
TEST_DB_NAME=waypoint_test python -m pytest tests -q
```

On Windows set `TEST_DB_NAME` before running pytest. The suite refuses test database names without the `waypoint_test` prefix. It resets only that dedicated test schema using `tests/reset_schema.sql`, and reloads the 60-purchase fixture for every test. Never give a real application database a `waypoint_test` name.

Tests cover all role pages, CRUD and permission boundaries, duplicate-email registration, agent three-credential authentication, duplicate-ID isolation, injection/XSS, all report SQL, known sales/commission totals, atomic rollback and concurrent last-seat booking. The code was exercised against real MySQL 8.0.46 and MariaDB 10.4.28, not a database mock.

## 中文快速说明

这是 **Waypoint 数据库课程项目**，对应 NYU Shanghai CSCI-SHU 213 Part 3。本版以老师 Project 1 v1 为基础，使用 10 张核心表和 1 张明确标注的购票日期扩展表，依赖实际 MySQL，不再使用 SQLite 演示模式。

安装依赖后，先创建独立数据库，设置上文 DB 环境变量，再依次执行 `init-db`、`seed-demo`、`check-db` 和 `python app.py`。浏览器打开 http://127.0.0.1:5001/。上述所有演示账户密码均为 **`password123`**。

顾客使用 `alice@example.com`；代理使用 `agent@example.com` 并填写代理 ID `1001`；员工在用户名栏填写 `admin@ce.example`。退出后选择相应账户类型切换登录。代理可为 `bob@example.com` 购票；`newagent@example.com` 尚未分配航空公司，购票会被拒绝。

## Use the original full-mark Project 2 data

Use a separate NEW database (e.g. waypoint_project2) to keep the rolling demo intact. After creating it with utf8mb4, configure DB_NAME and run:

```sh
flask --app app init-db
flask --app app seed-project2
flask --app app check-db
flask --app app run --port 5003
```

Do not also run seed-demo. seed-project2 refuses a nonempty database and rolls back all inserts on failure. It imports the original 1 airline, 2 airports, 2 airplanes, 2 customers, 1 agent, 2 staff, 5 flights and 6 tickets. The original files are retained unchanged. The import command ignores the source USE directive and always targets your configured DB_NAME.

| Role | Email / username | Password | Agent ID |
|---|---|---|---|
| Customer | alice.chen@example.com | AliceDemo123! | - |
| Customer | brian.wang@example.com | BrianDemo123! | - |
| Agent | agent@example.com | AgentDemo123! | 1001 |
| Staff Admin + Operator | staff01 | StaffDemo123! | - |
| Staff with no elevated permissions | staff02 | StaffDemo456! | - |

These accounts retain the supplied SHA-256 hashes. Existing MD5 demo accounts and new Part 3 registrations remain compatible. The same agent email has different passwords in the two independent datasets.

The original snapshot is dated September 29, 2026; all five flights have departed as of October 21, 2026. Their original timestamps/statuses are preserved. Use My flights > Past/All or staff date filters (September 27 to October 2, 2026); public status lookup works by airline + flight number. Empty upcoming search is expected. To try buying, use the rolling demo, or let staff01 create a future flight.

Original tickets have no recorded purchase dates. Their extension rows contain NULL, displayed as Unknown, and are excluded from date-based spending, commission and sales reports. Original tickets still count toward capacity, manifests, completed journey history and status totals. New website purchases record their real UTC date. Neither original dates nor historical purchase dates are fabricated.

For a deployment created before this revision, back up first and run the following once against its configured database to allow explicitly unknown imported dates:

```sql
ALTER TABLE ticket_purchase MODIFY purchase_date DATE NULL;
```

Do not run the original create/insert scripts on an existing live database: their USE targets project2_airline_final. Use the controlled empty-target importer above.

## Final Project 3 review

See docs/PROJECT3_CHECKLIST.md for the page-by-page requirements review, delivered documents, known source-data limitations and demonstration checklist. Employee Flight operations now opens Upcoming by default for the next 30 UTC calendar days, excluding already-departed flights. Explicit Schedule, In the air and Past flights views remain available. The create-flight form shows the same own-airline upcoming window below it, including on validation errors. A successful create returns to the upcoming schedule, and the new row also appears when reopening the form if its departure is in that window.

Latest verification: 39 tests passed on MySQL 8.0.46 and 39 on MariaDB 10.4.28, including the two requirements regressions and all previous original-data/authorization/transaction tests. Browser captures include docs/images/create-flight-upcoming.png.

## Chinese demonstration and code review materials

- docs/ACCEPTANCE_STUDY_GUIDE_ZH.pdf: 13-page printable booklet combining the actual acceptance results, complete demonstration script, 28 code questions with Chinese answers/English summaries, and screenshots.
- docs/ACCEPTANCE_RESULTS_ZH.md: browser and SQL evidence from an independent acceptance database; original live databases preserved.
- docs/DEMO_GUIDE_ZH.md: step-by-step rehearsal for all three roles, including negative cases and cross-role updates.
- docs/CODE_QA_ZH.md: explanations tied to actual source functions, with explicit limitations rather than invented capabilities.

The acceptance run created 3 fictional accounts, a plane, an airport, a flight and 3 tickets only in its independent database. These mutable run results are not part of seed-demo; use a new empty database for a repeatable fresh rehearsal. The application source is unchanged from the preceding verified functional revision.

## Latest bug audit and team collaboration (2026-11-26)

Date validation now rejects out-of-domain dates and protects maximum-day/month arithmetic and chart iteration, including imported MySQL DATE limits. MySQL 8.0.46 and MariaDB 10.4.28 each passed 44 tests. See docs/BUG_AUDIT_20261126.md for reproduction and results.

For joining the private repository, running a separate local database and sharing work through branches/PRs, see docs/COLLABORATION_ZH.md. A teammate must accept a GitHub collaborator invitation; the localhost link is not a hosted shared application. Actual member names and contributions must be recorded when collaboration starts.
