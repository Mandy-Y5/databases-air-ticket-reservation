# Manual test checklist

Import schema.sql then seed.sql into a new database and start the app. All demo passwords are **password123**. Agent IDs are 1001 (agent@example.com), 1002 (global@example.com), and 1003 (newagent@example.com). Use a fresh seed if you need the exact original 60 purchases and last-seat states. Every action listed is implemented server-side; controls being hidden is not the authorization mechanism.

| # | Use case | Procedure and expected result |
|---|---|---|
| 1 | Public flight search | Search Shanghai -> JFK with the departure date shown on the homepage; only future matching Upcoming/Delayed flights appear. Search PVG -> JFK and a displayed date; results narrow correctly. An unmatched airport gives a helpful empty state. |
| 2 | Public status | Look up MU101 on its departure or arrival date. See status, airports and timestamps. Omit the date: inline validation. Optional airline disambiguates identical flight numbers. |
| 3 | Registration | Create a full customer; missing/invalid dates/passwords are rejected inline. Register an agent with a positive agent ID. An existing email is rejected; a different email may use ID 1001 because the professor ER keys agents by email. Register staff in China Eastern: no permissions. New agent has no airline assignment. |
| 4 | Login and home | Select the correct role; customers enter email/password, agents also enter agent ID, and staff enter username/password. Wrong password or wrong role: inline error. Success: role-specific overview with nav, user card and KPI tiles. Staff usernames need not be email addresses. |
| 5 | Customer flights | Login alice@example.com. Default Upcoming; switch In progress, Past flights, Cancelled and All. Filter source/destination by city/airport and both date bounds. Other customers' tickets are absent. |
| 6 | Customer purchase | Search and select MU101; confirm. A new owned ticket and date-only ticket_purchase row appear together and My flights shows confirmation. Attempt MU103 after its last seat is taken: sold-out error. Past/cancelled flights cannot be bought. Changing hidden customer/price/agent values cannot alter server identity or fare. |
| 7 | Customer spending | Past-year total and six-month bar chart appear. Select an inclusive date range or one month; both total and chart update. Missing months are zero-filled. Missing/reversed bounds are rejected. |
| 8 | Customer logout | Log out via sidebar. Goodbye page appears, with home/sign-in links. A protected URL now redirects to login. |
| 9 | Agent flights | Login agent@example.com with ID 1001. View upcoming/past/all assisted bookings and filters. Other agents' sales remain absent. |
| 10 | Agent purchase | Buy MU101 for bob@example.com: agent@example.com is recorded as the assisting agent email (its displayed ID is 1001). Unknown customer fails. Buying WP101 fails with 403. Login newagent@example.com with ID 1003: all airlines fail until an Admin assigns this account. |
| 11 | Agent search | Agent can search the public schedule from sidebar, including unassigned airlines. Purchase still enforces the assignment independently. |
| 12 | Commission | Past 30 UTC dates: total commission, average per sold ticket and count. Custom range updates all three. Commission is 10% per assisted ticket, rounded to cents; empty periods show zero average. |
| 13 | Top customers | Agent top-five ticket counts (six months) and top-five commission (year) each have a bar chart and a matching table. |
| 14 | Agent logout | POST logout clears the session and returns the goodbye page. |
| 15 | Staff flights / manifest | Login staff@ce.example. Default own-airline next-30-day schedule; use past/current/upcoming tabs and date/route filters. Open MU101 passenger list. WP101 manifest is inaccessible. |
| 16 | Create flight | Login admin@ce.example. Choose a plane from own fleet, airports, future timestamps, price and initial status. Arrival <= departure, nonexistent/other-airline plane, invalid status/negative price and duplicate number fail. Success appears in own schedule. |
| 17 | Change status | Login operator@ce.example. Change MU101 to Delayed; verify public status. Ordinary staff POST fails with 403; foreign WP101 fails. Admin-only permission without Operator also fails. |
| 18 | Add airplane | Admin adds ID 4 with positive capacity. Confirmation lists all own-airline airplanes. Duplicate ID/invalid capacity fails. A forged airline field is ignored. |
| 19 | Add airport | Admin adds SFO / San Francisco. It appears in the global airport directory and flight selectors. Duplicate airport gives an inline error. Other roles are denied. |
| 20 | Top agents | Staff Booking agents report shows top five by monthly and yearly ticket count and past-year commission. Another airline's agent totals are excluded. |
| 21 | Frequent customers | Most frequent completed travelers last year are shown, including ties. Look up alice@example.com; history contains only Arrived China Eastern flights. |
| 22 | Sales reports | Past-month/year counts, custom range count/revenue and month-wise chart match purchase-date data. Custom end date includes the entire day. |
| 23 | Revenue mix | Past-month and past-year pie/doughnut charts show gross direct vs agent-assisted fares; tables match. Only staff airline is included. |
| 24 | Top destinations | Top-three destination cities for past 3 months and year are counted from completed passenger journeys. |
| 25 | Grant permissions | Admin selects a same-airline staff member and checks Admin/Operator. Existing grants stay; no duplicate rows. Cross-airline target, invalid permission, and non-Admin callers are denied. A logged-in target gains access on their next request. |
| 26 | Assign agent | Admin adds newagent@example.com by email. Assignment only affects their own airline. Nonexistent agents fail inline. Repeat is harmless. The agent can now book own-airline flights. |
| 27 | Staff logout | Session clears, goodbye page appears and protected routes redirect to sign-in. |

## Permission-denial matrix

Use direct URL/POST requests as well as the UI. CSRF tokens are required even for denied POST tests; the automated helpers supply them.

| Action | Customer | Agent | Staff (none) | Operator only | Admin only | Admin + Operator |
|---|---|---|---|---|---|---|
| Own-airline staff reports/manifests | 403 | 403 | Allowed | Allowed | Allowed | Allowed |
| Create flight / airplane / airport | 403 | 403 | 403 | 403 | Allowed | Allowed |
| Grant permission / assign agent | 403 | 403 | 403 | 403 | Allowed | Allowed |
| Change flight status | 403 | 403 | 403 | Allowed | 403 | Allowed |
| Modify another airline | 403 | 403 | Denied | Denied | Denied | Denied |

All anonymous protected GETs redirect to login. Missing/invalid CSRF yields 400. A staff member registering with a forged Admin field receives no grant. Changing the session airline field does not override the database staff airline.

## Transaction and display checks

- Submit two concurrent purchases for MU103's one remaining seat: exactly one succeeds; sold count becomes 2, with no orphan tickets.
- Simulate failure of the ticket_purchase INSERT after ticket INSERT: the transaction removes the ticket too. AUTO_INCREMENT gaps are acceptable.
- Under the original fixture, China Eastern has 30 purchased tickets with gross revenue **19,985.00**, direct **7,565.00**, assisted **12,420.00**. Agent 1001 has 19 purchases and total commission **1,242.00** over an all-history range.
- SQL injection strings in search/login/grant fields remain data. HTML script strings in an airport city are escaped in the directory.
- Narrow the viewport below 900px: sidebar becomes a top menu. Tables scroll within their cards; forms and grids reflow on phones. Toggle navigation and dismiss toasts using keyboard-accessible buttons.
- Chart.js uses the specified CDN. If offline, complete tables still show every report value, with an unavailable-chart message instead of a blank report.

## Professor Project 1 additions

- Agent login fails when any of email, password or agent ID is missing/incorrect.
- Register two different agent emails with ID 1001. Assign only the intended email and verify each agent sees only their own sales and commission; numeric ID never confers another email's access.
- Register a staff account with a plain username such as `plain_staff`; login succeeds without an email-shaped username, and no permissions are granted at registration.
- Public status requires the flight number and UTC arrival or departure date. Airline alone cannot replace the date. Use View all upcoming flights to clear the filters.
- Staff Sales reports contains Flight status breakdown. Across an all-history window China Eastern has 12 flights, including 1 Delayed; the other airline is excluded.
- Compare schema.sql with reference/part2_v1_derived.sql: all ten original table definitions match except the documented ticket ID AUTO_INCREMENT allocator. There are 12 core foreign keys and 1 reporting-extension foreign key.

## Full-mark Project 2 submission

- Initialize a new empty database and run seed-project2; expect 5 flights and 6 tickets. A second import refuses without changing rows.
- Log in with each original account in README; staff02 must be denied permission management. Incorrect SHA-256 passwords must fail.
- Query status for China Eastern/MU589 and MU591 to verify original in-progress/completed values.
- Alice's All reservations includes three original tickets and Unknown purchase dates. Purchase-date reports exclude them, while staff manifests and completed-flight history retain them.
- Use the original dates in flight filters. All original departures are past as of October 21, 2026, so upcoming search is empty.
- Create a future flight as staff01, buy as a customer/authorized agent, and verify a new ticket ID above 6 and a real UTC purchase date.

## Project 3 default staff schedule (pages 4-5)

- As admin@ce.example, open /staff/flights without parameters: Upcoming is active; MU101/MU102/MU103 appear, MU200 and Waypoint Air flights do not.
- Check flight 200 under All. It moves from In progress to Past flights at scheduled arrival on refresh. Custom dates can extend the upcoming window.
- Open /staff/flights/new: own-airline next-30-day departures appear beneath the form, with manifest links, status and seat totals.
- Trigger a validation error: the form error and upcoming list are both retained. Create a valid future flight within the window: after redirect it is visible, and reopening the form includes it.
- A departure beyond 30 days is excluded from both default lists but can be found with an appropriate date filter. Both regression cases test this in an isolated database.
- With the original historical Project 2 dataset, the form displays the helpful empty-list message. This is expected; it does not change the original timestamps.

## Date-domain regression (2026-11-26)

- Public search/status: 9999-12-31 and 0001-01-01 show field validation errors, no server exception.
- Each role report: an overflowing end date or month returns controlled 400; a valid 9999-12-01 to 9999-12-30 range renders an empty result safely.
- Customer registration: birth date 0001-01-01 is rejected before writing MySQL.

## Passenger booking checks

We block duplicate tickets for the same passenger across both booking channels. A different flight with overlapping times triggers a warning. We check availability again before issuing the ticket. The application locks the flight and customer before checking existing purchases. Imported or earlier orders remain unchanged. Cancelled flights and touching intervals do not trigger warnings. No transfer buffer is assumed. Agents see details only for assigned airlines. Confirmation expires after ten minutes or a changed conflict list.

On a new two-seat flight, book for Alice, retry directly and via agent (both rejected). Open checkout as Clara before an agent buys the last seat for Bob. Submit as Clara and verify sold out and exactly two passengers. On a separate overlapping flight verify Go back leaves inventory unchanged and Book anyway issues one ticket.

## Flight lifecycle

All three roles use the same flight categories. On refresh, the demo advances flights using scheduled UTC times. Cancelled flights stay cancelled. The history distinguishes automatic changes from operator updates. Test the same ticket as its customer, selling agent and airline staff. Check the exact departure and arrival boundaries. Repeated refreshes must not duplicate history. Cancel a separate future flight, check Cancelled and All, then restore its original state. An expired schedule must reject a return to Upcoming.

## Return links and alternative departures

- At desktop and phone widths, open a filtered search, follow Find alternatives and return. Verify the original search filters and scroll position. Check both a route with results and an empty 72-hour window.
- From Overview open a waitlist, then alternative departures. Return twice. The traveler stays on the list. Selecting Leave waitlist is a separate action.
- From the staff All tab open a passenger manifest, then a capacity or delay preview. Return to the manifest and then the filtered schedule. Direct visits use a safe parent link when no navigation trail is available.

## Responsive text and reports

- At 320 px, check the public navigation, a sold-out flight as a customer, both waitlist and alternative links, and the complete date controls in each role's reports.
- Select the same start and through date. Both displayed dates should match the selected day. Compare the totals with purchases on that UTC date.
- Resize a wide passenger table. The scrolling hint should appear only when columns extend beyond the panel. Tab to the table and use the arrow keys to read the remaining columns.
- Check long account names, email addresses, airport names and large totals on narrow screens. Read the exact values in the tables below the charts when chart ticks are abbreviated.
