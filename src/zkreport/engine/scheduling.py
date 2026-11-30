"""Resolve what is expected of an employee on a given date."""
from __future__ import annotations

from datetime import date

from .models import Holiday, Leave, SchedulePeriod


def _norm(name: str) -> str:
    return (name or "").strip().casefold()


def periods_for(periods: tuple[SchedulePeriod, ...], department: str,
                emp_code: str | None = None) -> tuple[SchedulePeriod, ...]:
    """The periods that govern one employee: their own periods if they have any
    (e.g. a day guard in a night-guard department), otherwise the department's."""
    if emp_code is not None:
        own = tuple(p for p in periods if p.emp_code == emp_code)
        if own:
            return own
    dept = _norm(department)
    return tuple(p for p in periods if not p.emp_code and _norm(p.department) == dept)


def resolve_period(
    periods: tuple[SchedulePeriod, ...], department: str, day: date,
    emp_code: str | None = None,
) -> SchedulePeriod | None:
    """Highest-priority applicable period on `day` for the employee (own periods first,
    else the department's); None = rest day. On equal priority the first defined wins."""
    best: SchedulePeriod | None = None
    for period in periods_for(periods, department, emp_code):
        if not period.applies(day):
            continue
        if best is None or period.priority > best.priority:
            best = period
    return best


def holiday_for(holidays: tuple[Holiday, ...], day: date) -> Holiday | None:
    for holiday in holidays:
        if holiday.matches(day):
            return holiday
    return None


def leave_for(leaves, emp_code: str, day: date) -> Leave | None:
    for leave in leaves:
        if leave.emp_code == emp_code and leave.date_from <= day <= leave.date_to:
            return leave
    return None
