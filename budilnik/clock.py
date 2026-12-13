"""Часы: постоянно сверяют текущее время с будильниками."""

import threading
import time
from datetime import datetime, timedelta

from .sound import SOUNDS_FOLDER, create_player

# Пауза между проверками в секундах: минута не пропускается, процессор свободен
CHECK_INTERVAL = 0.5
# Сколько звонит будильник с повтором, если его не выключили
RING_TIME = timedelta(minutes=1)
# На сколько минут откладывать будильник, у которого повтор не задан
DEFAULT_DELAY = 5


def current_time():
    return datetime.fromtimestamp(time.time())


class AlarmClock:
    """Список будильников и цикл проверки времени.

    Цикл работает в отдельном потоке, поэтому будильники срабатывают,
    даже когда пользователь находится в меню или заполняет ответы.
    """

    def __init__(self, alarms=None, show=print, player=None, save=lambda alarms: None):
        self.alarms = list(alarms or [])
        self.ringing = {}  # звонят сейчас: {будильник: когда начал звонить}
        self.waiting = {}  # ждут повтора: {будильник: когда звонить снова}
        self.show = show
        self.save = save  # вызывается после каждого изменения списка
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
                    self.save(self.alarms)
                elif alarm in self.waiting and now >= self.waiting[alarm]:
                    self._ring(alarm, now)
                elif self._rang_long_enough(alarm, now):
                    self._postpone(alarm, self.ringing[alarm] + timedelta(minutes=alarm.repeat))
            self._update_sound()

    def add(self, alarm):
        with self.lock:
            self.alarms.append(alarm)
            self.save(self.alarms)

    def remove(self, alarm):
        with self.lock:
            self.alarms.remove(alarm)
            self._silence(alarm)
            self._update_sound()
            self.save(self.alarms)

    def toggle(self, alarm):
        """Включить выключенный будильник или выключить включённый."""
        with self.lock:
            alarm.enabled = not alarm.enabled
            if not alarm.enabled:
                self._silence(alarm)
            self._update_sound()
            self.save(self.alarms)

    def stop_ringing(self):
        """Выключить всё, что сейчас звонит или ждёт повтора."""
        with self.lock:
            self.ringing.clear()
            self.waiting.clear()
            self._update_sound()

    def snooze(self, now):
        """Отложить звонящие будильники на их промежуток повтора."""
        with self.lock:
            for alarm in list(self.ringing):
                self._postpone(alarm, now + timedelta(minutes=alarm.repeat or DEFAULT_DELAY))
            self._update_sound()

    @property
    def is_active(self):
        """Есть ли будильник, который звонит или ждёт повтора."""
        return bool(self.ringing or self.waiting)

    def preview(self, sound, seconds):
        """Проиграть звук для прослушивания, затем вернуть звук звонящего будильника."""
        with self.lock:
            self._play(sound)
            time.sleep(seconds)
            self.player.stop()
            self.playing = None
            self._update_sound()

    def _ring(self, alarm, now):
        self.waiting.pop(alarm, None)
        self.ringing[alarm] = now
        self.show(
            f"\n*** {now:%H:%M}  {alarm.message} ***\n"
            f"Введите «стоп», чтобы выключить, "
            f"или «позже», чтобы отложить на {alarm.repeat or DEFAULT_DELAY} мин."
        )

    def _rang_long_enough(self, alarm, now):
        """Пора ли замолчать до следующего повтора."""
        return alarm.repeat and alarm in self.ringing and now >= self.ringing[alarm] + RING_TIME

    def _postpone(self, alarm, moment):
        del self.ringing[alarm]
        self.waiting[alarm] = moment
        self.show(f"Следующий сигнал в {moment:%H:%M}. Введите «стоп», чтобы его отменить.")

    def _silence(self, alarm):
        self.ringing.pop(alarm, None)
        self.waiting.pop(alarm, None)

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
