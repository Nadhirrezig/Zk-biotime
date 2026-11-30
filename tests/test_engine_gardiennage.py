"""Gardiennage: two fixed guard shifts. Real punches of Ali (223, day 06-18) and
Youssef (227, night 18-06), 20-30 Oct 2026, from docs/checks.txt."""
import csv
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from conftest import ALL_DAYS, FIXTURES, TZ, make_rules
from zkreport.engine import compute
from zkreport.engine.models import (
    EngineConfig, Employee, Missing, Punch, SchedulePeriod, ShiftDef, Status,
)
from zkreport.engine.scheduling import resolve_period

TUNIS = ZoneInfo("Africa/Tunis")
ALI = Employee("223", "Ali ben mohamed", "Khadhraoui", "Gardiennage")
YOUSSEF = Employee("227", "Youssef", "Kouki", "Gardiennage")
SHIFTS = (ShiftDef("GARD_J", "Gardiennage jour", time(6), time(18)),
          ShiftDef("GARD_N", "Gardiennage nuit", time(18), time(6)))
DEPT_NIGHT = SchedulePeriod("Gardiennage", ("GARD_N",), ALL_DAYS, name="Gardiennage nuit")
ALI_DAY = SchedulePeriod("Gardiennage", ("GARD_J",), ALL_DAYS, name="Ali jour", emp_code="223")


def config(*periods):
    return EngineConfig(timezone=TZ, rules=make_rules(), shifts=SHIFTS, periods=periods)


@pytest.fixture
def punches():
    with (FIXTURES / "gardiennage_punches.csv").open(encoding="utf-8") as fh:
        return [Punch(r["emp_code"], datetime.fromisoformat(r["punch_time"]))
                for r in csv.DictReader(fh)]


def hm(dt):
    return dt.astimezone(TUNIS).strftime("%H:%M") if dt else None


def rows(results, emp_code):
    return {r.day: r for r in results if r.emp_code == emp_code}


def test_employee_period_overrides_department():
    cfg = config(DEPT_NIGHT, ALI_DAY)
    day = date(2026, 10, 21)
    assert resolve_period(cfg.periods, "Gardiennage", day, "223") is ALI_DAY
    assert resolve_period(cfg.periods, "Gardiennage", day, "227") is DEPT_NIGHT
    assert resolve_period(cfg.periods, "Gardiennage", day) is DEPT_NIGHT


def test_day_guard_arrives_at_six(punches):
    """The reported bug: Ali punches ~06:00 (arrival) and sometimes ~17:50 (departure)."""
    results = compute([ALI], punches, config(DEPT_NIGHT, ALI_DAY),
                      date(2026, 10, 20), date(2026, 10, 29))
    ali = rows(results, "223")
    oct21 = ali[date(2026, 10, 21)]
    assert (oct21.shift_code, oct21.status) == ("GARD_J", Status.COMPLETE)
    assert (hm(oct21.arrival), hm(oct21.departure)) == ("05:59", "17:50")
    oct22 = ali[date(2026, 10, 22)]          # only the morning punch: departure missing
    assert (oct22.status, oct22.missing, hm(oct22.arrival)) == (
        Status.SINGLE_PUNCH, Missing.DEPARTURE, "05:58")
    assert ali[date(2026, 10, 25)].status is Status.ABSENT   # no punch that Sunday
    oct26 = ali[date(2026, 10, 26)]          # his 26/10 punch stays on 26/10
    assert hm(oct26.arrival) == "05:57"
    assert all(r.arrival is None or r.arrival.astimezone(TUNIS).hour == 5
               or r.arrival.astimezone(TUNIS).hour == 6 for r in ali.values())


def test_night_guard_still_paired_overnight(punches):
    results = compute([YOUSSEF], punches, config(DEPT_NIGHT, ALI_DAY),
                      date(2026, 10, 20), date(2026, 10, 29))
    youssef = rows(results, "227")
    assert all(r.status is Status.COMPLETE and r.shift_code == "GARD_N"
               for r in youssef.values())
    oct20 = youssef[date(2026, 10, 20)]
    assert (hm(oct20.arrival), hm(oct20.departure)) == ("18:04", "05:57")
    assert oct20.departure.astimezone(TUNIS).date() == date(2026, 10, 21)


def test_without_employee_period_day_guard_is_reversed(punches):
    """Documents the original bug: with only the department night shift, Ali's
    06:00 punches are read as departures of the previous evening."""
    results = compute([ALI], punches, config(DEPT_NIGHT), date(2026, 10, 21), date(2026, 10, 21))
    (oct21,) = results
    assert hm(oct21.arrival) == "17:50" and hm(oct21.departure) == "05:58"
