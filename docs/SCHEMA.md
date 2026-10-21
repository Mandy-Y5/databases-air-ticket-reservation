# Schema and provenance

## Authoritative material available

1. `reference/Professor_Part1_v1.pdf` is the professor's actual v1 ER diagram. The version newly supplied by the user was visually inspected: Airline, Airplane, Airline Staff, Booking Agent, Flight, Ticket, Airport, Customer; works_for, owned_by, operated_by, uses, arrives/departs, for, purchases, assist_by. Staff permission is multivalued. Agent email, not agent ID, is the underlined identifier.
2. `reference/part2_derived.sql` and `reference/Part2_Derived_Schema.pdf` come from the prior chat's `Project2_FINAL_Submission`, selected there as the final v1 conversion. They are student/AI-produced derived artifacts, **not** a retrieved professor-authored Part 2 SQL solution.
3. The referenced chat `完成机票预订网站`, the earlier Part 2 chat, Downloads, and the local course Project folder were inspected. A distinct professor Part 2 SQL solution was not found. Downloads contained a conflicting variant with additional UNIQUE/CHECK constraints; it was not used as the baseline.
4. `reference/Project_3.pdf` is the actual uploaded Part 3 specification. Its allowance for small supporting additions motivates the extension tables below.

If a separate professor Part 2 solution becomes available, it takes precedence. Present compatibility is verified with the retrieved v1-derived schema only. Do not claim an unavailable schema was retrieved or verified.

## Original tables preserved

| Table | Primary key | Principal relation |
|---|---|---|
| airline | name | Airline entity |
| airport | name | Global airport and city |
| customer | email | Flattened address plus required profile |
| booking_agent | email | Agent ID is non-unique, matching the selected v1 conversion |
| airplane | (airline_name, id) | Owned by exactly one airline |
| airline_staff | username | Works for exactly one airline |
| staff_permission | (username, permission) | Multivalued Admin / Operator |
| agent_works_for | (booking_agent_email, airline_name) | Agent-airline assignments |
| flight | (airline_name, flight_num) | Owned airplane enforced with composite foreign key |
| ticket | ticket_id | Flight + customer + nullable assisting agent |

The base ten CREATE TABLE definitions are retained from the final conversion, including their 12 foreign keys. Original column names and key definitions are preserved. No agent ID UNIQUE constraint is introduced. Base tables have no extra CHECK clauses: business constraints are validated by server code. The composite airplane foreign key prevents cross-airline airplane references.

## Part 3 additions

| Table | Purpose |
|---|---|
| ticket_sale | One-to-one with ticket: actual purchase timestamp, immutable price snapshot and actual commission. Necessary because v1 has no purchase date; flight price alone cannot reconstruct historical spending. |
| airline_airport | Airline-specific airport association for the additional airport requirement, while preserving airport.name as the global key. |
| app_session | Random session token, role, identity, UTC expiry; logout deletes the token so a copied old cookie cannot log in. |
| app_lock | A single row serializes application purchases and allocates original integer ticket IDs without changing ticket.ticket_id. |

Indexes on purchase date, customer and agent support reports. All tables use InnoDB on MySQL/MariaDB. SQLite enables foreign keys on every connection. Prices and commissions are calculated in Python Decimal with cent rounding; DECIMAL persists them in MySQL. SQLite's numeric affinity is used for the classroom mirror.

Every airline is seeded with an Admin; fixture admin accounts also have Operator. Registration grants neither staff permissions nor agent assignments. New airlines are provisioned by the database administrator, outside public registration.

## Booking transaction

1. Authenticate session and role from database records.
2. Begin transaction (SQLite BEGIN IMMEDIATE; MySQL transaction).
3. Lock app_lock row with SELECT FOR UPDATE on MySQL. Always acquire this lock first.
4. Lock selected airline/flight row; load its owned airplane capacity.
5. Check future departure, sellable status, existing customer, agent assignment if relevant, and sold-ticket count below capacity.
6. Allocate ticket_id, advance counter, insert ticket and sale metadata together.
7. Commit. On any validation/database failure, rollback all writes and the counter increment.

The request cannot set the customer for a customer account, the agent identity, price, commission, staff airline, or permissions. These values come from authenticated database records or server calculations. Multiple tickets per customer per flight are allowed because the specification does not forbid them. Refreshing the confirmation redirects to a GET; an intentional duplicate POST creates another ticket if capacity permits.

## Report conventions

- All timestamps: UTC. Display currency: USD.
- Fixed commission: 10% of each agent-assisted ticket, rounded to cents. Direct sales commission: zero. This rate is a documented business assumption because the supplied Part 3 PDF says fixed commission but does not specify its amount.
- Custom date ranges include the full ending date using `start <= purchased_at < next_day(end)`.
- Past 30 days means a rolling 30-day period; last month/year means rolling calendar month/year via relativedelta, not the previous named calendar month/year.
- Customer default total is past year. The default monthly chart covers the current calendar month and preceding five calendar months; custom charts cover the selected dates and include zero months.
- Agent rankings count purchases, not departure dates. Staff sales, commissions and direct/indirect gross revenue use purchase dates and the airline's own tickets.
- Revenue is gross sale value, not net of agent commission. Direct/indirect classification comes from nullable ticket.booking_agent_email.
- Frequent customers and top destinations use completed journeys and arrival times in the labeled interval. This interprets “taken” as arrived and completed. Ties for most frequent customer are retained. Top-five/top-three ties are broken deterministically by email/city.
- Destination popularity groups by city, so multiple airports in one city combine.
- Upcoming search/purchase: departure in future and status upcoming/delayed. Owned upcoming ticket list and staff 30-day schedule are date based, retaining changed statuses so ticket holders can see them.
- Airport names/cities are exact case-insensitive matches, not fuzzy substrings. A blank search field means no filter.

## Professor-schema adaptation / importing test data

Never replace or drop the user's original database. Create a separate empty database and keep source fixtures intact.

1. Compare the future professor DDL with the tables/keys above. Preserve the professor DDL as its own reference artifact. Record a column/key mapping; do not assume alternative tables such as purchases have the same shape.
2. Update schema scripts and the SQL catalog (plus role-specific auth/seed queries if names differ). If professor flight keys include departure time, update all lookups, ticket foreign keys and forms together.
3. Translate professor test data with explicit field mapping in an isolated database. Keep original ticket IDs and ownership, nullable agent relationships, composite flight/plane airline ownership and assignments.
4. Supply real purchase timestamps, sale prices and commissions for all preexisting tickets. These facts cannot be inferred from a v1 ER diagram. Do not silently use departure dates as purchase dates or fabricate dates for graded reports.
5. Use `python -m flask --app run import-sales sales.csv` for actual sale metadata (see below). It also moves the counter above MAX(ticket_id). This importer runs in one transaction and refuses unknown tickets, duplicate sale rows, negative values, and inconsistent direct-sale commissions.
6. Run `check-db`, both database test suites, and the professor's fixtures. Compare row counts, manifests, own-airline boundaries, capacity and expected aggregate results before declaring compatibility.

CSV headers: `ticket_id,purchased_at,paid_price,commission`. Timestamps must be `YYYY-MM-DD HH:MM:SS` UTC and monetary fields must have no more than two decimals. Imported commissions preserve supplied historical values; new purchases use the documented 10% rate. Original fixture data must define every preexisting sale or reports cannot honestly be considered complete.

Do not run `init-db` on a database with existing tables. Do not use the historical Downloads SQL containing DROP DATABASE. The supplied `reference/part2_derived.sql` is reference material, not the Part 3 initializer. Current schema scripts contain no DROP statements.
