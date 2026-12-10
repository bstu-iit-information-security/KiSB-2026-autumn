"""Модуль 2. ECDH и ЭЦП по ГОСТ Р 34.10-2012. Защита от Fault Injection (вариант 10)."""
from ec_algebra import Curve, Point
import ct_guard as ct


# ---------- ключи и ECDH ----------
def generate_keypair(curve: Curve, d: int = None):
    if d is None:
        # Генерируем случайный d в диапазоне 1 .. q-1
        while True:
            d = ct.secure_random_k(curve.q)
            if 0 < d < curve.q:
                break
    else:
        # Если d передан вручную (для тестов), проверяем его
        if not (0 < d < curve.q):
            raise ct.FaultDetected("Секретный ключ d вне диапазона (0, q)")

    Q = ct.secure_multiply(curve, d, curve.G)
    return d, Q


def ecdh_shared(curve: Curve, d: int, Q_peer: Point) -> int:
    """K = d*Q_peer, общий секрет - координата x."""
    ct.validate_on_curve(curve, Q_peer, "Q партнёра")
    K = ct.secure_multiply(curve, d, Q_peer)
    ct.validate_on_curve(curve, K, "K")
    return K.x


# ---------- ГОСТ Р 34.10-2012 ----------
def _norm_e(curve: Curve, e: int) -> int:
    e %= curve.q
    return 1 if e == 0 else e  # по стандарту e = 0 заменяется на 1


def _fault(hooks, stage, value):
    """Точка внедрения сбоя для тестов: hooks - словарь {этап: функция}."""
    return hooks[stage](value) if hooks and stage in hooks else value


def gost_verify(curve: Curve, Q: Point, e: int, r: int, s: int) -> bool:
    """Проверка подписи. Все данные публичны - обычная арифметика допустима."""
    q = curve.q
    if not (0 < r < q and 0 < s < q) or Q.inf or not curve.on_curve(Q):
        return False
    e = _norm_e(curve, e)
    v = pow(e, -1, q)
    z1, z2 = s * v % q, (-r * v) % q
    C = curve.add(curve.multiply(z1, curve.G), curve.multiply(z2, Q))
    return (not C.inf) and C.x % q == r


def gost_sign_unprotected(curve, d, e, k=None, hooks=None):
    """БЕЗ защиты - только для демонстрации последствий сбоя."""
    q = curve.q
    e = _norm_e(curve, e)
    while True:
        kk = k if k is not None else ct.secure_random_k(q)
        C = ct.secure_multiply(curve, kk, curve.G, _fault(hooks, "ladder", None))
        C = _fault(hooks, "C", C)
        r = C.x % q
        s = (r * d + kk * e) % q
        s = _fault(hooks, "s", s)
        if r and s:
            return r, s
        k = None


def gost_sign(curve: Curve, d: int, Q: Point, e: int, k: int = None, hooks=None):
    """Подпись с защитой. Любая неисправность -> FaultDetected, подпись НЕ выдаётся."""
    q = curve.q
    e = _norm_e(curve, e)
    # 1. До начала: d и Q согласованы
    d_used = _fault(hooks, "d", d)
    Q_used = _fault(hooks, "Q", Q)
    ct.validate_keypair(curve, d_used, Q_used, _fault(hooks, "check_ladder", None))
    k_fixed = k
    for _ in range(100):  # ограниченное число попыток
        kk = k_fixed if k_fixed is not None else ct.secure_random_k(q)
        if not (0 < kk < q):
            raise ct.FaultDetected("k вне диапазона (0, q)")

        # 2. C = k*G (возможен сбой внутри лестницы)
        C = ct.secure_multiply(curve, kk, curve.G, _fault(hooks, "ladder", None))
        C = _fault(hooks, "C", C)
        ct.validate_on_curve(curve, C, "C = k*G")  # y^2 = x^3 + a*x + b

        # Независимая проверка: C должно быть равно -(q-k)*G
        expected_C = ct.secure_multiply(curve, q - kk, curve.G)
        expected_C = curve.neg(expected_C)
        if not ct.secure_compare_point(C, expected_C):
            raise ct.FaultDetected("C != k*G")

        r = C.x % q
        s = (r * d_used + kk * e) % q
        s = _fault(hooks, "s", s)
        if r == 0 or s == 0:
            k_fixed = None
            continue

        # 3. Повторная проверка ключа ПЕРЕД выдачей
        ct.validate_keypair(curve, d_used, Q_used)
        # 4. Самопроверка: готовая подпись должна проходить верификацию
        if not gost_verify(curve, Q_used, e, r, s):
            kk = 0
            raise ct.FaultDetected("Самопроверка подписи не пройдена")
        kk = 0  # затираем k
        return r, s
    raise ct.FaultDetected("Не удалось выработать подпись (r или s = 0)")


# ---------- Стрибог-256 ----------
def streebog256(message):
    """Стрибог-256: использует внешнюю библиотеку gostcrypto."""
    from gostcrypto import gosthash
    return bytes(gosthash.new('streebog256', data=bytearray(message)).digest())


def hash_to_int(digest):
    """Байты Стрибог интерпретируются как little-endian целое."""
    return int.from_bytes(digest, 'little')