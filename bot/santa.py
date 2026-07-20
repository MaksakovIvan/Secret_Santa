"""Логика жеребьёвки «Тайного Санты».

Жеребьёвка — это derangement (перестановка без неподвижных точек): случайное
распределение участников, при котором никто не выпадает сам себе. Модуль
реализует только эту логику, без привязки к Telegram или хранилищу, — поэтому
её легко покрыть unit-тестами.
"""

import random


class NotEnoughParticipants(Exception):
    """Возникает, когда в жеребьёвке меньше двух участников."""


def assign(participants):
    """Случайно распределяет участников так, чтобы никто не получил сам себя.

    Участники перемешиваются в случайное «кольцо», и каждый дарит следующему
    по кольцу (последний — первому). Такое кольцо образует один цикл, поэтому
    никто никогда не оказывается назначен сам себе.

    Args:
        participants: итерируемое из уникальных hashable id участников.

    Returns:
        dict, сопоставляющий каждому дарителю его получателя.

    Raises:
        NotEnoughParticipants: если участников меньше двух.
    """
    people = list(participants)
    if len(people) < 2:
        raise NotEnoughParticipants("need at least 2 participants")

    random.shuffle(people)
    return {
        people[i]: people[(i + 1) % len(people)]
        for i in range(len(people))
    }
