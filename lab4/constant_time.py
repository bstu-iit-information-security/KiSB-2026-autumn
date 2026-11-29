"""Модуль 3: регулярное скалярное умножение и обмен точек с помощью масок.

ВАЖНО: Python не является средой с гарантированным постоянным временем
выполнения. Этот модуль демонстрирует структуру лестницы Монтгомери и не
использует явное ветвление по секретному биту при самом обмене точек, однако
предназначен только для учебной работы, а не для промышленной криптографии.
"""

from __future__ import annotations

if __package__:
    from .ec_algebra import Curve, Point, point_add, point_double
else:  # Поддержка запуска файла напрямую из каталога проекта.
    from ec_algebra import Curve, Point, point_add, point_double


def conditional_swap(bit: int, left: Point, right: Point) -> tuple[Point, Point]:
    """Обменять две точки с помощью целочисленной маски (bit равен 0 или 1).

    Вместе с координатами x и y меняется признак бесконечно удалённой точки.
    Условный оператор для выбора самого обмена не используется. Это только
    приём на уровне исходного кода: Python не гарантирует постоянное время
    операций с большими целыми числами и объектами.
    """
    bit = int(bit) & 1
    mask = -bit  # 0 при bit=0; все единичные биты при bit=1.

    lx, rx = left.x, right.x
    ly, ry = left.y, right.y
    li, ri = int(left.infinity), int(right.infinity)

    t = (lx ^ rx) & mask
    lx ^= t
    rx ^= t

    t = (ly ^ ry) & mask
    ly ^= t
    ry ^= t

    t = (li ^ ri) & mask
    li ^= t
    ri ^= t

    return Point(lx, ly, bool(li)), Point(rx, ry, bool(ri))


def montgomery_ladder(curve: Curve, scalar: int, point: Point, *, bits: int | None = None) -> Point:
    """Вычислить произведение скаляра на точку по схеме лестницы Монтгомери.

    Для secp256k1 по умолчанию обрабатывается n.bit_length() битов. На каждой
    итерации предусмотрены одно сложение точек и одно удвоение. Формулы
    операций с точками используют аффинные координаты, как требует вариант 1.
    """
    if scalar < 0:
        raise ValueError("Скаляр не может быть отрицательным")
    if not 0 <= scalar < (1 << curve.n.bit_length()):
        raise ValueError("Скаляр не помещается в заданную ширину лестницы")
    if bits is None:
        bits = curve.n.bit_length()
    if bits <= 0 or scalar >= (1 << bits):
        raise ValueError("Недопустимая ширина лестницы для заданного скаляра")

    r0 = Point.zero()
    r1 = point
    swap = 0

    for bit_index in range(bits - 1, -1, -1):
        bit = (scalar >> bit_index) & 1
        swap ^= bit
        r0, r1 = conditional_swap(swap, r0, r1)
        swap = bit

        # Фиксированный порядок операций верхнего уровня: сложение и удвоение точек.
        r1 = point_add(curve, r0, r1)
        r0 = point_double(curve, r0)

    r0, r1 = conditional_swap(swap, r0, r1)
    return r0


def secure_multiply(curve: Curve, scalar: int, point: Point) -> Point:
    """Точка входа для защищённого умножения в варианте 1."""
    return montgomery_ladder(curve, scalar, point)
