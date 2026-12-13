"""Один будильник: время, дни, сообщение, звук и правило срабатывания."""

from datetime import datetime, time, timedelta

from .validation import parse_time

DEFAULT_MESSAGE = "Время вставать!"


class Alarm:
    """Будильник пользователя.

    days: номера дней недели (0 = понедельник), пустое множество означает «один раз».
    sound: имя файла из папки sounds, None означает «только сообщение».
    repeat: через сколько минут повторять сигнал, 0 означает «без повтора».
    """

    def __init__(self, time, message=DEFAULT_MESSAGE, days=(), sound=None, repeat=0):
        self.time = time
        self.message = message
        self.days = set(days)
        self.sound = sound
        self.repeat = repeat
        self.enabled = True
        self.last_fired = None  # минута последнего срабатывания

    def is_due(self, now):
        """Пора ли звонить. В пределах одной минуты будильник звонит один раз."""
        return (
            self.enabled
            and now.strftime("%H:%M") == self.time
            and (not self.days or now.weekday() in self.days)
            and self.last_fired != now.replace(second=0, microsecond=0)
        )

    def fire(self, now):
        """Отметить срабатывание. Разовый будильник после него выключается."""
        self.last_fired = now.replace(second=0, microsecond=0)
        if not self.days:
            self.enabled = False

    def next_time(self, now):
        """Когда будильник сработает в следующий раз. None, если он выключен."""
        if not self.enabled:
            return None
        if self.is_due(now):
            return now
        start = datetime.combine(now.date(), time.fromisoformat(self.time))
        moments = (start + timedelta(days=shift) for shift in range(8))
        return next(
            moment
            for moment in moments
            if moment > now and (not self.days or moment.weekday() in self.days)
        )

    def to_dict(self):
        """Подготовить будильник к записи в JSON."""
        return {
            "time": self.time,
            "message": self.message,
            "days": sorted(self.days),
            "sound": self.sound,
            "repeat": self.repeat,
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data):
        """Восстановить будильник из словаря, прочитанного из JSON."""
        alarm = cls(
            parse_time(data["time"]), data["message"], data["days"], data["sound"], data["repeat"]
        )
        alarm.enabled = data["enabled"]
        return alarm
