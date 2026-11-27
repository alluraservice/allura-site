"""
Philippine time (Asia/Manila, UTC+8) for everything people read. UAT D-15.

Rule: the database stores every time in UTC (database/dbconnect.py sets each connection's time zone to
UTC, so NOW() and DEFAULT NOW() write UTC). Times are converted to Philippine time only when shown:
admin pages, the Dashboard's "today", date filters, quotations and inquiry records, CSV exports, emails.

    to_ph(value)   stored time (UTC) -> Philippine time, for display
    now_ph()       the current Philippine time
    today_ph()     today's date in the Philippines
    ph_to_utc(dt)  a Philippine wall-clock time -> UTC, for comparing with stored times in SQL
    sql_ph(col)    SQL expression: a stored column as Philippine time (e.g. to group by PH day)
    SQL_PH_TODAY_START, SQL_PH_YEAR_START   SQL: start of today / this year in PH, as UTC
All returned datetimes are "naive" (no tzinfo attached), like the values the database returns.
"""
from datetime import datetime, timezone

from zoneinfo import ZoneInfo

PH = ZoneInfo('Asia/Manila')
PH_LABEL = "PH time"


def now_ph():
    return datetime.now(PH).replace(tzinfo=None)


def today_ph():
    return now_ph().date()


def to_ph(value):
    """A stored time (naive = UTC, or timezone-aware) as Philippine time. Dates and other values pass through."""
    if isinstance(value, str) and value:
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(PH).replace(tzinfo=None)
    return value


def ph_to_utc(value):
    """A naive Philippine wall-clock time as naive UTC (to compare with stored times)."""
    if value is None:
        return None
    return value.replace(tzinfo=PH).astimezone(timezone.utc).replace(tzinfo=None)


def sql_ph(col):
    return f"(({col}) AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Manila')"


SQL_PH_TODAY_START = "(date_trunc('day', NOW() AT TIME ZONE 'Asia/Manila') AT TIME ZONE 'Asia/Manila' AT TIME ZONE 'UTC')"
SQL_PH_YEAR_START = "(date_trunc('year', NOW() AT TIME ZONE 'Asia/Manila') AT TIME ZONE 'Asia/Manila' AT TIME ZONE 'UTC')"
