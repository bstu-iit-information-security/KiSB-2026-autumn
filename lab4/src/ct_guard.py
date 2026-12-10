"""Модуль 3. Constant-time защита и защита от Fault Injection (вариант 10)."""
import secrets
from ec_algebra import Curve, Point


class FaultDetected(Exception):
    """Обнаружена неисправность/внедрение сбоя - выдача результата запрещена."""


# ---------- базовые примитивы без ветвлений ----------
def cswap(bit: int, A: Point, B: Point):
    """Условный обмен двух точек по маске: mask = 0 - bit.
    Возвращает новые точки, так как Point у нас immutable (наследуется от bytes)."""
    mask = -bit
    xA = (A.x & ~mask) | (B.x & mask)
    yA = (A.y & ~mask) | (B.y & mask)
    iA = (A.inf & ~mask) | (B.inf & mask)

    xB = (B.x & ~mask) | (A.x & mask)
    yB = (B.y & ~mask) | (A.y & mask)
    iB = (B.inf & ~mask) | (A.inf & mask)

    return Point(xA, yA, iA), Point(xB, yB, iB)


def secure_compare_int(a: int, b: int, nbytes: int = 32) -> bool:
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
    q = curve.q
    L = q.bit_length()
    k1 = k + q
    k2 = k1 + q
    mask = -((k1 >> L) & 1)
    kk = (k1 & mask) | (k2 & ~mask)

    R0 = Point(P.x, P.y, P.inf)
    R1 = curve.double(P)

    for i in range(L - 1, -1, -1):
        bit = (kk >> i) & 1
        R0, R1 = cswap(bit, R0, R1)
        R1 = curve.add(R0, R1)
        R0 = curve.double(R0)
        R0, R1 = cswap(bit, R0, R1)
        if step_hook is not None:
            step_hook(i, R0, R1)
    return R0


# ---------- генерация k ----------
def secure_random_k(q: int, rounds: int = 100) -> int:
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
    if not (0 < d < curve.q):
        raise FaultDetected("Секретный ключ d вне диапазона (0, q)")
    validate_on_curve(curve, curve.G, "G")
    validate_on_curve(curve, Q, "Q")
    Q2 = curve.neg(secure_multiply(curve, curve.q - d, curve.G, step_hook))
    if not secure_compare_point(Q, Q2):
        raise FaultDetected("Q != d*G")