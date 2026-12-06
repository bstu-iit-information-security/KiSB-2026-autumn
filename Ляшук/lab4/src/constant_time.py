# constant_time.py
# Модуль 3: Constant-Time защита и безопасная работа с секретными данными

from ec_math import Point, IDENTITY, add, double


def ct_select_int(a: int, b: int, bit: int) -> int:
    """
    Выбор между a (если bit == 0) и b (если bit == 1) без условных ветвлений.
    Используется арифметическая маска: 0 при bit=0 и -1 (все единицы в доп. коде) при bit=1.
    """
    mask = -(bit & 1)
    return a ^ (mask & (a ^ b))


def ct_select_point(P0: Point, P1: Point, bit: int) -> Point:
    """Беветвенный выбор между двумя проективными точками P0 и P1."""
    return Point(
        ct_select_int(P0.X, P1.X, bit),
        ct_select_int(P0.Y, P1.Y, bit),
        ct_select_int(P0.Z, P1.Z, bit),
    )


def ct_compare_bytes(a: bytes, b: bytes) -> bool:
    """Constant-time сравнение двух байтовых строк фиксированной длины без раннего выхода."""
    if len(a) != len(b):
        return False
    acc = 0
    for x, y in zip(a, b):
        acc |= x ^ y
    return acc == 0


def secure_scalar_mult(scalar: int, Q: Point, bit_length: int = 256) -> Point:
    """
    Constant-time скалярное умножение (Fixed-Iteration Double-and-Add-Always)
    с использованием единой формулы сложения/удвоения кривой Эдвардса.

    На каждой из 256 итераций (от старшего бита к младшему) выполняются:
      1) doubled = double(R)
      2) added   = add(doubled, Q)
      3) R       = ct_select_point(doubled, added, bit)
    Поток управления и последовательность вызовов add/double не зависят от значений битов скаляра.
    """
    if scalar < 0:
        raise ValueError("Скаляр должен быть неотрицательным")

    R = IDENTITY
    for i in range(bit_length - 1, -1, -1):
        bit = (scalar >> i) & 1
        doubled = double(R)
        added = add(doubled, Q)
        R = ct_select_point(doubled, added, bit)

    return R