"""DST-safe dose schedule expansion on the user's own local clock.

Courses store daily wall-clock times (``HH:MM``) and calendar dates, never
fixed UTC instants. This module projects those rules into a requested local
date window using ``zoneinfo.ZoneInfo`` so a dose at ``08:00`` stays at
``08:00`` across daylight-saving transitions (23-hour and 25-hour days).

For times that fall inside a DST transition itself:
* Spring-forward gap (nonexistent local time): moved forward to the first
  valid local minute after the jump (``dst_adjustment='shifted_forward'``).
* Fall-back overlap (ambiguous local time): resolved to the first occurrence
  (``fold=0``) so the dose is scheduled once and never twice
  (``dst_adjustment='ambiguous_first_occurrence'``).
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone as dt_timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from django.utils import timezone as django_timezone

MAX_SCHEDULE_DAYS = 90


@dataclass(frozen=True)
class ScheduledDose:
    course_id: UUID
    medicine_name: str
    dose_amount: str
    notes: str
    local_date: date
    scheduled_time: str
    local_time: str
    scheduled_at_utc: datetime
    dst_adjustment: str


def today_in_timezone(tz_name: str, now_utc: datetime | None = None) -> date:
    """Return today's calendar date in ``tz_name``, never the server OS timezone."""
    reference = now_utc if now_utc is not None else django_timezone.now()
    return reference.astimezone(ZoneInfo(tz_name)).date()


def _first_valid_after_gap(
    utc_before: datetime,
    utc_after: datetime,
    tz: ZoneInfo,
) -> datetime:
    """Find the earliest UTC minute at or after the spring-forward jump."""
    target_offset = utc_after.astimezone(tz).utcoffset()
    lo = 0
    hi = int((utc_after - utc_before).total_seconds() // 60)
    while lo < hi:
        mid = (lo + hi) // 2
        candidate = utc_before + timedelta(minutes=mid)
        if candidate.astimezone(tz).utcoffset() == target_offset:
            hi = mid
        else:
            lo = mid + 1
    return utc_before + timedelta(minutes=lo)


def resolve_local_dose_time(
    local_date: date,
    time_str: str,
    tz: ZoneInfo,
) -> tuple[str, datetime, str]:
    """Resolve a local ``YYYY-MM-DD`` + ``HH:MM`` pair in ``tz``.

    Returns ``(actual_local_time, scheduled_at_utc, dst_adjustment)``.
    """
    hour_str, minute_str = time_str.split(':')
    naive = datetime(
        local_date.year,
        local_date.month,
        local_date.day,
        int(hour_str),
        int(minute_str),
    )

    dt0 = naive.replace(tzinfo=tz, fold=0)
    dt1 = naive.replace(tzinfo=tz, fold=1)
    utc0 = dt0.astimezone(dt_timezone.utc)
    utc1 = dt1.astimezone(dt_timezone.utc)
    roundtrip0 = utc0.astimezone(tz)

    if roundtrip0.replace(tzinfo=None) != naive:
        utc_before = min(utc0, utc1)
        utc_after = max(utc0, utc1)
        actual_utc = _first_valid_after_gap(utc_before, utc_after, tz)
        actual_local = actual_utc.astimezone(tz)
        return actual_local.strftime('%H:%M'), actual_utc, 'shifted_forward'

    if utc0 != utc1:
        return time_str, utc0, 'ambiguous_first_occurrence'

    return time_str, utc0, 'none'


def expand_courses_schedule(
    courses,
    tz_name: str,
    start_date: date,
    end_date: date,
) -> list[ScheduledDose]:
    """Expand ``courses`` into chronologically sorted doses over ``[start_date, end_date]``."""
    if end_date < start_date:
        raise ValueError('End date cannot be before start date.')
    if (end_date - start_date).days + 1 > MAX_SCHEDULE_DAYS:
        raise ValueError(f'Date range cannot exceed {MAX_SCHEDULE_DAYS} days.')

    tz = ZoneInfo(tz_name)
    doses: list[ScheduledDose] = []

    for course in courses:
        effective_start = max(start_date, course.start_date)
        effective_end = (
            min(end_date, course.end_date)
            if course.end_date is not None
            else end_date
        )
        if effective_start > effective_end:
            continue

        day = effective_start
        while day <= effective_end:
            for time_str in course.times_of_day:
                local_time, scheduled_at_utc, dst_adjustment = resolve_local_dose_time(
                    day,
                    time_str,
                    tz,
                )
                doses.append(
                    ScheduledDose(
                        course_id=course.id,
                        medicine_name=course.medicine_name,
                        dose_amount=course.dose_amount,
                        notes=course.notes,
                        local_date=day,
                        scheduled_time=time_str,
                        local_time=local_time,
                        scheduled_at_utc=scheduled_at_utc,
                        dst_adjustment=dst_adjustment,
                    )
                )
            day += timedelta(days=1)

    doses.sort(
        key=lambda dose: (
            dose.scheduled_at_utc,
            dose.medicine_name.lower(),
            str(dose.course_id),
        )
    )
    return doses
