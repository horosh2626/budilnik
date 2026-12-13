import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from budilnik import clock as clock_module
from budilnik.alarm import Alarm
from budilnik.clock import AlarmClock

MORNING = datetime(2026, 12, 14, 7, 30)  # понедельник


class ClockTestCase(unittest.TestCase):
    def setUp(self):
        self.messages = []
        self.clock = AlarmClock(show=self.messages.append)

    def add(self, *args, **kwargs):
        alarm = Alarm(*args, **kwargs)
        self.clock.add(alarm)
        return alarm


class CheckTest(ClockTestCase):
    def test_alarm_rings_in_time(self):
        alarm = self.add("07:30")
        self.clock.check(MORNING - timedelta(seconds=1))
        self.assertEqual(self.messages, [])
        self.clock.check(MORNING)
        self.assertEqual(self.clock.ringing, [alarm])
        self.assertIn("Время вставать!", self.messages[0])

    def test_message_is_shown_once(self):
        self.add("07:30")
        for second in range(60):
            self.clock.check(MORNING + timedelta(seconds=second))
        self.assertEqual(len(self.messages), 1)

    def test_several_alarms(self):
        first, second = self.add("07:30", "Подъём"), self.add("07:30", "Зарядка")
        third = self.add("07:31", "Завтрак")
        self.clock.check(MORNING)
        self.assertEqual(self.clock.ringing, [first, second])
        self.clock.check(MORNING + timedelta(minutes=1))
        self.assertEqual(self.clock.ringing, [first, second, third])

    def test_stop(self):
        self.add("07:30")
        self.clock.check(MORNING)
        self.clock.stop_ringing()
        self.clock.check(MORNING + timedelta(seconds=10))
        self.assertEqual(self.clock.ringing, [])

    def test_removed_and_disabled_alarms_are_silent(self):
        first, second = self.add("07:30"), self.add("07:30")
        self.clock.check(MORNING)
        self.clock.remove(first)
        self.clock.toggle(second)  # разовый уже выключился, теперь снова включён
        self.clock.toggle(second)
        self.assertEqual(self.clock.ringing, [])


class ThreadTest(ClockTestCase):
    def test_loop_checks_time_by_itself(self):
        alarm = self.add("07:30")
        with patch.object(clock_module, "current_time", return_value=MORNING), patch.object(
            clock_module, "CHECK_INTERVAL", 0.01
        ):
            self.clock.start()
            deadline = time.time() + 2
            while not self.messages and time.time() < deadline:
                time.sleep(0.01)
            self.assertEqual(self.clock.ringing, [alarm])
            self.clock.finish()
        self.assertEqual(self.clock.ringing, [])


if __name__ == "__main__":
    unittest.main()
