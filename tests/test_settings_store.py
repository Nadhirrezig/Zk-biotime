"""SQLite settings store: seeding, round trips, validation."""
from datetime import date, time

import pytest

from zkreport.engine import compute
from zkreport.engine.models import Employee, Holiday, SchedulePeriod, ShiftDef, Status
from zkreport.store.seed import DEFAULT_SETTINGS
from zkreport.store.settings_store import SettingsStore


@pytest.fixture
def store(tmp_path):
    s = SettingsStore(tmp_path / "settings.db")
    yield s
    s.close()


def test_seeded_defaults(store):
    assert store.all_settings() == DEFAULT_SETTINGS
    config = store.engine_config()
    assert config.timezone == "Africa/Tunis"
    assert config.rules.duplicate_window_min == 5
    assert config.excluded_emp_codes == frozenset({"1"})
    assert {s.code for s in config.shifts} >= {"ADM", "PRD_N", "GARD_J", "GARD_N"}
    assert {p.department for p in config.periods} == {"Administration", "Production", "Gardiennage"}
    assert any(h.name.startswith("Fête de la République") and h.recurring for h in config.holidays)


def test_seed_runs_once_and_user_edits_survive_reopen(tmp_path):
    path = tmp_path / "settings.db"
    s = SettingsStore(path)
    s.set_many({"duplicate_window_min": 8, "timezone": "Africa/Tunis"})
    s.save_schedule([ShiftDef("X", "Test", time(9, 0), time(18, 0))],
                    [SchedulePeriod("Dept", ("X",), frozenset({0}))], [])
    s.close()
    s = SettingsStore(path)
    assert s.get_int("duplicate_window_min") == 8
    assert [x.code for x in s.shifts()] == ["X"]
    assert s.holidays() == []
    s.close()


def test_period_round_trip(store):
    period = SchedulePeriod("Administration", ("ADM",), frozenset({0, 2}),
                            valid_from=(11, 1), valid_to=(2, 28), priority=5, name="Hiver")
    store.save_schedule(store.shifts(), [period], [Holiday(date(2026, 1, 1), "An", True)])
    assert store.periods() == [period]


@pytest.mark.parametrize("bad", [
    {"duplicate_window_min": "abc"},
    {"late_tolerance_min": "10"},       # removed setting
    {"unknown_key": "1"},
])
def test_invalid_settings_rejected(store, bad):
    with pytest.raises((ValueError, KeyError)):
        store.set_many(bad)


def test_schedule_validation(store):
    shifts = [ShiftDef("A", "A", time(8), time(16))]
    with pytest.raises(ValueError):
        store.save_schedule(shifts, [SchedulePeriod("D", ("B",), frozenset({0}))], [])
    with pytest.raises(ValueError):
        store.save_schedule(shifts + shifts, [], [])
    assert {s.code for s in store.shifts()} >= {"ADM"}  # unchanged after failures


def test_seeded_config_drives_engine(store):
    rahma = Employee("302", "Rahma", "Achour", "Administration")
    results = compute([rahma], [], store.engine_config(), date(2026, 7, 25), date(2026, 7, 26))
    assert [r.status for r in results] == [Status.HOLIDAY, Status.REST]


def test_db_params(store):
    p = store.db_params()
    assert (p.host, p.port, p.dbname, p.user, p.timezone) == (
        "192.168.10.6", 7497, "biotime", "postgres", "Africa/Tunis")


def test_weekdays_label():
    from zkreport.ui.labels_fr import weekdays_label
    assert weekdays_label(range(5)) == "Lun–Ven"
    assert weekdays_label([0, 2, 5]) == "Lun, Mer, Sam"
    assert weekdays_label([5, 6]) == "Sam, Dim"
    assert weekdays_label(range(7)) == "Tous les jours"


def test_removed_settings_are_purged(tmp_path):
    import sqlite3
    path = tmp_path / "old.db"
    SettingsStore(path).close()
    with sqlite3.connect(path) as db:  # simulate a database from an older version
        db.execute("INSERT INTO settings(key, value) VALUES ('late_tolerance_min', '10')")
    s = SettingsStore(path)
    assert "late_tolerance_min" not in s.all_settings()
    s.close()


def test_seeded_gardiennage_plannings(store):
    periods = [p for p in store.periods() if p.department == "Gardiennage"]
    assert {(p.emp_code, p.shift_codes) for p in periods} == {
        (None, ("GARD_N",)), ("223", ("GARD_J",))}


def test_employee_period_round_trip_and_validation(store):
    own = SchedulePeriod("", ("ADM",), frozenset({0}), name="Perso", emp_code="187")
    store.save_schedule(store.shifts(), [own], [])
    assert store.periods() == [own]
    with pytest.raises(ValueError):
        store.save_schedule(store.shifts(), [SchedulePeriod("", ("ADM",), frozenset({0}))], [])


def test_old_database_gets_emp_code_column(tmp_path):
    import sqlite3
    path = tmp_path / "v1.db"
    with sqlite3.connect(path) as db:  # schedule_periods as created by earlier versions
        db.execute("CREATE TABLE schedule_periods (id INTEGER PRIMARY KEY AUTOINCREMENT,"
                   " department TEXT NOT NULL, name TEXT NOT NULL DEFAULT '',"
                   " shift_codes TEXT NOT NULL, weekdays TEXT NOT NULL, valid_from TEXT,"
                   " valid_to TEXT, priority INTEGER NOT NULL DEFAULT 0)")
        db.execute("INSERT INTO schedule_periods(department, shift_codes, weekdays)"
                   " VALUES ('Gardiennage', 'GARD', '0,1,2,3,4,5,6')")
        db.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("INSERT INTO meta VALUES ('seeded', '1')")
    s = SettingsStore(path)
    (period,) = s.periods()                 # user data kept, not re-seeded
    assert (period.department, period.emp_code) == ("Gardiennage", None)
    s.close()


def _old_install(tmp_path, gard_start, gard_end, name="old.db"):
    """A settings file as left by earlier versions: one Gardiennage shift `GARD`."""
    import sqlite3
    path = tmp_path / name
    SettingsStore(path).close()
    with sqlite3.connect(path) as db:
        db.execute("DELETE FROM shifts WHERE code IN ('GARD_J', 'GARD_N')")
        db.execute("INSERT INTO shifts VALUES ('GARD', 'Gardiennage', ?, ?)",
                   (gard_start, gard_end))
        db.execute("DELETE FROM schedule_periods WHERE department = 'Gardiennage'")
        db.execute("INSERT INTO schedule_periods(department, name, shift_codes, weekdays)"
                   " VALUES ('Gardiennage', 'Gardiennage', 'GARD', '0,1,2,3,4,5,6')")
        db.execute("DELETE FROM meta WHERE key = 'migration_gardiennage_2_shifts'")
    return path


@pytest.mark.parametrize("start, end", [("18:00", "06:00"), ("06:00", "18:00")])
def test_upgrade_splits_old_gardiennage(tmp_path, start, end):
    path = _old_install(tmp_path, start, end)
    s = SettingsStore(path)
    codes = {x.code: (x.start, x.end) for x in s.shifts()}
    assert "GARD" not in codes
    assert codes["GARD_J"] == (time(6), time(18)) and codes["GARD_N"] == (time(18), time(6))
    guard = [p for p in s.periods() if p.department == "Gardiennage"]
    assert {(p.emp_code, p.shift_codes) for p in guard} == {
        (None, ("GARD_N",)), ("223", ("GARD_J",))}
    assert {x.code for x in s.shifts()} >= {"ADM", "PRD_N"}       # rest untouched
    s.close()


def test_upgrade_runs_once(tmp_path):
    path = _old_install(tmp_path, "18:00", "06:00")
    s = SettingsStore(path)
    s.save_schedule(s.shifts(), [p for p in s.periods() if not p.emp_code], s.holidays())
    s.close()
    s = SettingsStore(path)                     # user removed Ali's planning: not re-added
    assert not any(p.emp_code for p in s.periods())
    s.close()


def test_upgrade_leaves_custom_setups_alone(tmp_path):
    path = _old_install(tmp_path, "07:00", "19:00")   # hours changed by hand
    s = SettingsStore(path)
    assert "GARD" in {x.code for x in s.shifts()}
    assert not any(p.emp_code for p in s.periods())
    s.close()
