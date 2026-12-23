# LifeRelay AI

An offline simulation of an inter-province emergency transfer desk. A dispatcher takes an SOS, finds an ambulance, a receiving hospital and, when needed, a flight, waits for every party to confirm, approves the route and follows the journey until handover.

> All data, people, partners, times and costs are synthetic. This build cannot send a real dispatch, take a payment, contact an airport or give clinical advice.

![Air journey between two provinces on the simulation map](docs/images/air-route.png)

## What I built

### Dispatch workflow
- Seven-step case workflow from intake to closure, with the queue grouped by the action needed
- Requests to every party with acceptance, refusal, timeout, retry and clearance codes; late and duplicate replies are refused
- Timed reservations, and two separate confirmations at handover (transport team and receiving hospital)
- Role-based permissions, case and route versioning, and an audit log

### Route planning
- Time-weighted Dijkstra search on a synthetic grid of 25 places and 40 roads across three provinces
- Road or air journeys: a ground crew at each end, two independent airport slot approvals, a flight team and a receiving hospital
- ETA, P90, cost and score for the candidate plans
- Resource filtering by capability, capacity, operating hours and expiry

### Disruption recovery
- Traffic jam, road closure, vehicle breakdown, crew change, unavailable hospital, expired capacity, suspended flight, closed arrival airport and network outage
- Replanning from the last confirmed checkpoint instead of the start
- Custody tracking, so the previous crew stays responsible until the replacement takes over

![Replanned road journey around a blocked link](docs/images/road-replan.png)

### Intake
- A small multinomial Naive Bayes intent classifier written from scratch (35 demonstration phrases, 4 intents)
- Missing or conflicting details go to manual review
- No LLM and no external API

### Interface
- Plain HTML, CSS and JavaScript, with no framework or CDN
- Mode selection page and five tabs: Overview, Resources, Case queue, Manual review and Activity log
- Offline SVG map showing road legs, air legs and blocked links
- Sortable and filterable case table with a column chooser
- Search across cases, resources and events, with layouts for desktop and phone
- Editable resource directory, CSV import that quarantines invalid rows, CSV and JSON export
- Automatic mode with seeded scenarios, pause, step and speed control

### Reliability and security
- Python standard library only
- SQLite (WAL) storage with transactional commands
- Idempotency keys, `If-Match` version checks and rejection of stale sessions
- Listens on 127.0.0.1 only, checks Host and Origin, sends a Content-Security-Policy
- CSV import limited to 1 MiB and 1,000 records

### Testing and documentation
- 47 Python tests covering acceptance scenarios, HTTP behaviour and the version 2 features
- JavaScript checks that build the views for 50 saved states and 1,040 dialog variants, and run client commands against the HTTP service
- A 12,500-step seeded exercise that checks capacity, approval, handover and escalation invariants after every step ([evidence/waves.json](evidence/waves.json))
- [Engineering notes](docs/TECHNICAL.md), [verification report](evidence/VERIFICATION.md), and a Vietnamese [technical handbook](LifeRelay_AI_v2.0.0_Ho_so_ky_thuat_va_van_hanh.pdf) and [user guide](LifeRelay_AI_v2.0.0_Huong_dan_cai_dat_va_su_dung.docx)

## Architecture

| File | Role |
|---|---|
| `app.py` | Local HTTP server, sessions, security headers, export |
| `store.py` | SQLite storage, idempotency, event log |
| `engine.py` | State machine, permissions, requests and reservations, CSV import |
| `operations.py` | Resource directory, journey checkpoints, disruptions |
| `network.py` | Road and air route building and ranking |
| `planner.py` | Road graph, Dijkstra, capacity checks, intent classifier |
| `twin.py` | Sample cases and the automatic operator |
| `web/` | Interface and SVG map |

## Run

Requires Python 3.11 or newer. There are no third-party packages.

```
python -B app.py
```

Open the 127.0.0.1 address printed in the console (usually port 8765). On Windows you can double-click `START_LIFERELAY.bat`.

## Tests

```
python -S -B -m unittest discover -s tests -v
python -S -B tests/check_waves.py
python -S -B tests/verify_js.py
```

The last command needs Node.js 22 or newer.

## Limits

This is a prototype. Roles are selectable on one machine. It has no real authentication, encrypted database, external partner, GPS, weather or air traffic data, or clinical validation. Do not expose it to a public network.
