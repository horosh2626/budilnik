import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from budilnik import clock as clock_module
from budilnik.alarm import Alarm
from budilnik.clock import AlarmClock

MORNING = datetime(2026, 12, 14, 7, 30)  # понедельник


class FakePlayer:
    """Вместо звука записывает, что его просили сделать."""

    formats = (".wav",)

    def __init__(self):
        self.log = []

    def play(self, path):
        self.log.append(f"play {path.name}")

    def keep_playing(self):
        self.log.append("keep")

    def stop(self):
        self.log.append("stop")


class ClockTestCase(unittest.TestCase):
    def setUp(self):
        self.messages = []
        self.player = FakePlayer()
        self.clock = AlarmClock(show=self.messages.append, player=self.player)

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
        self.assertEqual(list(self.clock.ringing), [alarm])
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
        self.assertEqual(list(self.clock.ringing), [first, second])
        self.clock.check(MORNING + timedelta(minutes=1))
        self.assertEqual(list(self.clock.ringing), [first, second, third])

    def test_stop(self):
        self.add("07:30")
        self.clock.check(MORNING)
        self.clock.stop_ringing()
        self.clock.check(MORNING + timedelta(seconds=10))
        self.assertEqual(list(self.clock.ringing), [])

    def test_removed_and_disabled_alarms_are_silent(self):
        first, second = self.add("07:30"), self.add("07:30")
        self.clock.check(MORNING)
        self.clock.remove(first)
        self.clock.toggle(second)  # разовый уже выключился, теперь снова включён
        self.clock.toggle(second)
        self.assertEqual(list(self.clock.ringing), [])


class RepeatTest(ClockTestCase):
    def check_at(self, minutes, seconds=0):
        self.clock.check(MORNING + timedelta(minutes=minutes, seconds=seconds))

    def test_rings_again_until_stopped(self):
        alarm = self.add("07:30", repeat=5, sound="bell.wav")
        ringing = []
        for minute in range(12):
            self.check_at(minute)
            ringing.append(alarm in self.clock.ringing)
        self.assertEqual([i for i, value in enumerate(ringing) if value], [0, 5, 10])
        self.clock.stop_ringing()
        self.check_at(15)
        self.assertFalse(self.clock.is_active)
        self.assertEqual(self.player.log.count("play bell.wav"), 3)

    def test_without_repeat_rings_until_stopped(self):
        alarm = self.add("07:30")
        for minute in range(10):
            self.check_at(minute)
        self.assertEqual(list(self.clock.ringing), [alarm])

    def test_snooze(self):
        default, own = self.add("07:30", sound="bell.wav"), self.add("07:30", repeat=3)
        self.check_at(0)
        self.clock.snooze(MORNING + timedelta(seconds=20))
        self.assertEqual((list(self.clock.ringing), self.player.log[-1]), ([], "stop"))
        self.check_at(3, 20)
        self.assertEqual(list(self.clock.ringing), [own])
        self.check_at(5, 20)
        self.assertIn(default, self.clock.ringing)

    def test_stop_cancels_waiting_repeat(self):
        self.add("07:30", repeat=5)
        self.check_at(0)
        self.check_at(1)
        self.assertTrue(self.clock.waiting)
        self.clock.stop_ringing()
        self.check_at(5)
        self.assertFalse(self.clock.is_active)

    def test_removed_alarm_does_not_repeat(self):
        alarm = self.add("07:30", repeat=5)
        self.check_at(0)
        self.check_at(1)
        self.clock.remove(alarm)
        self.check_at(5)
        self.assertFalse(self.clock.is_active)


class SoundTest(ClockTestCase):
    def test_sound_plays_until_stopped(self):
        self.add("07:30", sound="bell.wav")
        for second in range(3):
            self.clock.check(MORNING + timedelta(seconds=second))
        self.clock.stop_ringing()
        self.clock.check(MORNING + timedelta(seconds=3))
        self.assertEqual(self.player.log, ["play bell.wav", "keep", "keep", "stop"])

    def test_message_without_sound(self):
        self.add("07:30")
        self.clock.check(MORNING)
        self.assertEqual(self.player.log, [])

    def test_next_sound_starts_after_removal(self):
        first = self.add("07:30", sound="bell.wav")
        self.add("07:30", sound="beep.wav")
        self.clock.check(MORNING)
        self.clock.remove(first)
        self.assertEqual(self.player.log, ["play bell.wav", "play beep.wav"])

    def test_preview_returns_sound_of_ringing_alarm(self):
        self.add("07:30", sound="bell.wav")
        self.clock.check(MORNING)
        self.clock.preview("beep.wav", 0)
        self.assertEqual(
            self.player.log, ["play bell.wav", "play beep.wav", "stop", "play bell.wav"]
        )

    def test_sound_error_does_not_stop_clock(self):
        self.player.play = Mock(side_effect=OSError("нет файла"))
        self.add("07:30", sound="lost.wav")
        self.clock.check(MORNING)
        self.assertIn("Не удалось проиграть звук lost.wav: нет файла", self.messages)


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
            self.assertEqual(list(self.clock.ringing), [alarm])
            self.clock.finish()
        self.assertEqual(list(self.clock.ringing), [])


if __name__ == "__main__":
    unittest.main()
