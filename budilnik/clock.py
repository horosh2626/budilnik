"""Часы: постоянно сверяют текущее время с будильниками."""

import threading
import time
from datetime import datetime

from .sound import SOUNDS_FOLDER, create_player

# Пауза между проверками в секундах: минута не пропускается, процессор свободен
CHECK_INTERVAL = 0.5


def current_time():
    return datetime.fromtimestamp(time.time())


class AlarmClock:
    """Список будильников и цикл проверки времени.

    Цикл работает в отдельном потоке, поэтому будильники срабатывают,
    даже когда пользователь находится в меню или заполняет ответы.
    """

    def __init__(self, alarms=None, show=print, player=None):
        self.alarms = list(alarms or [])
        self.ringing = []  # будильники, которые звонят прямо сейчас
        self.show = show
        self.player = player or create_player()
        self.playing = None  # имя файла, который звучит сейчас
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
            self._update_sound()

    def add(self, alarm):
        with self.lock:
            self.alarms.append(alarm)

    def remove(self, alarm):
        with self.lock:
            self.alarms.remove(alarm)
            self._silence(alarm)
            self._update_sound()

    def toggle(self, alarm):
        """Включить выключенный будильник или выключить включённый."""
        with self.lock:
            alarm.enabled = not alarm.enabled
            if not alarm.enabled:
                self._silence(alarm)
            self._update_sound()

    def stop_ringing(self):
        """Выключить всё, что сейчас звонит."""
        with self.lock:
            self.ringing.clear()
            self._update_sound()

    def preview(self, sound, seconds):
        """Проиграть звук для прослушивания, затем вернуть звук звонящего будильника."""
        with self.lock:
            self._play(sound)
            time.sleep(seconds)
            self.player.stop()
            self.playing = None
            self._update_sound()

    def _ring(self, alarm, now):
        if alarm not in self.ringing:
            self.ringing.append(alarm)
        self.show(f"\n*** {now:%H:%M}  {alarm.message} ***\nВведите «стоп», чтобы выключить.")

    def _silence(self, alarm):
        if alarm in self.ringing:
            self.ringing.remove(alarm)

    def _update_sound(self):
        """Включить звук первого звонящего будильника или тишину, если никто не звонит."""
        wanted = next((alarm.sound for alarm in self.ringing if alarm.sound), None)
        if wanted is None:
            if self.playing:
                self.player.stop()
        elif wanted == self.playing:
            self.player.keep_playing()
        else:
            self._play(wanted)
        self.playing = wanted

    def _play(self, sound):
        try:
            self.player.play(SOUNDS_FOLDER / sound)
        except OSError as error:
            self.show(f"Не удалось проиграть звук {sound}: {error}")
