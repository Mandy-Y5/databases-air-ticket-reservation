# Waypoint application file inventory

Every delivered file and its responsibility is listed below. Page-specific templates specialize common layouts to avoid duplicating forms and report markup; none are unfinished placeholders.

| File | Purpose |
|---|---|
| `registration.py` | Registration rules, offline address matching and opt-in road lookup. |
| `data/places.json.gz` | Adapted GeoNames country, region and city directory. Attribution in README. |
| `data/streets.json` | Small classroom road list. |
| `account_security.py` | Local inbox, login cooldowns and session generations. |
| `templates/recovery.html` | Request, presenter inbox and reset forms. |
| `static/password-controls.js` | Password confirmation, visibility and reset fragment handling. |
| `.env.example` | Non-secret environment variable examples; not automatically loaded. |
| `.gitignore` | Keeps runtime databases/state, virtual environments, secrets, logs and caches out of Git. |
| `FILES.md` | This file-by-file submission inventory. |
| `MANIFEST.sha256` | Checksums for the delivered source and documents; excludes the manifest itself. |
| `MANUAL_TESTS.md` | Each use-case checklist, permission-denial matrix, transaction and display checks. |
| `README.md` | Course/project identification, setup, credentials, test accounts, features and Chinese quick start. |
| `USE_CASES.md` | Separate hand-in document: all 27 use cases, routes, guards and exact executed SQL. |
| `app.py` | Flask factory, blueprint registration, response security headers, errors and template filters. |
| `auth.py` | SHA-256/MD5 password verification helper, CSRF, local logout revocation digests under instance/revoked, user/session reload and role/permission decorators. |
| `blueprints/__init__.py` | Blueprint package. |
| `blueprints/agent.py` | Agent overview, assisted tickets, authorized customer purchase, commissions and rankings. |
| `blueprints/auth_routes.py` | Three-role registration and login, signed sessions, logout and goodbye. |
| `blueprints/customer.py` | Customer overview, purchased flights, ticket purchase and spending reports. |
| `blueprints/public.py` | Anonymous flight search and status lookup. |
| `blueprints/staff.py` | Own-airline schedule/manifests, Admin/Operator management, all staff reports and access grants. |
| `cli.py` | Non-destructive empty-schema initialization, seed import and reservation consistency checks. |
| `config.py` | Environment-backed MySQL credentials, signed-cookie/session settings and request limits. |
| `db.py` | Per-request PyMySQL connection, server SQL PREPARE/EXECUTE binding, strict SQL mode, row helpers and explicit transactions. |
| `docs/ACCEPTANCE_RESULTS_ZH.md` | Actual three-role browser acceptance results, independent SQL cross-checks and unchanged original data evidence. |
| `docs/ACCEPTANCE_STUDY_GUIDE_ZH.pdf` | Rendered and visually checked current Chinese acceptance/demo/code-review booklet with browser screenshots. |
| `docs/BUG_AUDIT_20261126.md` | Reproduced date-boundary defects, fixes and 44-test MySQL/MariaDB evidence. |
| `docs/CODE_QA_ZH.md` | 30 likely code questions with source-specific Chinese answers and English one-sentence summaries. |
| `docs/COLLABORATION_ZH.md` | Private GitHub collaborator access, independent teammate setup, branch/PR workflow and proposed honest team plan. |
| `docs/CONTRIBUTIONS.md` | Truthful individual/AI-assistance statement without invented teammate work. |
| `docs/DEMO_GUIDE_ZH.md` | Complete Chinese rehearsal script, test accounts, negative cases, setup and recovery guidance. |
| `docs/OFFICIAL_SCHEMA_ALIGNMENT.md` | Exact official core mapping, compatibility differences, server preparation, identity/inventory semantics and migration proof. |
| `docs/PROJECT3_CHECKLIST.md` | Page-by-page Project 3 requirement/hand-in mapping, final fixes, evidence and explicitly retained uncertainties. |
| `docs/SCHEMA_AND_CONVENTIONS.md` | Exact schema provenance, concurrency, authorization, dates, commissions and practical boundaries. |
| `docs/TEACHER_ALIGNMENT.md` | Exact professor-reference comparison, justified extensions and data-preserving migration steps. |
| `docs/TEST_RESULTS.txt` | Final executed MySQL and MariaDB regression logs and browser-check scope. |
| `docs/images/acceptance-agent.png` | Actual browser evidence of agent commission increasing by 69.50. |
| `docs/images/acceptance-customer.png` | Actual browser evidence of customer purchase ticket 61. |
| `docs/images/acceptance-linked-booking.png` | Actual browser evidence of the new customer viewing the new agent-assisted booking. |
| `docs/images/acceptance-staff.png` | Actual browser evidence of staff sales report after the first two new tickets. |
| `docs/images/agent-login-mobile.png` | Actual in-app browser capture of the agent-login page at a narrow viewport. |
| `docs/images/agent-mobile.png` | Actual in-app browser capture of the agent page at a narrow viewport. |
| `docs/images/create-flight-upcoming.png` | Actual browser screenshot of the create-flight form and new upcoming schedule. |
| `docs/images/customer-mobile.png` | Actual in-app browser capture of the customer page at a narrow viewport. |
| `docs/images/home-mobile.png` | Actual in-app browser capture of the home page at a narrow viewport. |
| `docs/images/official-agent.png` | Current official-schema browser proof of numeric-agent-ID commission after a new sale. |
| `docs/images/official-customer.png` | Current official-schema browser proof of numeric-flight customer purchase. |
| `docs/images/official-staff.png` | Current official-schema browser proof of integer-flight creation and Operator update. |
| `docs/images/project2-original-tickets.png` | Actual browser capture showing original customer reservations and explicitly unknown purchase dates. |
| `docs/images/revenue-mobile.png` | Actual in-app browser capture of the revenue page at a narrow viewport. |
| `docs/images/spending-mobile.png` | Actual in-app browser capture of the spending page at a narrow viewport. |
| `docs/images/staff-mobile.png` | Actual in-app browser capture of the staff page at a narrow viewport. |
| `migrate_legacy.py` | Read-only-source, atomic migration of the preceding v1/pasted schema into a new official target, preserving data and mapping string flight numbers. |
| `project2_import.py` | Translates the preserved student Project 2 seed into official tables, preserving hashes/status/unknown dates and mapping legacy flight codes. |
| `queries.py` | Static executable parameterized SQL catalog for every user-facing component. |
| `reference/Professor_Part1_v1.pdf` | Actual professor v1 ER diagram, visually inspected. |
| `reference/Professor_Part2_Official.sql` | Normalized complete professor-supplied official Part 2 answer, retaining original types, encoding and keys. |
| `reference/Project_1.pdf` | Original professor written Project 1 requirements. |
| `reference/Project_3.pdf` | Original Project 3 requirements used for the final review. |
| `reference/part2_v1_derived.sql` | Prior final relational conversion of v1; derived artifact rather than professor-authored Part 2 SQL. |
| `reference/project2_submission/01_create_tables-2.sql` | Unmodified authoritative full-mark Project 2 core schema. |
| `reference/project2_submission/02_insert_data-2.sql` | Unmodified original fictional Project 2 fixture and SHA-256 account hashes. |
| `reference/project2_submission/03_queries_results-2.sql` | Unmodified original four queries and recorded results, reproduced by regression tests. |
| `reference/project2_submission/Project2_Schema-2.pdf` | User-supplied full-mark Project 2 relational diagram, visually reviewed. |
| `requirements.txt` | Flask, PyMySQL with MySQL 8 authentication support, dateutil, Gunicorn and pytest. |
| `schema.sql` | Eleven official professor core tables, two documented compatibility maps and a read-only purchase identity view; explicit small type/encoding differences. |
| `seed.sql` | Portable rolling-date fixture: 2 airlines, 5 airports, 6 airplanes, 24 flights, 6 customers, 3 agents, 6 staff and 60 purchases. |
| `services.py` | Validation, UTC date windows, shared role dashboards, ticket lists, atomic purchases and Decimal report shaping. |
| `start.bat` | Windows equivalent launcher with dependency setup and database check. |
| `start.sh` | macOS/Linux launcher; verifies an already configured MySQL schema and starts the local app. |
| `static/css/app.css` | Single hand-written responsive design system with requested CSS variables, fonts, colors and layouts. |
| `static/js/app.js` | Menu and page scroll restoration, mobile drawer, feedback and back navigation. |
| `docs/FEATURE_GUIDE_ZH_EN.md` | Chinese-English feature inventory and reproducible live demonstrations for seven additions. |
| `docs/DEMO_QUICK_REFERENCE.html` | Printable December rehearsal card with local links on port 5005. |
| `docs/DECEMBER_DEMO_ZH.md` | December live review accounts, timed walkthrough, code review and submission instructions. |
| `static/vendor/chartjs/chart.umd.js` | Bundled Chart.js 4.4.8 for offline report rendering. |
| `static/vendor/chartjs/LICENSE.md` | Chart.js vendor license. |
| `static/js/charts.js` | Chart.js bar/doughnut renderer; pinned CDN, mono labels, amber latest bar, accessible-table fallback. |
| `templates/agent_access.html` | Admin registered-agent assignment form and current own-airline assignments. |
| `templates/agent_rankings.html` | Staff booking-agent performance page specialization of analytics. |
| `templates/airplanes.html` | Admin airplane form and complete own-airline fleet confirmation. |
| `templates/airports.html` | Admin airport form and shared airport directory. |
| `templates/analytics.html` | Shared report date/month filter, KPI tiles, charts, tables and commission details. |
| `templates/auth.html` | Shared split-screen authentication design, role selector and complete form fields. |
| `templates/alternatives.html` | Available substitute departures, fare differences and booking links. |
| `templates/waitlist.html` | Private queue position and customer join/leave controls. |
| `planner_demo.py` | Optional atomic sample inventory for all three planners. |
| `templates/weekend.html` | Budget and weekend search, accessible trip reveal and booking links. |
| `templates/delay_preview.html` | Aggregate transfer-time preview for airline staff. |
| `templates/capacity_preview.html` | Admin-only fleet simulation with conflicts, capacity and queue demand. |
| `static/fonts/dm-sans.woff2` | Locally hosted variable sans serif for interface text. |
| `static/fonts/bricolage-grotesque.woff2` | Locally hosted variable display sans serif for large headings. |
| `static/fonts/DM-Sans-LICENSE.txt` | DM Sans Open Font License. |
| `static/fonts/Bricolage-Grotesque-LICENSE.txt` | Bricolage Grotesque Open Font License. |
| `templates/partials/return.html` | Shared return links and direct-entry destinations. |
| `templates/base.html` | HTML head, fonts/CDN, public header/footer or authenticated sidebar shell, shared flash messages. |
| `templates/commission.html` | Agent commission page specialization of analytics. |
| `templates/create_flight.html` | Admin flight form with own fleet, global airports, UTC timestamps, price and initial status. |
| `templates/error.html` | Friendly validation, 403 and not-found feedback in the correct public/dashboard shell. |
| `templates/goodbye.html` | Signed-out confirmation with home and sign-in links. |
| `templates/home.html` | Role-aware overview with KPIs, promotional banner and upcoming reservations/schedule. |
| `templates/layout_dashboard.html` | Authenticated title/subtitle/action area and page-content layout. |
| `templates/login.html` | Sign-in page specialization of the shared authentication layout. |
| `templates/my_flights.html` | Customer/agent Upcoming/Past/All tabs, route/date filters and ticket table. |
| `templates/partials/data.html` | Reusable KPIs, accessible tables, charts and helpful empty states. |
| `templates/partials/flash.html` | Accessible live-region dismissible success/error toasts. |
| `templates/partials/flight_card.html` | Departure-board flight card: times, route/duration, status, price and select action. |
| `templates/partials/forms.html` | CSRF, semantic labeled inputs, inline errors and route/date filter macros. |
| `templates/partials/icons.html` | Inline SVG stroke icon definitions and reusable icon macro. |
| `templates/partials/sidebar.html` | Role-aware grouped navigation, active states, user/permission badges and logout. |
| `templates/partials/status_chip.html` | Five requested status chip variants. |
| `templates/partials/upcoming_schedule.html` | Read-only own-airline next-30-day future departures shown below the create-flight form, including validation-error renders. |
| `templates/passengers.html` | Staff passenger manifest and selected flight summary. |
| `templates/permissions.html` | Admin same-airline staff selector, Admin/Operator checkboxes and current grant table. |
| `templates/purchase.html` | Flight review, passenger details, registered customer input for agents and reservation confirmation. |
| `templates/register.html` | Registration page specialization of the shared authentication layout. |
| `templates/reports.html` | Staff sales report page specialization of analytics. |
| `templates/revenue.html` | Staff gross direct/agent revenue comparison page specialization of analytics. |
| `templates/search.html` | Public hero, search/status tabs, date/route forms and reusable result cards. |
| `templates/spending.html` | Customer spending page specialization of analytics. |
| `templates/staff_customers.html` | Most frequent arrived travelers and own-airline customer history lookup. |
| `templates/staff_flights.html` | Own-airline schedule, current/past/future tabs, passenger links and Operator-only status forms. |
| `templates/status.html` | Status page specialization of the shared search/result layout. |
| `templates/top_customers.html` | Agent customer ranking page specialization of analytics. |
| `templates/top_destinations.html` | Staff destination ranking page specialization of analytics. |
| `tests/conftest.py` | Real-MySQL fixtures guarded by a dedicated waypoint_test database-name prefix; seed reset and CSRF/login helpers. |
| `tests/reset_schema.sql` | DROP/reset statements exclusively for the explicitly guarded disposable test database. |
| `tests/test_waypoint.py` | Fifty-four cases covering schema, auth, every role page, authorization, SQL reports, concurrency and rollback. |

## Generated local state (not delivered)

`instance/session-secret` is the automatically generated local session signing secret if SECRET_KEY is not set. MySQL data directories, live credentials, .env files, virtual environments, pytest caches and Python bytecode are excluded. Application data lives in the externally configured MySQL database, not in the source folder.

No professor Part 2 SQL retrieval is implied by these filenames; this revision uses the supplied official professor Part 2 answer, with explicitly documented compatibility modifications. All three role backends use the same static query catalog and transaction helper.

- templates/trip_calendar.html — monthly customer departure calendar
- templates/cancel_trip.html — cancellation review and confirmation
