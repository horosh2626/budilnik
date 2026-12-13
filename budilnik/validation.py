"""Разбор и проверка данных, которые вводит пользователь."""

import re

MAX_REPEAT = 60
DAY_NAMES = ("пн", "вт", "ср", "чт", "пт", "сб", "вс")
DAY_GROUPS = {
    "ежедневно": range(7),
    "будни": range(5),
    "выходные": (5, 6),
}


class InputError(ValueError):
    """Ошибка в данных. Её текст можно показать пользователю как есть."""


def parse_time(text):
    """Проверить время ЧЧ:ММ и вернуть его в виде «07:05»."""
    match = re.fullmatch(r"([0-9]{1,2}):([0-9]{2})", text.strip())
    if not match:
        raise InputError("Введите время в формате ЧЧ:ММ, например 07:30.")
    hours, minutes = int(match[1]), int(match[2])
    if hours > 23 or minutes > 59:
        raise InputError("Часы должны быть от 00 до 23, минуты от 00 до 59.")
    return f"{hours:02}:{minutes:02}"


def parse_repeat(text):
    """Проверить промежуток между повторами в минутах."""
    if not text.isdecimal() or not 1 <= int(text) <= MAX_REPEAT:
        raise InputError(f"Введите число минут от 1 до {MAX_REPEAT}.")
    return int(text)


def parse_days(text):
    """Превратить «пн ср пт», «пн-пт» или «будни» в множество номеров дней (0 = пн)."""
    days = set()
    for word in text.lower().replace(",", " ").split():
        first, dash, last = word.partition("-")
        if word in DAY_GROUPS:
            days.update(DAY_GROUPS[word])
        elif word in DAY_NAMES:
            days.add(DAY_NAMES.index(word))
        elif dash and first in DAY_NAMES and last in DAY_NAMES:
            start, end = DAY_NAMES.index(first), DAY_NAMES.index(last)
            # «сб-вт» переходит через конец недели
            days.update((start + shift) % 7 for shift in range((end - start) % 7 + 1))
        else:
            raise InputError(f"Не понимаю «{word}». Пример: пн ср пт, пн-пт, будни, ежедневно.")
    if not days:
        raise InputError("Укажите хотя бы один день.")
    return days


def format_days(days):
    """Показать дни: «пн, ср», «ежедневно» или «один раз», если дни не заданы."""
    if not days:
        return "один раз"
    for name, group in DAY_GROUPS.items():
        if set(group) == set(days):
            return name
    return ", ".join(DAY_NAMES[day] for day in sorted(days))
