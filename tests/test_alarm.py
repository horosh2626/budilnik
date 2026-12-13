import unittest
from datetime import datetime, timedelta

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

    def test_weekday_alarm_repeats_every_week(self):
        alarm = Alarm("07:30", days={0, 2})
        fired = []
        for shift in range(8):
            now = MORNING + timedelta(days=shift)
            if alarm.is_due(now):
                alarm.fire(now)
                fired.append(shift)
        self.assertEqual(fired, [0, 2, 7])

    def test_next_time(self):
        seven = MORNING.replace(second=0)
        self.assertEqual(Alarm("08:00").next_time(MORNING), seven.replace(hour=8, minute=0))
        self.assertEqual(
            Alarm("07:00").next_time(MORNING), seven.replace(minute=0) + timedelta(days=1)
        )
        self.assertEqual(Alarm("07:30").next_time(MORNING), MORNING)
        sunday = Alarm("09:00", days={6})
        self.assertEqual(sunday.next_time(MORNING), datetime(2026, 12, 20, 9, 0))
        monday = Alarm("07:30", days={0})
        monday.fire(MORNING)
        self.assertEqual(monday.next_time(MORNING), seven + timedelta(days=7))
        sunday.enabled = False
        self.assertIsNone(sunday.next_time(MORNING))


if __name__ == "__main__":
    unittest.main()
