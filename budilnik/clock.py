"""Часы: постоянно сверяют текущее время с будильниками."""

import threading
import time
from datetime import datetime

# Пауза между проверками в секундах: минута не пропускается, процессор свободен
CHECK_INTERVAL = 0.5


def current_time():
    return datetime.fromtimestamp(time.time())


class AlarmClock:
    """Список будильников и цикл проверки времени.

    Цикл работает в отдельном потоке, поэтому будильники срабатывают,
    даже когда пользователь находится в меню или заполняет ответы.
    """

    def __init__(self, alarms=None, show=print):
        self.alarms = list(alarms or [])
        self.ringing = []  # будильники, которые звонят прямо сейчас
        self.show = show
        self.lock = threading.RLock()
        self._finished = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def finish(self):
        """Остановить цикл проверки и дождаться его завершения."""
        self._finished.set()
        self._thread.join()
        self.stop_ringing()

    def _run(self):
        while not self._finished.is_set():
            self.check(current_time())
            time.sleep(CHECK_INTERVAL)

    def check(self, now):
        """Сравнить время со всеми будильниками и запустить подошедшие."""
        with self.lock:
            for alarm in self.alarms:
                if alarm.is_due(now):
                    alarm.fire(now)
                    self._ring(alarm, now)

    def add(self, alarm):
        with self.lock:
            self.alarms.append(alarm)

    def remove(self, alarm):
        with self.lock:
            self.alarms.remove(alarm)
            self._silence(alarm)

    def toggle(self, alarm):
        """Включить выключенный будильник или выключить включённый."""
        with self.lock:
            alarm.enabled = not alarm.enabled
            if not alarm.enabled:
                self._silence(alarm)

    def stop_ringing(self):
        """Выключить всё, что сейчас звонит."""
        with self.lock:
            self.ringing.clear()

    def _ring(self, alarm, now):
        if alarm not in self.ringing:
            self.ringing.append(alarm)
        self.show(f"\n*** {now:%H:%M}  {alarm.message} ***\nВведите «стоп», чтобы выключить.")

    def _silence(self, alarm):
        if alarm in self.ringing:
            self.ringing.remove(alarm)
