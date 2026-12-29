"""Regression tests for an AndroidWorld checkout with repeat-limit.patch applied."""

import dataclasses
import unittest
from datetime import UTC, datetime
from unittest import mock

from android_world.task_evals.single.calendar import calendar
from android_world.task_evals.utils.sqlite_schema_utils import CalendarEvent


class RepeatLimitTest(unittest.TestCase):

  def setUp(self):
    super().setUp()
    start = int(datetime(2023, 10, 16, 9, tzinfo=UTC).timestamp())
    self.daily = CalendarEvent(
        start_ts=start,
        end_ts=start + 1800,
        title="Archive review",
        description="Review sample records.",
        repeat_interval=86400,
    )
    self.weekly = dataclasses.replace(
        self.daily, repeat_interval=604800, repeat_rule=1
    )
    self.until = int(datetime(2023, 11, 6, 23, 59, 59, tzinfo=UTC).timestamp())

  def score(self, target, actual, *, before=(), extras=()):
    task = calendar.SimpleCalendarAddRepeatingEvent({"row_objects": [target]})
    task.before = list(before)
    after = [*before, dataclasses.replace(actual, id=42), *extras]
    with mock.patch.object(task, "list_rows", return_value=after):
      return task.is_successful(mock.Mock())

  def test_open_daily_and_weekly(self):
    for event in (self.daily, self.weekly):
      self.assertEqual(self.score(event, event), 1.0)

  def test_count_limit(self):
    for event in (self.daily, self.weekly):
      with self.subTest(interval=event.repeat_interval):
        actual = dataclasses.replace(event, repeat_limit=-2)
        self.assertEqual(self.score(event, actual), 0.0)

  def test_end_date(self):
    for event in (self.daily, self.weekly):
      with self.subTest(interval=event.repeat_interval):
        actual = dataclasses.replace(event, repeat_limit=self.until)
        self.assertEqual(self.score(event, actual), 0.0)

  def test_unrelated_finite_event(self):
    other = dataclasses.replace(self.daily, title="Private lesson", repeat_limit=-3, id=1)
    self.assertEqual(self.score(self.daily, self.daily, before=[other]), 1.0)

  def test_wrong_interval(self):
    self.assertEqual(self.score(self.daily, self.weekly), 0.0)

  def test_duplicate(self):
    other = dataclasses.replace(self.daily, id=43)
    self.assertEqual(self.score(self.daily, self.daily, extras=[other]), 0.0)


if __name__ == "__main__":
  unittest.main()
