"""Модуль 3. Constant-time защита и защита от Fault Injection (вариант 10).

Содержит:
  * cswap / secure_multiply     - лестница Монтгомери без ветвлений по битам секрета;
  * secure_compare_*            - сравнение без раннего выхода (XOR-аккумулятор);
  * secure_random_k             - выбор k фиксированным числом итераций (rejection sampling с масками);
  * validate_on_curve           - проверка y^2 = x^3 + a*x + b;
  * validate_keypair            - проверка Q = d*G независимым вычислением;
  * FaultDetected               - исключение при обнаружении сбоя.

ЧЕСТНАЯ ОГОВОРКА: Python не даёт гарантий constant-time на уровне машинного кода
(большие целые, интерпретатор, кэш). Здесь реализована АЛГОРИТМИЧЕСКАЯ защита:
последовательность операций и обращений к данным не зависит от битов секрета."""
import secrets
from ec_algebra import Curve, Point


class FaultDetected(Exception):
    """Обнаружена неисправность/внедрение сбоя - выдача результата запрещена."""


# ---------- базовые примитивы без ветвлений ----------
def cswap(bit: int, A: Point, B: Point) -> None:
    """Условный обмен полей двух точек по маске: mask = 0 - bit (0 или ...111)."""
    mask = -bit
    for f in ("x", "y", "inf"):
        dummy = mask & (getattr(A, f) ^ getattr(B, f))
        setattr(A, f, getattr(A, f) ^ dummy)
        setattr(B, f, getattr(B, f) ^ dummy)


def secure_compare_int(a: int, b: int, nbytes: int = 32) -> bool:
    """Сравнение без early exit: XOR всех байтов копится в аккумуляторе."""
    acc = 0
    for x, y in zip(a.to_bytes(nbytes, "big"), b.to_bytes(nbytes, "big")):
        acc |= x ^ y
    return acc == 0


def secure_compare_point(P: Point, Q: Point, nbytes: int = 32) -> bool:
    acc = (P.inf ^ Q.inf)
    acc |= int(not secure_compare_int(P.x, Q.x, nbytes))
    acc |= int(not secure_compare_int(P.y, Q.y, nbytes))
    return acc == 0


# ---------- скалярное умножение: лестница Монтгомери ----------
def secure_multiply(curve: Curve, k: int, P: Point, step_hook=None) -> Point:
    """Q = k*P. На каждый бит - ровно одно сложение и одно удвоение, обмен через cswap.
    Длина скаляра выравнивается: k' = k + q или k + 2q (qG = O, результат не меняется),
    выбор - по маске; старший бит k' всегда на позиции L, число итераций постоянно.
    step_hook(i, R0, R1) - ТОЛЬКО для моделирования сбоя в тестах."""
    q = curve.q
    L = q.bit_length()
    k1 = k + q
    k2 = k1 + q
    mask = -((k1 >> L) & 1)
    kk = (k1 & mask) | (k2 & ~mask)          # без if: всегда ровно L+1 бит
    R0 = P.copy()
    R1 = curve.double(P)
    for i in range(L - 1, -1, -1):
        bit = (kk >> i) & 1
        cswap(bit, R0, R1)
        R1 = curve.add(R0, R1)
        R0 = curve.double(R0)
        cswap(bit, R0, R1)
        if step_hook is not None:
            step_hook(i, R0, R1)
    return R0


# ---------- генерация k: фиксированное число итераций ----------
def secure_random_k(q: int, rounds: int = 100) -> int:
    """Rejection sampling без зависимости времени от числа неудачных попыток:
    цикл всегда выполняется `rounds` раз, принятое значение фиксируется маской (CMOV)."""
    L = q.bit_length()
    k, found = 0, 0
    for _ in range(rounds):
        cand = secrets.randbits(L)
        valid = int(cand > 0) & int(cand < q)
        take = valid & (1 - found)
        m = -take
        k = (k & ~m) | (cand & m)
        found |= valid
    if not found:
        raise FaultDetected("Не удалось сгенерировать k (ГПСЧ неисправен?)")
    return k


# ---------- защита от Fault Injection ----------
def validate_on_curve(curve: Curve, P: Point, name: str = "точка") -> None:
    """Проверка y^2 = x^3 + a*x + b (mod p), диапазонов координат и P != O."""
    p = curve.p
    if P.inf:
        raise FaultDetected(f"{name}: бесконечно удалённая точка")
    if not (0 <= P.x < p and 0 <= P.y < p):
        raise FaultDetected(f"{name}: координаты вне поля GF(p)")
    lhs = P.y * P.y % p
    rhs = (P.x * P.x % p * P.x + curve.a * P.x + curve.b) % p
    if not secure_compare_int(lhs, rhs):
        raise FaultDetected(f"{name}: не удовлетворяет y^2 = x^3 + a*x + b")


def validate_keypair(curve: Curve, d: int, Q: Point, step_hook=None) -> None:
    """Проверка Q = d*G. Контрольное значение считается ДРУГИМ путём:
    d*G = -((q-d)*G) - иной скаляр, иные промежуточные точки, поэтому
    одиночный сбой не может одинаково исказить оба вычисления."""
    if not (0 < d < curve.q):
        raise FaultDetected("Секретный ключ d вне диапазона (0, q)")
    validate_on_curve(curve, curve.G, "G")
    validate_on_curve(curve, Q, "Q")
    Q2 = curve.neg(secure_multiply(curve, curve.q - d, curve.G, step_hook))
    if not secure_compare_point(Q, Q2):
        raise FaultDetected("Q != d*G")
