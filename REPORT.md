# Report: Cloud-Based Temperature Monitoring System

## 1. Introduction

This project simulates an IoT temperature sensor, persists its
readings in a free cloud database, and exposes those readings through
a web dashboard with a table and a live line chart. It is split into
two independent programs that communicate only through the shared
cloud database, mirroring how a real IoT deployment separates the
"edge" device from the "backend" application:

- **Part A — Sensor Simulator** (`sensor/simulate_sensor.py`): a
  standalone Python script that generates a random temperature every
  5 seconds and uploads it.
- **Part B — Web Application** (`webapp/app.py`): a Flask app that
  reads from the same database and renders it as a table and chart.

## 2. Technology choices

| Concern | Choice | Reason |
|---|---|---|
| Sensor language | Python 3 | Required by the assignment; simple `time.sleep` loop is sufficient to simulate a periodic sensor. |
| Cloud database | Supabase (managed Postgres) | Free tier, a first-class Python client (`supabase-py`), and a normal relational schema that is easy to query with filters (`gte`/`lte` on date). |
| Web framework | Flask | Lightweight, minimal boilerplate for a small dashboard with two dynamic routes and one static template. |
| Charting | Chart.js (via CDN) | No build step required; updates in place via `chart.update()` for the auto-refresh requirement. |
| Data transfer between simulator and dashboard | Shared Supabase table only | Keeps the two programs fully decoupled — either one can be stopped/restarted independently, which is how a real sensor and a real dashboard server would behave. |

## 3. Database schema

A single table, `temperature_readings`, stores one row per reading:

| Column | Type | Purpose |
|---|---|---|
| `id` | `bigint identity` | Primary key |
| `temperature` | `numeric(5,2)` | Reading in °C, 20.0–40.0 |
| `reading_date` | `date` | Calendar date of the reading, used for filtering |
| `reading_time` | `time` | Clock time of the reading, used for chart labels |
| `reading_timestamp` | `timestamptz` | Full timestamp, used for ordering |

Splitting date, time, and full timestamp into separate columns
follows the assignment's field list directly (temperature, date,
time) while still keeping one sortable timestamp column for correct
chronological ordering — Postgres' `timestamptz` avoids the ambiguity
that comparing separate date/time strings would introduce.

Row Level Security policies (in `schema.sql`) allow the sensor script
to `insert` and the web app to `select`, so the project can run with
just the `anon` public API key rather than the more powerful
`service_role` key.

## 4. Workflow

1. **Generation.** `simulate_sensor.py` loops forever: pick a random
   float in `[20.0, 40.0]`, round to one decimal, capture the current
   date/time, insert into Supabase, print a confirmation line, sleep
   5 seconds. `Ctrl+C` stops the loop.
2. **Storage.** Each insert is a single `client.table(...).insert(...)
   .execute()` call. Failures (e.g., network issues) are caught and
   printed instead of crashing the loop, so a single dropped reading
   doesn't stop the simulator.
3. **Retrieval.** `app.py`'s `fetch_records()` runs a
   `select("*").order("reading_timestamp")` query, optionally narrowed
   with `.gte("reading_date", start)` / `.lte("reading_date", end)`
   when the user applies a date filter.
4. **Visualization.**
   - `GET /` renders the initial page with server-side data (table +
     the JSON array Chart.js starts from), so the dashboard shows
     data immediately on first load, not just after the first
     JavaScript refresh.
   - `GET /api/data` returns the same data as JSON and is polled by
     the browser every 5 seconds (`setInterval`) to pick up new
     sensor readings without reloading the page.
   - `GET /export/csv` streams the currently filtered records as a
     downloadable CSV.

## 5. Web application design

The dashboard (`templates/index.html`) has four regions:

- **Latest reading card** — shows the most recent temperature and
  timestamp, updated on every auto-refresh cycle.
- **Filter bar** — two date inputs plus Apply/Clear/Export buttons;
  filtering re-queries `/api/data` with query-string parameters and
  updates both the chart and the table together, so they never show
  mismatched ranges.
- **Line chart** — Chart.js line chart of temperature vs. time,
  restyled to match a dark dashboard theme; animation is disabled so
  the 5-second refresh doesn't cause visible jank.
- **Records table** — scrollable, newest reading at the top, with a
  live row count.

## 6. Bonus features implemented

- **Filter records by date** — From/To inputs backed by `gte`/`lte`
  queries on `reading_date`.
- **Latest reading on dashboard** — dedicated card, refreshed with
  the rest of the data.
- **Auto-refresh every 5 seconds** — `setInterval(refreshData, 5000)`
  re-fetches `/api/data` and calls `chart.update()` in place; no
  `window.location.reload()` is used anywhere.
- **CSV export** — `/export/csv` writes a CSV in memory (`io.StringIO`
  + `csv.writer`) and returns it with a `Content-Disposition` header
  so the browser downloads it directly; it respects whatever date
  filter is currently active.

**Not implemented — user authentication.** Given the scope of this
assignment (a local demo dashboard), authentication was left out to
keep the deliverable focused, but the natural extension is
Flask-Login with a `users` table in the same Supabase project, or
simply gating the app behind Supabase's own email/password auth and
checking the session in a `before_request` hook.

## 7. How to reproduce the deliverables

- **Console output** — run `sensor/simulate_sensor.py`; each line
  printed matches the assignment's sample format.
- **Cloud database screenshot** — after the simulator has run for a
  few cycles, open the Supabase Table Editor on
  `temperature_readings` and screenshot the populated rows.
- **Web app screenshot** — run `webapp/app.py`, open
  `http://127.0.0.1:5000`, and screenshot the table + chart once a few
  readings have come in.

See `README.md` for exact setup and run commands.
