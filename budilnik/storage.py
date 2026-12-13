"""Чтение и запись списка будильников в файл JSON."""

import json
import os

from .alarm import Alarm


class StorageError(Exception):
    """Файл с данными не удалось прочитать или записать."""


class BrokenFileError(StorageError):
    """Файл читается, но его содержимое повреждено."""


class JsonStorage:
    def __init__(self, path):
        self.path = path

    def load(self):
        """Прочитать будильники. Если файла ещё нет, вернуть пустой список."""
        try:
            with open(self.path, encoding="utf-8") as file:
                return [Alarm.from_dict(item) for item in json.load(file)]
        except FileNotFoundError:
            return []
        except OSError as error:
            raise StorageError(f"Не удалось прочитать {self.path}: {error.strerror}") from error
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise BrokenFileError(f"Файл {self.path} повреждён") from error

    def save(self, alarms):
        """Записать будильники. Сначала во временный файл, чтобы сбой не испортил данные."""
        temporary = f"{self.path}.tmp"
        try:
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump([alarm.to_dict() for alarm in alarms], file, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path)
        except OSError as error:
            raise StorageError(f"Не удалось записать {self.path}: {error.strerror}") from error

    def set_aside(self):
        """Переименовать повреждённый файл, чтобы не затереть его при сохранении."""
        backup = f"{self.path}.broken"
        os.replace(self.path, backup)
        return backup
