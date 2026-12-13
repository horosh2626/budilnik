"""Консольное меню будильника."""

from .alarm import DEFAULT_MESSAGE, Alarm
from .clock import AlarmClock, current_time
from .validation import InputError, parse_time


class Cancelled(Exception):
    """Пользователь оставил обязательное поле пустым и вернулся в меню."""


def parse_number(limit):
    """Проверка номера пункта: целое число от 1 до limit."""

    def parse(text):
        if not text.isdecimal() or not 1 <= int(text) <= limit:
            raise InputError(f"Введите номер от 1 до {limit}.")
        return int(text)

    return parse


class App:
    def __init__(self):
        self.clock = AlarmClock()
        self.menu = [
            ("Список будильников", self.show_alarms),
            ("Добавить будильник", self.add_alarm),
            ("Включить или выключить", self.toggle_alarm),
            ("Удалить будильник", self.delete_alarm),
        ]

    def run(self):
        print("=== БУДИЛЬНИК ===")
        print("Пустой ввод в обязательном поле возвращает в меню.")
        self.clock.start()
        try:
            while True:
                self.print_menu()
                choice = self.read_line("Выберите пункт: ")
                if choice == "0":
                    break
                if choice:
                    self.run_action(choice)
        except (EOFError, KeyboardInterrupt):
            print()
        finally:
            self.clock.finish()
        print("Будильник остановлен. До встречи!")

    def print_menu(self):
        print(f"\nСейчас {current_time():%H:%M}")
        for number, (title, _) in enumerate(self.menu, start=1):
            print(f"{number}. {title}")
        print("0. Выход")

    def run_action(self, choice):
        try:
            number = parse_number(len(self.menu))(choice)
            print()
            self.menu[number - 1][1]()
        except Cancelled:
            print("Действие отменено.")
        except InputError as error:
            print(error)

    # Ввод

    def read_line(self, prompt):
        """Прочитать ответ. Команда звонящему будильнику работает в любом вопросе."""
        while True:
            text = input(prompt).strip()
            if not (self.clock.ringing and text.lower() == "стоп"):
                return text
            self.clock.stop_ringing()
            print("Будильник выключен.")

    def ask(self, prompt, parse=str, default=None):
        """Спрашивать, пока не введут правильное значение.

        Пустой ввод даёт default, а если его нет, отменяет действие.
        """
        while True:
            text = self.read_line(prompt)
            if not text:
                if default is None:
                    raise Cancelled
                return default
            try:
                return parse(text)
            except InputError as error:
                print(f"  {error}")

    def choose_alarm(self):
        if not self.clock.alarms:
            raise InputError("Будильников пока нет.")
        self.show_alarms()
        number = self.ask("Номер будильника: ", parse_number(len(self.clock.alarms)))
        return self.clock.alarms[number - 1]

    # Действия меню

    def show_alarms(self):
        if not self.clock.alarms:
            print("Будильников пока нет.")
        for number, alarm in enumerate(self.clock.alarms, start=1):
            state = "включён" if alarm.enabled else "выключен"
            print(f"{number}. {alarm.time}  {state}  «{alarm.message}»")

    def add_alarm(self):
        alarm_time = self.ask("Время ЧЧ:ММ: ", parse_time)
        message = self.ask(f"Сообщение (Enter - «{DEFAULT_MESSAGE}»): ", default=DEFAULT_MESSAGE)
        self.clock.add(Alarm(alarm_time, message))
        print(f"Будильник на {alarm_time} установлен.")

    def toggle_alarm(self):
        alarm = self.choose_alarm()
        self.clock.toggle(alarm)
        print(f"Будильник на {alarm.time} {'включён' if alarm.enabled else 'выключен'}.")

    def delete_alarm(self):
        alarm = self.choose_alarm()
        self.clock.remove(alarm)
        print(f"Будильник на {alarm.time} удалён.")
