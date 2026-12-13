"""Разбор и проверка данных, которые вводит пользователь."""

import re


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
