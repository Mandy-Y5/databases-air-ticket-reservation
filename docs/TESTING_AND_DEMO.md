# Testing and demonstration guide

## Executed verification

Automated tests use fresh fixtures with rolling dates and two airlines. Both SQLite and the actual XAMPP MariaDB 10.4.28 engine were exercised; MySQL 8 compatibility is intended but was not independently executed against a MySQL 8 server. See `test-results.txt` for the final run results.

The MariaDB service used a new isolated data directory and a local Unix socket with networking disabled; no preexisting user database was modified. Each MariaDB test creates and removes its own randomly named `air213_test_*` database. The application itself never drops data.

Covered behaviors:

- Public pages, city/airport search, date filters, arrival/departure status lookup.
- Login errors, SQL injection attempts, mandatory agent ID, CSRF rejection, role session creation, logout and replay of an invalidated copied cookie.
- Customer-owned booking regardless of forged customer/price fields, agent commission and customer validation.
- Unassigned and cross-airline agents denied; past flights and sold-out capacity rejected.
- Two simultaneous customers competing for one remaining seat: exactly one succeeds.
- Unauthorized purchase rollback preserves ticket counter and no partial sale.
- All staff management route permissions: customer, agent, unprivileged staff, Operator, Admin.
- Operator status allowlist and own-airline restriction; Admin grant scope, airplane ownership, airport association, agent assignment, idempotent grants/assignments.
- Registration cannot inject permissions or airline assignments. Grants take effect for an already logged-in staff member on the next request.
- Flight creation time/price/airplane validation; duplicate keys return a friendly conflict response.
- Reports render for all three roles, custom periods reject incomplete/reversed dates, customer ticket privacy, passenger manifest boundaries.
- SQL report results match known fixture counts and amounts; another airline's sales do not leak into staff results.
- Legacy MD5 credentials migrate to a salted password hash; HTML script text is escaped.
- Real sale metadata import validates records, rejects inconsistent direct commission, updates ticket sequence, and refuses duplicate metadata.

Browser checks also exercised the actual localhost application in the Codex in-app browser: public homepage, sign-in, customer workspace, spending totals/chart, and narrow-screen layout. Accessible tables accompany all charts. Browser screenshots are in `docs/images/` when present. These checks do not constitute testing in every browser or at every viewport size.

## Reproduce automated tests

```sh
python -m pytest tests -q
```

For MySQL/MariaDB, choose a local test account with CREATE/DROP DATABASE permission:

```sh
TEST_DB_ENGINE=mysql DB_ENGINE=mysql DB_USER=root DB_SOCKET=/actual/test/mysql.sock python -m pytest tests -q
```

On Windows set those environment variables before running pytest. The suite allocates random test database names; do not substitute your production database into test code. DB_HOST/DB_PORT/DB_PASSWORD can be used instead of DB_SOCKET.

## Demonstration sequence

1. Start the app. On the public homepage search Shanghai -> JFK and choose a seeded future departure date. Use Flight status to look up MU101 on its displayed departure or arrival date.
2. Register a customer with all required fields; invalid password/date fields return a clear error. Sign in as Alice (Customer, alice@example.com, DemoPass123!). Open My flights: upcoming default; switch to past/all or use route/date filters.
3. Search, select MU102, and confirm a ticket. No payment is taken. The ticket appears in My flights and its full amount in spending. Spending defaults to a past-year total and six-month chart; supply both range dates for custom totals/charts.
4. Sign out and use an old protected URL: redirected to sign-in. Sign in as agent@example.com, role Booking agent, ID 1001. A wrong ID fails. Reserve a China Eastern ticket for bob@example.com. Attempt Demo Air: denied. The commission is 10% of the displayed price; reports show total, average, count and both top-customer tables/charts.
5. Sign in as unassigned@example.com (ID 1002). Attempt a purchase: denied until an airline Admin assigns this agent.
6. Sign in as staff (Airline staff). View own-airline schedule, manifests and reports. Directly POSTing to Admin/Operator actions is denied even when controls are absent in the UI (automated tests demonstrate this bypass attempt).
7. Sign in as operator. Change MU101 to delayed. Public flight status reflects it. Creating a plane/flight or granting permissions is denied.
8. Sign in as admin. Create a plane, add an airport, then create a flight with that plane. Confirm the updated fleet list. Grant Operator to staff; grant Admin separately if desired. Add unassigned@example.com to China Eastern.
9. Attempt to grant a permission to otheradmin: denied because that staff member belongs to Demo Air. Supplying a forged airline value cannot select another airline for a mutation.
10. View own-airline reports: monthly sales, fixed month/year ticket totals, agent rankings, frequent completed travelers, direct/indirect revenue pies for month/year, top destination cities for 3/12 months. Query Alice's completed history: Demo Air flights remain excluded.
11. MU105 starts with capacity 2 and 1 sold ticket. Book the last seat, then try another purchase: rejected. The concurrency test proves two overlapping requests cannot both take the last seat.
12. Explain the sale metadata extension and original composite foreign keys. Be ready to trace one purchase from form to CSRF, session, role, locked capacity check, ticket/sale insert and redirect.

## Known boundaries to mention honestly

- A professor-authored Part 2 SQL solution was not available; only the actual v1 ER diagram and earlier derived Part 2 conversion were retrieved.
- New staff/agent registration does not grant privileges. Provision initial airline/Admin records via a controlled fixture/database setup; the public site has no “become admin” checkbox.
- Reports depend on actual purchase metadata. Imported historical tickets require corresponding real ticket_sale data; the importer does not invent timestamps or prices.
- No real payments, refunds, assigned seat maps, airport timezones, aircraft scheduling conflict checks, flight reviews, round trips or connections are implemented; these were not required in the supplied Part 3 PDF.
- The localhost development server is a classroom demo. No externally hosted deployment was performed.
