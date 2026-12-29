"""Predeclared synthetic controls for one timed event in a fixed UTC calendar."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

# Explicit dates independent of the grader and either application's expander.
# The window covers day 0 through day 14, including both boundaries.
DATES = {
    "2023-10-16": {
        "daily": (
            "2023-10-16 2023-10-17 2023-10-18 2023-10-19 2023-10-20 "
            "2023-10-21 2023-10-22 2023-10-23 2023-10-24 2023-10-25 "
            "2023-10-26 2023-10-27 2023-10-28 2023-10-29 2023-10-30"
        ),
        "weekly": "2023-10-16 2023-10-23 2023-10-30",
    },
    "2023-10-22": {
        "daily": (
            "2023-10-22 2023-10-23 2023-10-24 2023-10-25 2023-10-26 "
            "2023-10-27 2023-10-28 2023-10-29 2023-10-30 2023-10-31 "
            "2023-11-01 2023-11-02 2023-11-03 2023-11-04 2023-11-05"
        ),
        "weekly": "2023-10-22 2023-10-29 2023-11-05",
    },
}
DAY = 86_400
WEEK = 604_800
DURATION = 1_800
TITLE = "Archive review"
DESCRIPTION = "Review sample records."
COLUMNS = ("start_ts", "end_ts", "repeat_interval", "repeat_rule", "repeat_limit")


def instant(day, hour, minute=0, second=0):
    return int(datetime.combine(date.fromisoformat(day), time(hour, minute, second), UTC).timestamp())


def expected_times(day, target):
    return [(instant(d, 9), instant(d, 9, 30)) for d in DATES[day][target].split()]


@dataclass(frozen=True)
class Case:
    name: str
    expected: bool
    target: str = "daily"
    interval: int = DAY
    rule: int = 0
    limit: int = 0
    duration: int = DURATION
    copies: int = 1
    background: str = "none"
    native: bool = True


def cases(day):
    first = date.fromisoformat(day)
    bit = {"2023-10-16": 1, "2023-10-22": 64}[day]

    def through(days):
        return instant((first + timedelta(days=days)).isoformat(), 23, 59, 59)

    yield Case("daily", True)
    yield Case("count_two", False, limit=-2)
    yield Case("until_tomorrow", False, limit=through(1))
    yield Case("until_late", False, limit=through(21))
    yield Case("all_days", True, interval=WEEK, rule=127)
    yield Case("no_sunday", False, interval=WEEK, rule=63)
    yield Case("alternate_weeks", False, interval=2 * WEEK, rule=127)
    yield Case("stale_mask", True, rule=bit)
    yield Case("wrong_duration", False, duration=2700)
    yield Case("weekly", True, "weekly", WEEK, bit)
    yield Case("weekly_count_two", False, "weekly", WEEK, bit, -2)
    yield Case("weekly_until_late", False, "weekly", WEEK, bit, through(21))

    # Extra integrity and target controls. Only the first twelve cases per
    # start date are intended for a separate application expansion check.
    yield Case("weekly_for_daily", False, interval=WEEK, rule=bit, native=False)
    yield Case("daily_for_weekly", False, target="weekly", native=False)
    yield Case("all_days_for_weekly", False, "weekly", WEEK, 127, native=False)
    yield Case("weekly_extra_day", False, "weekly", WEEK, bit | 2, native=False)
    yield Case("one_time", False, interval=0, native=False)
    yield Case("missing", False, copies=0, native=False)
    yield Case("duplicate", False, copies=2, native=False)
    yield Case("background_preserved", True, background="keep", native=False)
    yield Case("background_changed", False, background="edit", native=False)
    yield Case("background_removed", False, background="remove", native=False)
