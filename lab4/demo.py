# demo.py
# Тестирование: ECDH (Алиса/Боб получают одинаковый секрет),
# ECDSA (подпись-проверка, отбраковка при искажении s),
# проверка constant-time инверсии.

import hashlib
from ec_algebra import (
    CurveParams, Point, mod_inv_fermat, is_on_curve,
    scalar_mult_double_and_add,
)
from constant_time import ct_mod_inv_fermat, ct_mod_pow, ct_scalar_mult_montgomery_ladder
from protocols import ecdh_generate_keypair, ecdh_shared_secret, ecdsa_sign, ecdsa_verify

# ---------- Параметры кривой secp256k1 (стандарт, короткая Вейерштрасса) ----------
SECP256K1 = CurveParams(
    p=int("FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F", 16),
    a=0,
    b=7,
    Gx=int("79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798", 16),
    Gy=int("483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8", 16),
    q=int("FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141", 16),
    n=256,
)

def hx(b: bytes) -> str:
    return b.hex()

def main():
    cp = SECP256K1
    G = Point(cp.Gx, cp.Gy)
    print("=== Параметры кривой secp256k1 ===")
    print(f"p  = {cp.p:064x}")
    print(f"a  = {cp.a:x}, b = {cp.b:x}")
    print(f"Gx = {cp.Gx:064x}")
    print(f"Gy = {cp.Gy:064x}")
    print(f"q  = {cp.q:064x}")
    print(f"G на кривой: {is_on_curve(G, cp)}")
    print(f"q*G == O: {scalar_mult_double_and_add(cp.q, G, cp).is_infinity()}")
    print()

    # ---------- 1. Constant-time инверсия vs классическая ----------
    print("=== 1. Constant-time инверсия (малая теорема Ферма) ===")
    test_val = 0x1234567890ABCDEF
    inv_classic = mod_inv_fermat(test_val, cp.p)
    inv_ct = ct_mod_inv_fermat(test_val, cp.p)
    assert inv_classic == inv_ct
    assert (test_val * inv_ct) % cp.p == 1
    print(f"x        = {test_val:016x}")
    print(f"x^(-1)   = {inv_ct:064x}")
    print(f"x * x^-1 = {(test_val * inv_ct) % cp.p}")
    print("Constant-time инверсия корректна\n")

    # ---------- 2. ECDH ----------
    print("=== 2. Протокол ECDH (secp256k1) ===")
    dA, QA = ecdh_generate_keypair(cp)
    dB, QB = ecdh_generate_keypair(cp)
    print(f"Алиса: dA = {dA:064x}")
    print(f"       QA = ({QA.x:064x}, {QA.y:064x})")
    print(f"Боб:   dB = {dB:064x}")
    print(f"       QB = ({QB.x:064x}, {QB.y:064x})")
    KA = ecdh_shared_secret(dA, QB, cp)
    KB = ecdh_shared_secret(dB, QA, cp)
    print(f"Shared Secret (Алиса) = {KA:064x}")
    print(f"Shared Secret (Боб)   = {KB:064x}")
    assert KA == KB, "ECDH: секреты не совпали!"
    print("ECDH: секреты совпадают ✓\n")

    # ---------- 3. ECDSA: подпись-проверка ----------
    print("=== 3. ECDSA: подпись и проверка ===")
    msg = b"Laboratory work 4: ECDSA over secp256k1 with constant-time inversion."
    d, Q = ecdh_generate_keypair(cp)  # ключевая пара для подписи
    print(f"Сообщение M = {msg!r}")
    print(f"Хэш SHA-256 = {hashlib.sha256(msg).hexdigest()}")
    print(f"Секретный ключ d = {d:064x}")
    print(f"Открытый ключ Q  = ({Q.x:064x}, {Q.y:064x})")
    r, s = ecdsa_sign(msg, d, cp)
    print(f"Подпись: r = {r:064x}")
    print(f"         s = {s:064x}")
    ok = ecdsa_verify(msg, r, s, Q, cp)
    print(f"Проверка подписи: {ok}")
    assert ok

    # ---------- 4. Отбраковка при искажении s ----------
    print("\n=== 4. Отбраковка подписи при искажении одного байта s ===")
    s_bytes = bytearray(s.to_bytes(32, "big"))
    s_bytes[0] ^= 0x01  # инвертируем младший бит старшего байта
    s_bad = int.from_bytes(s_bytes, "big") % cp.q
    print(f"Искажённый s = {s_bad:064x}")
    ok_bad = ecdsa_verify(msg, r, s_bad, Q, cp)
    print(f"Проверка искажённой подписи: {ok_bad}")
    assert not ok_bad, "Искажённая подпись не должна проходить!"

    # ---------- 5. Проверка constant-time инвариантов ----------
    print("\n=== 5. Constant-time: инварианты ===")
    # ct_mod_pow не зависит от значения битов экспоненты (фикс. число шагов)
    a = 123456789
    e1 = 0b1010101010101010
    e2 = 0b0101010101010101
    v1 = ct_mod_pow(a, e1, cp.p)
    v2 = ct_mod_pow(a, e2, cp.p)
    assert v1 == pow(a, e1, cp.p)
    assert v2 == pow(a, e2, cp.p)
    print("ct_mod_pow корректен для разных экспонент (одинаковое число итераций)")
    # Montgomery ladder == Double-and-Add по результату
    k = 0xDEADBEEF12345678
    Pm = ct_scalar_mult_montgomery_ladder(k, G, cp)
    Pa = scalar_mult_double_and_add(k, G, cp)
    assert Pm == Pa, "Montgomery ladder расходится с Double-and-Add!"
    print("Montgomery ladder == Double-and-Add: ✓")
    print("\nВсе проверки пройдены.")

if __name__ == "__main__":
    main()