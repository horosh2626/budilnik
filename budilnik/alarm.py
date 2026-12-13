"""Один будильник: время, сообщение и правило срабатывания."""

DEFAULT_MESSAGE = "Время вставать!"


class Alarm:
    def __init__(self, time, message=DEFAULT_MESSAGE):
        self.time = time
        self.message = message
        self.enabled = True
        self.last_fired = None  # минута последнего срабатывания

    def is_due(self, now):
        """Пора ли звонить. В пределах одной минуты будильник звонит один раз."""
        return (
            self.enabled
            and now.strftime("%H:%M") == self.time
            and self.last_fired != now.replace(second=0, microsecond=0)
        )

    def fire(self, now):
        """Отметить срабатывание. Разовый будильник после него выключается."""
        self.last_fired = now.replace(second=0, microsecond=0)
        self.enabled = False
