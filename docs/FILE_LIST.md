# Application file list

All application source and hand-in documents are listed below. Runtime files are generated only on the user's computer and are excluded from the downloadable source package.

| File | Contents / responsibility |
|---|---|
| `.env.example` | Environment-variable reference; contains no real credentials and is not auto-loaded. |
| `.gitignore` | Excludes local databases, session secrets, virtual environments and caches from source tracking. |
| `MANIFEST.sha256` | SHA-256 checksums for the delivered source, reference and documentation files. |
| `PACKAGE_VERSION.txt` | Build date, source baseline and verification status for this package. |
| `README.md` | Quick start, demo accounts, MySQL/MariaDB setup, feature overview and Chinese startup instructions. |
| `airticket/__init__.py` | Application factory, configuration, secret handling, request hooks, errors and HTTP response headers. |
| `airticket/auth.py` | Role registration, credential verification, MD5 migration, session/CSRF and live role/permission guards. |
| `airticket/db.py` | Database connection lifecycle, named parameter binding, dialect conversion and explicit transactions. |
| `airticket/queries.py` | Executable named SQL catalog for search, ownership, bookings, reports and staff operations. |
| `airticket/seed.py` | Non-destructive CLI initialization, rolling demo fixture, integrity checks and factual sale CSV importer. |
| `airticket/static/app.js` | Local canvas bar/pie chart renderer, window-resize redraw and small form enhancements. |
| `airticket/static/style.css` | Responsive visual system: navigation, search, flight cards, forms, tables and mobile layouts. |
| `airticket/templates/base.html` | Shared HTML frame, signed-in identity, navigation, flash feedback and footer. |
| `airticket/templates/customer_history.html` | Staff search of completed customer journeys within their airline. |
| `airticket/templates/dashboard.html` | Role-aware home workspace and links to authorized features. |
| `airticket/templates/error.html` | Readable validation, forbidden, not-found and duplicate-record feedback. |
| `airticket/templates/login.html` | Role-aware sign-in form including booking agent ID. |
| `airticket/templates/macros.html` | Reusable CSRF fields, input fields, filters, flight cards and accessible data tables. |
| `airticket/templates/manage.html` | Admin-only flight, plane, airport, permission and agent forms with updated records. |
| `airticket/templates/my_flights.html` | Customer/agent upcoming, past and full ticket lists with filters. |
| `airticket/templates/purchase.html` | Flight review, registered customer selection for agents, simulated purchase confirmation. |
| `airticket/templates/register.html` | All three registration form variants. |
| `airticket/templates/reports.html` | Customer spending, agent commission/customer rankings and all airline analytics. |
| `airticket/templates/search.html` | Public source/destination/date search and future flight results. |
| `airticket/templates/staff_flights.html` | Own-airline schedule, manifest links and Operator-only status forms. |
| `airticket/templates/status.html` | Public flight status form and results. |
| `airticket/templates/table.html` | Passenger manifest and generic tabular results page. |
| `airticket/web.py` | Public/customer/agent/staff routes, inventory validation, monetary calculations and report shaping. |
| `docs/CONTRIBUTIONS.md` | Accurate individual-project and AI-assistance statement; no teammate work invented. |
| `docs/FILE_LIST.md` | This per-file application inventory. |
| `docs/PROJECT_REPORT.pdf` | Readable combined hand-in documentation; the editable Markdown source documents are also included. |
| `docs/SCHEMA.md` | Schema provenance, keys, additions, transaction design, report conventions and import/adaptation plan. |
| `docs/TESTING_AND_DEMO.md` | Verification scope, reproduction commands, demonstration walkthrough and practical limits. |
| `docs/USE_CASES_AND_QUERIES.md` | Required separate hand-in: all use cases, route guards, SQL, bound parameters and behavior. |
| `docs/images/home-mobile.png` | Actual in-app browser capture of the responsive flight search homepage. |
| `docs/images/spending-mobile.png` | Actual in-app browser capture of customer spending chart on a narrow viewport. |
| `docs/test-results.txt` | Final executed SQLite/MariaDB regression outputs and environment facts. |
| `reference/Part2_Derived_Schema.pdf` | Earlier final Part 2 diagram, derived from professor v1; not professor-authored SQL. |
| `reference/Professor_Part1_v1.pdf` | Actual professor ER reference supplied by the user; visually checked. |
| `reference/Project_3.pdf` | Original uploaded assignment requirements, retained for traceability. |
| `reference/part2_derived.sql` | Earlier final Part 2 conversion; used verbatim for the current ten base table definitions. |
| `requirements.txt` | Runtime and test Python package requirements. |
| `run.py` | Application entry point; binds the local development server to port 5001. |
| `sql/schema_mysql.sql` | MySQL/MariaDB schema preserving the derived v1 base plus four supporting tables and indexes. |
| `sql/schema_sqlite.sql` | SQLite demonstration mirror of the same schema. |
| `start.bat` | Windows launcher with the same guarded initialization behavior. |
| `start.sh` | macOS/Linux launcher; installs dependencies and initializes only a new SQLite demo. |
| `tests/conftest.py` | Fresh SQLite fixtures or isolated random MySQL/MariaDB databases, CSRF-aware request helpers and role login helpers. |
| `tests/test_application.py` | Regression tests for all roles, permissions, transactions, concurrency, reports, legacy hashes and metadata imports. |

## Generated local state (excluded from submission)

`instance/airticket.sqlite` is the default demo database; `instance/session-secret` is a random local signing secret. A custom `INSTANCE_PATH` and/or `SQLITE_PATH` can relocate local state. Do not distribute real customer databases or deployment secrets. Virtual environments, Python bytecode, pytest caches and development database server files are also excluded.

Application modules separate database access, authentication, query definitions, business rules, HTML and presentation. The shared database adapter keeps the reservation logic identical across SQLite and MySQL/MariaDB.