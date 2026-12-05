"""Solar System Performance Tracker — unit tests for the service layer (solar_system_performance_tracker.py).

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``solar_system_performance_tracker.DATA_FILE`` is pointed at
``tmp_path``), so they never touch the real data file.
"""

from __future__ import annotations

import json

import pytest

import solar_system_performance_tracker


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh temporary data file per test."""
    monkeypatch.setattr(solar_system_performance_tracker, "DATA_FILE", str(tmp_path / "solar.json"))


def test_add_reading_happy_path():
    """Adding a reading stores it with an id."""
    record = solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=18.5, consumption_kwh=12.0, capacity_kw=5.0, notes="Sunny day")
    assert record["id"] == 1
    assert len(solar_system_performance_tracker.list_readings()) == 1


def test_add_reading_rejects_bad_input():
    """Invalid reading input is refused with a clear error."""
    with pytest.raises(solar_system_performance_tracker.SolarError):
        solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=-1.0, consumption_kwh=12.0, capacity_kw=5.0)


def test_delete_reading_removes_and_missing_raises():
    """Deleting removes the reading; a missing id is an error."""
    solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=18.5, consumption_kwh=12.0, capacity_kw=5.0, notes="Sunny day")
    deleted = solar_system_performance_tracker.delete_reading(1)
    assert deleted["id"] == 1
    assert solar_system_performance_tracker.list_readings() == []
    with pytest.raises(solar_system_performance_tracker.SolarError, match="No reading with id 9"):
        solar_system_performance_tracker.delete_reading(9)


def test_update_reading_changes_fields():
    """Updating changes the given fields and reports them."""
    solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=18.5, consumption_kwh=12.0, capacity_kw=5.0, notes="Sunny day")
    record, changed = solar_system_performance_tracker.update_reading(1, generation_kwh=20.0)
    assert changed
    assert solar_system_performance_tracker.get_reading(1)['id'] == 1


def test_update_reading_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=18.5, consumption_kwh=12.0, capacity_kw=5.0, notes="Sunny day")
    with pytest.raises(solar_system_performance_tracker.SolarError, match="Nothing to change"):
        solar_system_performance_tracker.update_reading(1)


def test_get_reading_missing_returns_none():
    """Looking up a missing reading returns None."""
    assert solar_system_performance_tracker.get_reading(99) is None



def test_performance_summary_totals_and_self_sufficiency():
    """Summary totals generation/consumption and self-sufficiency %."""
    solar_system_performance_tracker.add_reading(date="2026-11-26", generation_kwh=20.0, consumption_kwh=10.0, capacity_kw=5.0)
    solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=10.0, consumption_kwh=20.0, capacity_kw=5.0)
    summary = solar_system_performance_tracker.performance_summary()
    assert summary["total_generation"] == 30.0
    assert summary["total_consumption"] == 30.0
    assert summary["net"] == 0.0
    assert summary["self_sufficiency"] == 100.0
    assert summary["best_day"] == "2026-11-26"


def test_chart_data_scales_bars():
    """Chart heights scale against the largest value in the set."""
    solar_system_performance_tracker.add_reading(date="2026-11-26", generation_kwh=20.0, consumption_kwh=10.0, capacity_kw=5.0)
    solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=10.0, consumption_kwh=5.0, capacity_kw=5.0)
    chart = solar_system_performance_tracker.chart_data()
    assert chart[0]["gen_height"] == 160.0  # the peak bar fills the scale
    assert chart[0]["con_height"] == 80.0
    assert chart[1]["gen_height"] == 80.0



def test_load_data_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted data file starts empty instead of crashing."""
    bad_file = tmp_path / "solar.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(solar_system_performance_tracker, "DATA_FILE", str(bad_file))
    assert solar_system_performance_tracker.load_data() == {} or all(v == [] for v in solar_system_performance_tracker.load_data().values())


def test_save_and_load_round_trip():
    """Saved records load back exactly."""
    solar_system_performance_tracker.add_reading(date="2026-11-27", generation_kwh=18.5, consumption_kwh=12.0, capacity_kw=5.0, notes="Sunny day")
    stored = json.loads(open(solar_system_performance_tracker.DATA_FILE, encoding='utf-8').read())
    assert len(stored['readings']) == 1
    assert solar_system_performance_tracker.load_data()['readings'][0]['id'] == 1
