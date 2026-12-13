"""Консольное меню будильника."""

from .alarm import DEFAULT_MESSAGE, Alarm
from .clock import AlarmClock, current_time
from .sound import available_sounds
from .storage import BrokenFileError, StorageError
from .validation import InputError, format_days, parse_days, parse_repeat, parse_time


# Сколько секунд звучит звук при прослушивании
PREVIEW_SECONDS = 3


class Cancelled(Exception):
    """Пользователь оставил обязательное поле пустым и вернулся в меню."""


def parse_number(limit, lowest=1):
    """Проверка номера пункта: целое число от lowest до limit."""

    def parse(text):
        if not text.isdecimal() or not lowest <= int(text) <= limit:
            raise InputError(f"Введите номер от {lowest} до {limit}.")
        return int(text)

    return parse


def format_wait(delta):
    """Сколько осталось ждать: «2 д 3 ч 15 мин»."""
    minutes = -(-int(delta.total_seconds()) // 60)
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    parts = [(days, "д"), (hours, "ч"), (minutes, "мин")]
    return " ".join(f"{value} {unit}" for value, unit in parts if value) or "0 мин"


class App:
    def __init__(self, storage):
        self.storage = storage
        self.clock = AlarmClock(save=self.save)
        self.menu = [
            ("Список будильников", self.show_alarms),
            ("Добавить будильник", self.add_alarm),
            ("Включить или выключить", self.toggle_alarm),
            ("Удалить будильник", self.delete_alarm),
            ("Прослушать звуки", self.preview_sound),
        ]

    def run(self):
        print("=== БУДИЛЬНИК ===")
        print("Пустой ввод в обязательном поле возвращает в меню.")
        self.load()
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

    def load(self):
        try:
            self.clock.alarms = self.storage.load()
        except BrokenFileError as error:
            print(f"{error}. Копия сохранена в {self.storage.set_aside()}, начинаем заново.")

    def save(self, alarms):
        """Сохранить список. Ошибка записи не должна мешать будильнику звонить."""
        try:
            self.storage.save(alarms)
        except StorageError as error:
            print(error)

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
        """Прочитать ответ. Команды звонящему будильнику работают в любом вопросе."""
        while True:
            text = input(prompt).strip()
            if self.clock.is_active and text.lower() == "стоп":
                self.clock.stop_ringing()
                print("Будильник выключен.")
            elif self.clock.ringing and text.lower() == "позже":
                self.clock.snooze(current_time())
            else:
                return text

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

    def ask_sound(self):
        """Выбор между сообщением и звуком. Возвращает имя файла или None."""
        sounds = available_sounds(self.clock.player.formats)
        print("0. Только сообщение")
        for number, title in enumerate(sounds.values(), start=1):
            print(f"{number}. {title}")
        number = self.ask(
            "Сигнал (Enter - только сообщение): ", parse_number(len(sounds), lowest=0), default=0
        )
        return list(sounds)[number - 1] if number else None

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
        now = current_time()
        for number, alarm in enumerate(self.clock.alarms, start=1):
            moment = self.clock.waiting.get(alarm) or alarm.next_time(now)
            if alarm in self.clock.ringing:
                state = "звонит"
            elif moment:
                state = f"сработает через {format_wait(moment - now)}"
            else:
                state = "выключен"
            print(f"{number}. {alarm.time}  {format_days(alarm.days)}  {state}")
            print(
                f"   сообщение: «{alarm.message}», звук: {self.sound_title(alarm.sound)}, "
                f"повтор: {f'каждые {alarm.repeat} мин' if alarm.repeat else 'нет'}"
            )

    def add_alarm(self):
        alarm_time = self.ask("Время ЧЧ:ММ: ", parse_time)
        print("Дни недели: пн ср пт, пн-пт, будни, выходные, ежедневно.")
        days = self.ask("Дни (Enter - один раз): ", parse_days, default=set())
        message = self.ask(f"Сообщение (Enter - «{DEFAULT_MESSAGE}»): ", default=DEFAULT_MESSAGE)
        sound = self.ask_sound()
        repeat = self.ask("Повторять через сколько минут (Enter - без повтора): ", parse_repeat, 0)
        self.clock.add(Alarm(alarm_time, message, days, sound, repeat))
        print(f"Будильник на {alarm_time} установлен ({format_days(days)}).")

    def toggle_alarm(self):
        alarm = self.choose_alarm()
        self.clock.toggle(alarm)
        print(f"Будильник на {alarm.time} {'включён' if alarm.enabled else 'выключен'}.")

    def delete_alarm(self):
        alarm = self.choose_alarm()
        self.clock.remove(alarm)
        print(f"Будильник на {alarm.time} удалён.")

    def preview_sound(self):
        sound = self.ask_sound()
        if sound:
            self.clock.preview(sound, PREVIEW_SECONDS)

    def sound_title(self, sound):
        if sound is None:
            return "нет"
        return available_sounds(self.clock.player.formats).get(sound, f"{sound} (файл не найден)")
