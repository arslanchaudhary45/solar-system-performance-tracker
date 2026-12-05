# Solar System Performance Tracker

Record solar generation, energy consumption, and daily performance. Data is stored in `solar.json` next to the code.
Use it from the command line or from the web app below.

## Web app

```bash
cd solar-system-performance-tracker
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app has the same
features as the command line: add, list, edit and delete every record type,
plus the dashboard statistics. Set the `PORT` environment variable to run
on a different port.

## Setup

```bash
cd solar-system-performance-tracker
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover the service layer in `solar_system_performance_tracker.py`: adding,
editing and deleting records, validation errors and corrupted data files.

## Architecture

- `solar_system_performance_tracker.py` — the service layer: record rules, validation and storage
  (typed functions, `SolarError` on bad input). The `cmd_*` functions
  at the bottom are thin command-line wrappers around it.
- `app.py` — the Flask web UI: thin routes that validate HTTP input
  and call the service. No record rules live in the routes.
- `templates/` + `static/` — the web pages and the shared design
  system (same layout, colors and components as the other projects).
- `solar.json` — the data file (created on first use; shipped with
  a small set of clearly-marked demo records).

## Command line

```bash
cd solar-system-performance-tracker
python3 solar_system_performance_tracker.py --help
```

## Commands

### Daily readings

```bash
python3 solar_system_performance_tracker.py add-reading --date <date> --generation_kwh <generation_kwh> --consumption_kwh <consumption_kwh> --capacity_kw <capacity_kw> --notes <notes>
python3 solar_system_performance_tracker.py list-readings
python3 solar_system_performance_tracker.py edit-reading 1 --date <new value>
python3 solar_system_performance_tracker.py delete-reading 1
```


## Data

Records are saved in `solar.json` in this folder.
