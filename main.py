"""Запуск приложения: python main.py"""

import sys
from pathlib import Path

from budilnik.cli import App
from budilnik.storage import JsonStorage, StorageError

DATA_FILE = Path(__file__).with_name("alarms.json")

if __name__ == "__main__":
    try:
        App(JsonStorage(DATA_FILE)).run()
    except StorageError as error:
        sys.exit(str(error))
