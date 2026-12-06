# Current schema and application conventions

Authoritative source: reference/Professor_Part2_Official.sql, the complete professor Part 2 answer supplied by the user. The earlier student conversion is not the current table layout. See OFFICIAL_SCHEMA_ALIGNMENT.md for the exact seven column differences, UTF8 choice, additional identity/alias tables and migration rules.

## Data and inventory

Eleven official core tables are retained. INT flight numbers are keyed with airline_name; owned-airplane keys use airline_name/airplane_id. ticket owns only its flight linkage, while purchases owns customer, numeric assisting agent and purchase date. Unsold ticket records are valid. Capacity counts DISTINCT sold ticket IDs from purchases, not all ticket records. Each web purchase uses a held flight/plane lock, verifies inventory, reuses an unsold ticket or allocates one, and atomically writes the purchase and optional exact-agent annotation. Application paths prevent multiple owners of a ticket; check-db reports conflicting externally imported ownership.

Numeric agent IDs are descriptive and not globally unique. purchase_agent_identity fixes exact email ownership for new/migrated sales; purchase_details safely resolves ordinary teacher imports only for unique IDs. Ambiguity is reported, never guessed. Old string flight codes are translated through legacy_flight_number, preserving numeric official identity and existing links. Migration preserves dates, credentials and monetary precision; source is read-only and destination rollback is atomic.

## SQL, sessions and authorization

Every query with named values is converted by db.execute into server PREPARE with ? markers, bound SET session variables, EXECUTE USING, then DEALLOCATE. SQL structure and generated variable names are fixed application code. Unparameterized seed/DDL maintenance statements are static. A session-counter regression verifies real preparation. Query results and mutation rowcount/lastrowid are captured before deallocation. Strict SQL mode prevents truncation. Transactions remain explicit and the first inventory read is locking.

Flask uses signed cookie sessions, not encrypted or database-backed sessions. The session stores role and identity, never a password. Every protected request reloads the corresponding user; staff airline and permissions come from current DB rows. permission_required independently rechecks the required grant; Admin and Operator are independent. New accounts get no privileged grants or assignments. Every POST checks CSRF. Staff can grant only within their airline; agents can purchase only assigned airlines. No hidden form controls determine trusted identity, fare or permission.

## Dates, money and reporting

All timestamps/dates are UTC; prices are USD and aggregated with Decimal. User date ranges include the through date, translated into a half-open next-day bound. Invalid MySQL dates and arithmetic overflow are rejected. Default staff and create-preview windows are [today, today+30 days), also requiring departure_time > now; only Upcoming and Delayed departures qualify for the default staff list. Cancelled flights appear in Cancelled and All. Only the default staff Upcoming tab has an implicit date window.

Purchase-date reports exclude unknown NULL dates; inventories/manifests still include those purchases. Original student fixture has no purchase dates and retains NULL instead of departure-time guesses. Spending defaults to the past year with six calendar month buckets (current plus previous five). Agent commission defaults to the last 30 UTC calendar dates, with zero-safe total/average/count. Commission is 10 percent per assisted sale. Direct/agent revenue compares gross fares, not fares after commission. Rank ties are ordered deterministically; most frequent first-place ties remain visible.

Completed journeys use Arrived/completed and arrival dates for frequent-customer/history/destination queries; destinations combine airports by city. These documented interpretations may need adjustment if the instructor supplies a more specific test definition. Current app has no existing-fare edit flow or purchase-price snapshot; future repricing requires a documented price-snapshot extension. Payment, refunds, seat-selection and global session revocation are not implemented or required by the supplied PDF.

## Source and deployment limits

Charts use a pinned CDN with a bundled Chart.js fallback. Fonts have system fallbacks. Local demo is supported by the assignment. The official schema is now available; the previously disclosed missing-official-DDL limitation is resolved. Small type/encoding/date modifications remain explicit and are not claimed to be byte-identical teacher DDL. Follow actual course AI-use, team-plan, evaluation and demonstration requirements; automated tests cannot guarantee a grade.

## Flight categories and the demo clock

All three roles use the same flight categories. On refresh, the demo advances flights using scheduled UTC times. Cancelled flights stay cancelled. The history distinguishes automatic changes from operator updates.

Upcoming includes Delayed until scheduled departure. In progress ends at scheduled arrival. Past flights includes Arrived and legacy Completed. Cancelled is separate. All respects the same ownership and airline limits. Staff Upcoming defaults to the next 30 UTC calendar days.

This is a timetable simulation. Delayed does not change timestamps. There is no live feed or background timer. Public and role pages catch up overdue records on request, including imported schedules. Refresh an idle page to see changes. A missed interval goes directly to the due state. The history trigger records the write time and Automatic (UTC). Operators can still cancel or report an early transition. Expired states are rejected. To inspect original imported statuses, run the original queries before opening the site.
