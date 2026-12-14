"""
Модуль 1. Алгебра эллиптических кривых (кривая Эдвардса Ed25519, проективные координаты).

Кривая:  a*x^2 + y^2 = 1 + d*x^2*y^2  (mod p),  a = -1.
Точка хранится в проективных координатах (X, Y, Z): x = X/Z, y = Y/Z.
Нейтральный элемент: (0, 1, 1).

Точка -- плоская структура фиксированного размера (3 числа), без вложенных
динамических контейнеров (__slots__ исключает __dict__).
"""

# --- Параметры кривой: только hex-строки -------------------------------------
P_HEX  = "7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffed"  # 2^255 - 19
A_HEX  = "7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffec"  # -1 mod p
D_HEX  = "52036cee2b6ffe738cc740797779e89800700a4d4141d8ab75eb4dca135978a3"  # -121665/121666
Q_HEX  = "1000000000000000000000000000000014def9dea2f79cd65812631a5cf5d3ed"  # порядок подгруппы
GX_HEX = "216936d3cd6e53fec0a4e231fdd6dc5c692cc7609525a7b2c9562d608f25d51a"
GY_HEX = "6666666666666666666666666666666666666666666666666666666666666658"

P  = int(P_HEX, 16)
A  = int(A_HEX, 16)
D  = int(D_HEX, 16)
Q  = int(Q_HEX, 16)
GX = int(GX_HEX, 16)
GY = int(GY_HEX, 16)
COFACTOR = 8


# --- Арифметика поля GF(p) ----------------------------------------------------
def fe_add(a, b):
    return (a + b) % P

def fe_sub(a, b):
    return (a - b) % P

def fe_mul(a, b):
    return (a * b) % P

def fe_inv(a):
    """Обратный элемент по малой теореме Ферма: a^(p-2) mod p."""
    return pow(a, P - 2, P)

def fe_sqrt(u):
    """Квадратный корень в GF(p), p = 5 (mod 8). Возвращает None, если корня нет."""
    x = pow(u, (P + 3) // 8, P)
    if (x * x - u) % P != 0:
        x = (x * pow(2, (P - 1) // 4, P)) % P      # умножаем на sqrt(-1)
    if (x * x - u) % P != 0:
        return None
    return x


# --- Точка --------------------------------------------------------------------
class Point:
    __slots__ = ("X", "Y", "Z")

    def __init__(self, X, Y, Z):
        self.X, self.Y, self.Z = X, Y, Z

    @staticmethod
    def neutral():
        return Point(0, 1, 1)

    @staticmethod
    def from_affine(x, y):
        return Point(x % P, y % P, 1)

    def copy(self):
        return Point(self.X, self.Y, self.Z)

    def to_affine(self):
        """Единственная инверсия -- в самом конце вычислений."""
        zi = fe_inv(self.Z)
        return (self.X * zi) % P, (self.Y * zi) % P

    def hex(self):
        x, y = self.to_affine()
        return "x=%064x\ny=%064x" % (x, y)


BASE = Point.from_affine(GX, GY)


# --- Групповые операции -------------------------------------------------------
class OpCounter:
    """Счётчик вызовов -- нужен для демонстрации постоянства числа операций."""
    add = 0

def add(P1, P2):
    """Единая (полная) формула сложения. Работает и для P1 == P2 (удвоение)."""
    OpCounter.add += 1
    Aa = fe_mul(P1.Z, P2.Z)
    B  = fe_mul(Aa, Aa)
    C  = fe_mul(P1.X, P2.X)
    Dd = fe_mul(P1.Y, P2.Y)
    E  = fe_mul(D, fe_mul(C, Dd))
    F  = fe_sub(B, E)
    G  = fe_add(B, E)
    cross = fe_sub(fe_sub(fe_mul(fe_add(P1.X, P1.Y), fe_add(P2.X, P2.Y)), C), Dd)
    X3 = fe_mul(fe_mul(Aa, cross), F)
    Y3 = fe_mul(fe_mul(Aa, fe_sub(Dd, fe_mul(A, C))), G)
    Z3 = fe_mul(F, G)
    return Point(X3, Y3, Z3)

def double(P1):
    return add(P1, P1)

def neg(P1):
    return Point((-P1.X) % P, P1.Y, P1.Z)

def equal(P1, P2):
    """Сравнение проективных точек без инверсий (для ПУБЛИЧНЫХ данных)."""
    return ((P1.X * P2.Z - P2.X * P1.Z) % P == 0 and
            (P1.Y * P2.Z - P2.Y * P1.Z) % P == 0)

def is_on_curve(P1):
    """Проверка  (a X^2 + Y^2) Z^2 = Z^4 + d X^2 Y^2."""
    X2, Y2, Z2 = P1.X * P1.X % P, P1.Y * P1.Y % P, P1.Z * P1.Z % P
    left  = ((A * X2 + Y2) % P) * Z2 % P
    right = (Z2 * Z2 + D * X2 % P * Y2) % P
    return left == right

def multiply(k, P1):
    """Обычный Double-and-Add. Содержит if по биту -> ТОЛЬКО для публичных скаляров."""
    R = Point.neutral()
    for i in range(k.bit_length() - 1, -1, -1):
        R = double(R)
        if (k >> i) & 1:
            R = add(R, P1)
    return R


# --- Кодирование точек (RFC 8032, 32 байта little-endian) ---------------------
def encode(P1):
    x, y = P1.to_affine()
    return (y | ((x & 1) << 255)).to_bytes(32, "little")

def decode(b):
    v = int.from_bytes(b, "little")
    sign, y = v >> 255, v & ((1 << 255) - 1)
    if y >= P:
        return None
    u = (y * y - 1) % P
    w = (D * y * y + 1) % P
    x = fe_sqrt(u * fe_inv(w) % P)
    if x is None or (x == 0 and sign == 1):
        return None
    if (x & 1) != sign:
        x = P - x
    return Point.from_affine(x, y)
