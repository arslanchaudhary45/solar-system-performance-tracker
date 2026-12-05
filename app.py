#!/usr/bin/env python3
"""Solar System Performance Tracker — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`solar_system_performance_tracker`, then renders a page or
redirects. All rules (validation, ids, sorting, statuses) live in
``solar_system_performance_tracker.py``; nothing about records is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 solar_system_performance_tracker.py --help
"""

import os
import sys
from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import solar_system_performance_tracker as service

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Solar System Performance Tracker"
APP_TAGLINE = "Daily generation vs consumption, charted"


def parse_date_field(value: str | None) -> date | None:
    """Parse a ``YYYY-MM-DD`` form value; ``None`` when blank.

    Raises :class:`service.SolarError` on a malformed date.
    """
    value = (value or "").strip()
    if not value:
        return None
    return service.parse_date(value)


def parse_number_field(value: str | None, label: str, kind: str = "float") -> float | int | None:
    """Parse a numeric form value; ``None`` when blank."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value) if kind == "float" else int(value)
    except ValueError:
        raise service.SolarError(f"{label} must be a number, got {value!r}.")


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, forms and tables for every record type."""
    readings = service.list_readings()
    try:
        stats = service.dashboard_stats()
    except service.SolarError as exc:
        flash(str(exc), "error")
        stats = {}
    chart = service.chart_data()
    return render_template("index.html", stats=stats, readings=readings, chart=chart)


@app.route("/add-reading", methods=["POST"])
def add_reading() -> str:
    """Add a daily reading from the dashboard form, then go back."""
    try:
        date = parse_date_field(request.form.get("date"))
        generation_kwh = parse_number_field(request.form.get("generation_kwh"), "Generation (kWh)", "float")
        consumption_kwh = parse_number_field(request.form.get("consumption_kwh"), "Consumption (kWh)", "float")
        capacity_kw = parse_number_field(request.form.get("capacity_kw"), "System capacity (kW)", "float")
        notes = request.form.get("notes", "")
        record = service.add_reading(date=date, generation_kwh=generation_kwh, consumption_kwh=consumption_kwh, capacity_kw=capacity_kw, notes=notes)
    except service.SolarError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added daily reading [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-reading/<int:record_id>", methods=["POST"])
def delete_reading(record_id: int) -> str:
    """Delete a daily reading, then go back to the list."""
    try:
        record = service.delete_reading(record_id)
    except service.SolarError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted daily reading [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-reading/<int:record_id>")
def edit_reading_form(record_id: int) -> str:
    """Show the edit form for one daily reading."""
    record = service.get_reading(record_id)
    if record is None:
        flash(f"No reading with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_reading.html", record=record)


@app.route("/edit-reading/<int:record_id>", methods=["POST"])
def edit_reading(record_id: int) -> str:
    """Save an edited daily reading, then go back to the list."""
    current = service.get_reading(record_id)
    if current is None:
        flash(f"No reading with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        date = parse_date_field(request.form.get("date"))
        generation_kwh = parse_number_field(request.form.get("generation_kwh"), "Generation (kWh)", "float")
        consumption_kwh = parse_number_field(request.form.get("consumption_kwh"), "Consumption (kWh)", "float")
        capacity_kw = parse_number_field(request.form.get("capacity_kw"), "System capacity (kW)", "float")
        notes = request.form.get("notes", "")
        record, changed = service.update_reading(record_id, date=date, clear_date=(date is None and bool(current.get("date"))), generation_kwh=generation_kwh if generation_kwh != current.get("generation_kwh") else None, consumption_kwh=consumption_kwh if consumption_kwh != current.get("consumption_kwh") else None, capacity_kw=capacity_kw if capacity_kw != current.get("capacity_kw") else None, notes=notes.strip() if notes.strip() != (current.get("notes") or '') else None)
    except service.SolarError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_reading_form", record_id=record_id))
    flash(f"Updated daily reading [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
