#!/usr/bin/env python3
"""Solar System Performance Tracker — Record solar generation, energy consumption, and daily performance.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_data`` / ``save_data`` plus one add/list/update/
delete set per record type). They raise :class:`SolarError` on bad input or a
missing record instead of printing or exiting, so the command-line app
and the Flask web app (``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Records are stored in ``solar.json`` next to this file. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "solar.json")


class SolarError(ValueError):
    """Raised when a solar system performance tracker operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store from :data:`DATA_FILE`.

    Returns an empty store when the file does not exist yet, and also
    when it is corrupted (a warning is printed to stderr in that case).
    """
    if not os.path.exists(DATA_FILE):
        return {"readings": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty store.", file=sys.stderr)
            return {"readings": []}
    if not isinstance(data, dict):
        return {"readings": []}
    data.setdefault("readings", [])
    return data


def save_data(data: dict) -> None:
    """Persist ``data`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string into a :class:`datetime.date`.

    Raises :class:`SolarError` on bad input.
    """
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise SolarError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def next_id(items: list[dict]) -> int:
    """Return the next free id for ``items``."""
    return max((t["id"] for t in items), default=0) + 1


def find_item(items: list[dict], item_id: int) -> dict | None:
    """Return the record with ``item_id``, or ``None`` when missing."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def _req_str(value: object, label: str) -> str:
    """Require a non-blank string; raise :class:`SolarError` otherwise."""
    text = str(value or '').strip()
    if not text:
        raise SolarError(f"{label} is required.")
    return text


def _opt_str(value: object) -> str | None:
    """Return a stripped string, or ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _to_float(value: object, label: str) -> float:
    """Coerce ``value`` to a float >= 0; raise :class:`SolarError` otherwise."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise SolarError(f"{label} must be a number, got {value!r}.")
    if number < 0:
        raise SolarError(f"{label} cannot be negative.")
    return number


def _to_float_any(value: object, label: str) -> float:
    """Coerce ``value`` to a float (negatives allowed); raise :class:`SolarError` otherwise."""
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise SolarError(f"{label} must be a number, got {value!r}.")


def _to_int(value: object, label: str) -> int:
    """Coerce ``value`` to an int >= 0; raise :class:`SolarError` otherwise."""
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise SolarError(f"{label} must be a whole number, got {value!r}.")
    if number < 0:
        raise SolarError(f"{label} cannot be negative.")
    return number


def _to_date(value: object, label: str = "date") -> date | None:
    """Coerce ``value`` to a date (or ``None`` when blank)."""
    if value is None or str(value).strip() == '':
        return None
    if isinstance(value, date):
        return value
    return parse_date(str(value), label)


# ---------------------------------------------------------------------------
# Daily readings
# ---------------------------------------------------------------------------

def add_reading(date: date | str | None = None, generation_kwh: float | None = None, consumption_kwh: float | None = None, capacity_kw: float | None = None, notes: str = "") -> dict:
    """Create a reading, persist it and return it.

    Raises :class:`SolarError` on invalid input.
    """
    _d = _to_date(date, "Date")
    if _d is None:
        raise SolarError(f"Date is required.")
    date = _d
    generation_kwh = _to_float(generation_kwh, "Generation (kWh)")
    consumption_kwh = _to_float(consumption_kwh, "Consumption (kWh)")
    capacity_kw = _to_float(capacity_kw, "System capacity (kW)")
    notes = _opt_str(notes)
    data = load_data()
    record = {
        "id": next_id(data["readings"]),
        "date": date.isoformat() if date else None,
        "generation_kwh": generation_kwh,
        "consumption_kwh": consumption_kwh,
        "capacity_kw": capacity_kw,
        "notes": notes,
        "created": date.today().isoformat(),
    }
    data["readings"].append(record)
    save_data(data)
    return record


def list_readings() -> list[dict]:
    """Return all readings, newest first by id."""
    return sorted(load_data()["readings"], key=lambda r: r["id"], reverse=True)


def get_reading(reading_id: int) -> dict | None:
    """Return the reading with ``reading_id``, or ``None``."""
    return find_item(load_data()["readings"], reading_id)


def update_reading(reading_id: int, date: date | str | None | None = None, clear_date: bool = False, generation_kwh: float | None = None, consumption_kwh: float | None = None, capacity_kw: float | None = None, notes: str | None = None) -> tuple[dict, list[str]]:
    """Update a reading and return ``(record, changed)``.

    Raises :class:`SolarError` when the reading is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["readings"], reading_id)
    if record is None:
        raise SolarError(f"No reading with id {reading_id}.")
    changed: list[str] = []
    if date is not None:
        _d = _to_date(date, "Date")
        if _d is None:
            raise SolarError(f"Date is required.")
        date = _d
        record["date"] = date.isoformat() if date else None
        changed.append("Date")
    if clear_date:
        record["date"] = None
        changed.append("Date cleared")
    if generation_kwh is not None:
        generation_kwh = _to_float(generation_kwh, "Generation (kWh)")
        record["generation_kwh"] = generation_kwh
        changed.append("Generation (kWh)")
    if consumption_kwh is not None:
        consumption_kwh = _to_float(consumption_kwh, "Consumption (kWh)")
        record["consumption_kwh"] = consumption_kwh
        changed.append("Consumption (kWh)")
    if capacity_kw is not None:
        capacity_kw = _to_float(capacity_kw, "System capacity (kW)")
        record["capacity_kw"] = capacity_kw
        changed.append("System capacity (kW)")
    if notes is not None:
        notes = _opt_str(notes)
        record["notes"] = notes
        changed.append("Notes")
    if not changed:
        raise SolarError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_reading(reading_id: int) -> dict:
    """Delete a reading and return it.

    Raises :class:`SolarError` when the reading is missing.
    """
    data = load_data()
    record = find_item(data["readings"], reading_id)
    if record is None:
        raise SolarError(f"No reading with id {reading_id}.")
    data["readings"].remove(record)
    save_data(data)
    return record



def performance_summary() -> dict:
    """Return totals, averages and self-sufficiency for all readings."""
    readings = load_data()["readings"]
    total_gen = sum(float(r.get("generation_kwh") or 0) for r in readings)
    total_con = sum(float(r.get("consumption_kwh") or 0) for r in readings)
    best = max(readings, key=lambda r: float(r.get("generation_kwh") or 0),
               default=None)
    return {
        "days": len(readings),
        "total_generation": round(total_gen, 2),
        "total_consumption": round(total_con, 2),
        "net": round(total_gen - total_con, 2),
        "avg_generation": round(total_gen / len(readings), 2) if readings else 0,
        "self_sufficiency": round(total_gen / total_con * 100, 1) if total_con else 0,
        "best_day": best["date"] if best else None,
        "best_generation": float(best["generation_kwh"]) if best else 0,
    }


def chart_data(limit: int = 14) -> list[dict]:
    """Return the most recent ``limit`` days with bar heights for the chart.

    Heights are scaled 0–160 px against the largest value in the set,
    so the template can draw a plain inline-SVG bar chart.
    """
    readings = sorted(load_data()["readings"], key=lambda r: r["date"])[-limit:]
    peak = max([float(r.get("generation_kwh") or 0)
                for r in readings] +
               [float(r.get("consumption_kwh") or 0) for r in readings]
               + [1.0])
    rows = []
    for r in readings:
        gen = float(r.get("generation_kwh") or 0)
        con = float(r.get("consumption_kwh") or 0)
        rows.append({
            "date": r["date"], "generation": gen, "consumption": con,
            "gen_height": round(gen / peak * 160, 1),
            "con_height": round(con / peak * 160, 1),
        })
    return rows


def dashboard_stats() -> dict:
    """Return the performance summary as dashboard stats."""
    return performance_summary()



# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add_reading(args: argparse.Namespace) -> int:
    """Add a reading from parsed CLI arguments."""
    try:
        record = add_reading(date=args.date, generation_kwh=args.generation_kwh, consumption_kwh=args.consumption_kwh, capacity_kw=args.capacity_kw, notes=args.notes)
    except SolarError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Daily reading [#{record['id']}] {record.get('date') or ''}")
    return 0


def cmd_list_readings(args: argparse.Namespace) -> int:
    """List readings from parsed CLI arguments."""
    records = list_readings()
    if not records:
        print("No readings found.")
        return 0
    for record in records:
        print(format_reading(record))
    return 0


def cmd_delete_reading(args: argparse.Namespace) -> int:
    """Delete a reading from parsed CLI arguments."""
    try:
        record = delete_reading(args.id)
    except SolarError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Daily reading [#{record['id']}].")
    return 0


def cmd_edit_reading(args: argparse.Namespace) -> int:
    """Edit a reading from parsed CLI arguments."""
    try:
        record, changed = update_reading(args.id, date=args.date, generation_kwh=args.generation_kwh, consumption_kwh=args.consumption_kwh, capacity_kw=args.capacity_kw, notes=args.notes, clear_date=args.clear_date)
    except SolarError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Daily reading [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_reading(record: dict) -> str:
    """Render one reading as a line for the command line."""
    return f"[{record['id']}] Date: {record.get('date') or '-'} | Generation (kWh): {record.get('generation_kwh') or '-'} | Consumption (kWh): {record.get('consumption_kwh') or '-'} | System capacity (kW): {record.get('capacity_kw') or '-'} | Notes: {record.get('notes') or '-'}"



def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="solar_system_performance_tracker.py",
        description="Solar System Performance Tracker — Record solar generation, energy consumption, and daily performance.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add-reading", help="Add a new daily reading.")
    p_add.add_argument("--date", type=parse_date, required=True, help="Date (YYYY-MM-DD).")
    p_add.add_argument("--generation_kwh", type=float, required=True, help="Generation (kWh).")
    p_add.add_argument("--consumption_kwh", type=float, required=True, help="Consumption (kWh).")
    p_add.add_argument("--capacity_kw", type=float, required=True, help="System capacity (kW).")
    p_add.add_argument("--notes", default="", help="Notes.")
    p_add.set_defaults(func=cmd_add_reading)

    p_list = sub.add_parser("list-readings", help="List readings.")
    p_list.set_defaults(func=cmd_list_readings)

    p_del = sub.add_parser("delete-reading", help="Delete a daily reading.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_reading)

    p_edit = sub.add_parser("edit-reading", help="Edit a daily reading.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--date", type=parse_date, help="New date (YYYY-MM-DD).")
    p_edit.add_argument("--clear-date", action="store_true", help="Remove the date.")
    p_edit.add_argument("--generation_kwh", type=float, help="New generation (kwh).")
    p_edit.add_argument("--consumption_kwh", type=float, help="New consumption (kwh).")
    p_edit.add_argument("--capacity_kw", type=float, help="New system capacity (kw).")
    p_edit.add_argument("--notes", help="New notes.")
    p_edit.set_defaults(func=cmd_edit_reading)


    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
