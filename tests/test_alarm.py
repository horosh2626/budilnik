import unittest
from datetime import datetime

from budilnik.alarm import Alarm

MORNING = datetime(2026, 12, 14, 7, 30, 15)  # понедельник


class AlarmTest(unittest.TestCase):
    def test_due_only_in_its_minute(self):
        alarm = Alarm("07:30")
        self.assertFalse(alarm.is_due(MORNING.replace(minute=29, second=59)))
        self.assertTrue(alarm.is_due(MORNING))
        self.assertFalse(alarm.is_due(MORNING.replace(minute=31, second=0)))

    def test_single_alarm_fires_once(self):
        alarm = Alarm("07:30")
        alarm.fire(MORNING)
        self.assertFalse(alarm.enabled)
        self.assertFalse(alarm.is_due(MORNING.replace(second=40)))

    def test_disabled_alarm_is_silent(self):
        alarm = Alarm("07:30")
        alarm.enabled = False
        self.assertFalse(alarm.is_due(MORNING))


if __name__ == "__main__":
    unittest.main()
