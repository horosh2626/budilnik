"""Звуки будильника и их воспроизведение.

Способ воспроизведения зависит от системы: pygame, если он установлен, иначе
winsound в Windows или консольный проигрыватель в macOS и Linux.
"""

import os
import shutil
import subprocess
from pathlib import Path

SOUNDS_FOLDER = Path(__file__).resolve().parent.parent / "sounds"
TITLES = {"beep": "Сигнал", "bell": "Колокольчик", "melody": "Мелодия"}


class PygamePlayer:
    formats = (".wav", ".mp3")

    def __init__(self):
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame

        self.error = pygame.error
        self.music = pygame.mixer.music
        pygame.mixer.init()

    def play(self, path):
        try:
            self.music.load(str(path))
            self.music.play(loops=-1)
        except self.error as error:
            raise OSError(str(error)) from error

    def keep_playing(self):
        """Повтор обеспечивает сам pygame."""

    def stop(self):
        self.music.stop()


class WinsoundPlayer:
    formats = (".wav",)

    def __init__(self):
        import winsound

        self.winsound = winsound

    def play(self, path):
        flags = self.winsound.SND_FILENAME | self.winsound.SND_ASYNC | self.winsound.SND_LOOP
        try:
            self.winsound.PlaySound(str(path), flags)
        except RuntimeError as error:
            raise OSError(str(error)) from error

    def keep_playing(self):
        """Повтор обеспечивает сам winsound."""

    def stop(self):
        self.winsound.PlaySound(None, 0)


class CommandPlayer:
    """Запускает консольный проигрыватель и повторяет звук, когда тот доиграет."""

    commands = {"afplay": (".wav", ".mp3"), "paplay": (".wav",), "aplay": (".wav",)}

    def __init__(self):
        self.command = next((name for name in self.commands if shutil.which(name)), None)
        if self.command is None:
            raise OSError("Проигрыватель не найден")
        self.formats = self.commands[self.command]
        self.path = None
        self.process = None

    def play(self, path):
        self.stop()
        self.path = path
        self.process = subprocess.Popen(
            [self.command, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    def keep_playing(self):
        if self.process and self.process.poll() is not None:
            self.play(self.path)

    def stop(self):
        if self.process:
            if self.process.poll() is None:
                self.process.terminate()
            self.process.wait()
            self.process = None


class BellPlayer:
    """Запасной вариант: системный сигнал терминала."""

    formats = (".wav",)

    def play(self, path):
        print("\a", end="", flush=True)

    def keep_playing(self):
        self.play(None)

    def stop(self):
        """Останавливать нечего: сигнал короткий."""


def create_player():
    """Выбрать первый способ воспроизведения, который работает в этой системе."""
    for player in (PygamePlayer, WinsoundPlayer, CommandPlayer):
        try:
            return player()
        except Exception:  # нет модуля, звуковой карты или программы
            continue
    return BellPlayer()


def available_sounds(formats, folder=SOUNDS_FOLDER):
    """Звуки из папки: {имя файла: название}. Свои файлы достаточно положить в папку."""
    if not folder.is_dir():
        return {}
    files = sorted(path for path in folder.iterdir() if path.suffix.lower() in formats)
    return {path.name: TITLES.get(path.stem, path.stem) for path in files}
