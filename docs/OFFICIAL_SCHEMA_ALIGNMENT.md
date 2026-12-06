# Official professor Part 2 alignment

Updated 2026-11-26. This document supersedes earlier schema assumptions in historical reports.

## Authoritative reference

reference/Professor_Part2_Official.sql normalizes the professor answer supplied by the user in chat. Markdown/HTML formatting and duplicate CREATE blocks were removed; the complete second block is represented once. The reference retains latin1, the original types/nullability, all 11 tables and all original keys. It was executed in an isolated MySQL database to verify valid DDL.

The application now uses the same eleven core tables: airline, airline_staff, permission, airplane, airport, booking_agent, booking_agent_work_for, customer, flight, ticket and purchases. All core column lists, primary keys and original foreign-key edges were compared against live MySQL metadata and match. In particular flight_num is INT, ticket contains only its ID/flight key, and purchases has PRIMARY KEY(ticket_id, customer_email) and the original numeric booking_agent_id.

The earlier full-mark student schema and professor Project 1 diagram remain historical/supporting references; neither is substituted for this newly supplied Part 2 answer.

## Explicit small compatibility changes

| Attribute | Official reference | Application | Reason |
|---|---|---|---|
| All tables | latin1 | utf8mb4 | Preserve existing Unicode and support names/cities beyond Latin-1 |
| Password in three account tables | VARCHAR(50) | VARCHAR(255) | Preserve original 64-character SHA-256 hashes; new Part 3 accounts still use MD5 |
| customer.phone_number | INT | VARCHAR(30) | Preserve international numbers and numbers outside signed INT without truncation |
| flight.price | DECIMAL(10,0) | DECIMAL(10,2) | Preserve actual existing cents and existing fare validation; never silently round fares |
| purchases.purchase_date | NOT NULL | NULL allowed | Preserve genuinely unknown dates from the student dataset; new web sales always have the real UTC date |
| ticket.ticket_id | Plain INT PK | AUTO_INCREMENT INT PK | Safe allocation when no precreated unsold ticket exists; existing IDs remain unchanged |

These are documented application modifications under the Part 3 allowance for small supporting changes, not claims of byte-identical DDL. No extra UNIQUE constraint is added to booking_agent_id or purchases.ticket_id. The original eleven core tables have the same PK/FK relationships. Exact original definitions remain in the reference SQL for instructor inspection.

## Two compatibility tables and one read-only view

purchase_agent_identity(ticket_id, customer_email, agent_email) references the official purchase and the email-keyed agent. Numeric IDs are not unique in the professor schema. New agent sales therefore write the official numeric ID plus an explicit email annotation in one transaction. For externally inserted official purchases without annotations, purchase_details resolves the agent only when exactly one email has that ID. Ambiguous IDs are never guessed or exposed to either agent. check-db flags ambiguity; an operator with verified source information can use:

```sh
flask --app app link-purchase-agent --ticket-id 123 --customer customer@example.com --agent-email agent@example.com
```

This command only links a matching existing non-NULL numeric ID. It cannot fabricate a different numeric assisting agent.

legacy_flight_number(airline_name, legacy_flight_num, flight_num) preserves old alphanumeric URLs while the official flight key remains INT. Migration reserves genuine numeric keys first and assigns collision-free integer keys to legacy codes within each airline. The fresh demo maps MU101/MU102/MU103 to 101/102/103, WP101/WP102/WP103 to 201/202/203, MU200/WP200 to 200/300, and historical MUH/WPH codes to 1001.../2001.... Existing numerical IDs are never renamed to accommodate an alias.

purchase_details is a view over purchases and the identity mapping; it owns no order data. The frontend and reports query it with the same official ticket/purchase relationships.

## Unsold inventory and transactions

A teacher ticket without a purchases row is unsold inventory, not an orphan or sale. Remaining capacity counts DISTINCT purchased ticket IDs, including records with unknown dates. The first booking read locks the selected flight/plane; under that lock the app validates capacity and reuses an unsold ticket if present, otherwise allocates a ticket. It then writes purchases and any exact-agent annotation in one atomic transaction. Concurrent last-seat tests cover both precreated and newly allocated tickets.

All parameterized application statements now execute through MySQL/MariaDB SQL-level PREPARE / EXECUTE USING / DEALLOCATE PREPARE. The driver binds values into session variables; request values never form identifiers or query structure. Static DDL and seed statements execute directly. A real-server status-counter test verifies PREPARE is actually used. This is the SQL-level server facility, not a claim that PyMySQL implements the binary prepared-statement protocol. MySQL reference: https://dev.mysql.com/doc/refman/8.0/en/sql-prepared-statements.html

## Non-destructive migration

1. Back up and retain the previous database. Create a separate empty utf8mb4 target, e.g. waypoint_official.
2. Initialize the target only: DB_NAME=waypoint_official flask --app app init-db. Do not seed it.
3. Run python migrate_legacy.py --source-db OLD_V1_DB --target-db waypoint_official with credentials that can read the source and write the target.
4. Migration reads a repeatable-read READ ONLY source transaction; all target inserts are one transaction. Nonempty targets are refused. Strict SQL mode rejects truncation; failures roll back the entire target copy.
5. Run check-db against the new target; verify the mapping and actual row contents before switching DB_NAME and restarting the server with a fresh session instance.

Live migration verification preserved every account, permission and assignment row, all 24 flight attributes, and every ID/owner/agent/date for the 60 demo tickets. The original student dataset similarly preserved 5 flights and 6 tickets, including NULL dates and SHA-256 hashes. Exact checks are recorded in TEST_RESULTS.txt. Both source databases and an SQL backup remain local; no private runtime database directory is included in GitHub.

## Date, reporting and scope

The existing documented rules remain: purchase-date spending/sales/commissions exclude unknown dates; inventories and manifests include them. Completed journeys use Arrived/completed and arrival dates, grouped by city for destinations. Staff scope is read from the authenticated database row. These statistical interpretations can still differ from undisclosed instructor tests; no grade guarantee is made.

## December flight features

Two additional tables, flight_waitlist and flight_status_history, reference the official flight key. Waitlist membership also references the customer. The record_flight_status trigger records actual old/new transitions in the same transaction as the update. Updates made through the Operator route include the authenticated username. A direct database change has a NULL actor unless the session has explicitly set the actor variable. This history is operational data, not a tamper-proof audit log.

December account validation extension: customer now has an additional UNIQUE index uq_passport on (passport_country,passport_number). The original email primary key and foreign keys are unchanged. Existing installations use upgrade-accounts. Incoming data must also respect this pair constraint.
