import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from unittest.mock import patch

from budilnik import clock as clock_module
from budilnik.cli import App, format_wait
from budilnik.storage import JsonStorage
from tests.test_clock import FakePlayer

MORNING = datetime(2026, 12, 14, 7, 30)  # понедельник


class CliTestCase(unittest.TestCase):
    """Прогоняет приложение так, как будто ответы вводит пользователь."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.storage = JsonStorage(os.path.join(folder.name, "alarms.json"))
        self.app = App(self.storage)
        self.app.clock.player = self.player = FakePlayer()
        # Поток проверки времени в этих тестах не нужен: время задаётся вручную
        self.app.clock.start = lambda: None
        self.app.clock.finish = lambda: None

    def run_app(self, *answers):
        """Ввести ответы по порядку. Вместо ответа можно передать действие."""
        queue = [*answers]

        def answer(prompt):
            while queue and callable(queue[0]):
                queue.pop(0)()
            if not queue:
                raise EOFError
            return queue.pop(0)

        output = io.StringIO()
        with patch("builtins.input", answer), redirect_stdout(output):
            self.app.run()
        return output.getvalue()

    def choice(self, title):
        """Номер пункта меню по его названию."""
        return str([name for name, _ in self.app.menu].index(title) + 1)


class BasicActionsTest(CliTestCase):
    def test_add_alarm(self):
        self.run_app(self.choice("Добавить будильник"), "7:30", "", "", "", "")
        alarm = self.app.clock.alarms[0]
        self.assertEqual((alarm.time, alarm.message), ("07:30", "Время вставать!"))

    def test_wrong_time_is_asked_again(self):
        output = self.run_app(
            self.choice("Добавить будильник"),
            "25:00", "утро", "08:00", "будни", "Пора", "2", "0", "10",
        )
        self.assertIn("Часы должны быть от 00 до 23", output)
        self.assertIn("в формате ЧЧ:ММ", output)
        self.assertIn("Введите число минут от 1 до 60", output)
        alarm = self.app.clock.alarms[0]
        self.assertEqual((alarm.time, alarm.days), ("08:00", {0, 1, 2, 3, 4}))
        self.assertEqual((alarm.message, alarm.sound, alarm.repeat), ("Пора", "bell.wav", 10))

    def test_toggle_and_delete(self):
        self.run_app(self.choice("Добавить будильник"), "07:30", "", "", "", "")
        self.run_app(self.choice("Включить или выключить"), "1")
        self.assertFalse(self.app.clock.alarms[0].enabled)
        self.run_app(self.choice("Удалить будильник"), "1")
        self.assertEqual(self.app.clock.alarms, [])

    def test_empty_answer_cancels_action(self):
        self.assertIn("отменено", self.run_app(self.choice("Добавить будильник"), ""))
        self.assertEqual(self.app.clock.alarms, [])

    def test_wrong_menu_item(self):
        output = self.run_app("9", "abc", self.choice("Удалить будильник"))
        self.assertEqual(output.count("Введите номер от 1"), 2)
        self.assertIn("Будильников пока нет", output)

    def test_exit(self):
        self.assertIn("До встречи", self.run_app("0"))

    def test_stop_works_inside_any_question(self):
        add = self.choice("Добавить будильник")
        output = self.run_app(
            add, "07:30", "", "", "", "",
            add, lambda: self.app.clock.check(MORNING), "стоп", "09:00", "", "", "", "",
        )
        self.assertIn("Время вставать!", output)
        self.assertIn("Будильник выключен", output)
        self.assertFalse(self.app.clock.is_active)
        self.assertEqual([alarm.time for alarm in self.app.clock.alarms], ["07:30", "09:00"])


class RepeatTest(CliTestCase):
    def test_snooze_and_list(self):
        show = self.choice("Список будильников")
        with patch("budilnik.cli.current_time", return_value=MORNING):
            output = self.run_app(
                self.choice("Добавить будильник"), "07:30", "", "", "", "10",
                lambda: self.app.clock.check(MORNING), show, "позже", show, "стоп", show,
            )
        self.assertIn("отложить на 10 мин", output)
        self.assertIn("один раз  звонит", output)
        self.assertIn("Следующий сигнал в 07:40", output)
        self.assertIn("сработает через 10 мин", output)
        self.assertIn("повтор: каждые 10 мин", output)
        self.assertIn("один раз  выключен", output)


class SavingTest(CliTestCase):
    def test_alarms_survive_restart(self):
        self.run_app(self.choice("Добавить будильник"), "07:30", "пн", "Пора", "1", "5")
        alarm = self.storage.load()[0]
        self.assertEqual(
            (alarm.time, alarm.days, alarm.message, alarm.sound, alarm.repeat, alarm.enabled),
            ("07:30", {0}, "Пора", "beep.wav", 5, True),
        )

    def test_fired_alarm_is_saved_as_disabled(self):
        self.run_app(
            self.choice("Добавить будильник"), "07:30", "", "", "", "",
            lambda: self.app.clock.check(MORNING), "стоп",
        )
        self.assertFalse(self.storage.load()[0].enabled)

    def test_broken_file_is_kept(self):
        for text in ("{", "{}x", "[{}]", "[1]", '[{"time": "99:99"}]'):
            with self.subTest(text=text):
                with open(self.storage.path, "w", encoding="utf-8") as file:
                    file.write(text)
                self.assertIn("повреждён", self.run_app())
                self.assertTrue(os.path.exists(f"{self.storage.path}.broken"))

    def test_saving_error_is_shown(self):
        self.storage.path = os.path.join("нет", "такой", "папки.json")
        output = self.run_app(self.choice("Добавить будильник"), "07:30", "", "", "", "")
        self.assertIn("Не удалось записать", output)
        self.assertEqual(len(self.app.clock.alarms), 1)


class SoundTest(CliTestCase):
    def test_list_shows_sound(self):
        self.run_app(self.choice("Добавить будильник"), "07:30", "", "", "3", "")
        self.assertIn("звук: Мелодия", self.run_app(self.choice("Список будильников")))
        self.app.clock.alarms[0].sound = "lost.wav"
        self.app.clock.save(self.app.clock.alarms)
        self.assertIn("файл не найден", self.run_app(self.choice("Список будильников")))

    def test_preview(self):
        with patch("budilnik.cli.PREVIEW_SECONDS", 0):
            self.run_app(self.choice("Прослушать звуки"), "1")
        self.assertEqual(self.player.log, ["play beep.wav", "stop"])


class FormatWaitTest(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_wait(timedelta(days=1, hours=2, minutes=5)), "1 д 2 ч 5 мин")
        self.assertEqual(format_wait(timedelta(seconds=30)), "1 мин")
        self.assertEqual(format_wait(timedelta(0)), "0 мин")


class RealThreadTest(unittest.TestCase):
    def test_start_and_exit(self):
        with patch.object(clock_module, "CHECK_INTERVAL", 0.01), patch(
            "builtins.input", side_effect=KeyboardInterrupt
        ), redirect_stdout(io.StringIO()) as output:
            App(JsonStorage("нет такого файла.json")).run()
        self.assertIn("Будильник остановлен", output.getvalue())


if __name__ == "__main__":
    unittest.main()
