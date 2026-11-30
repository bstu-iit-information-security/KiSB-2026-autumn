import hashlib
from ecc import Point, Curve
from protocols import Protocols

# Параметры кривой (secp256k1)
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
a = 0
b = 7
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
q = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

curve = Curve(p, a, b, (Gx, Gy), q)
proto = Protocols(curve)

def print_section(title):
    print("\n" + "="*60)
    print(title)
    print("="*60)

# 1. ECDH
print_section("1. Протокол ECDH (ГОСТ Р 34.10-2012)")
d_alice, Q_alice = proto.generate_keys()
d_bob, Q_bob = proto.generate_keys()

secret_alice = proto.ecdh_shared_secret(d_alice, Q_bob)
secret_bob = proto.ecdh_shared_secret(d_bob, Q_alice)

print(f"Секрет Алисы: {secret_alice:064x}")
print(f"Секрет Боба:  {secret_bob:064x}")
assert secret_alice == secret_bob
print("-> Общие секреты совпадают! (OK)")

# 2. ЭЦП
print_section("2. ЭЦП ГОСТ Р 34.10-2012 (с ослеплением скаляра)")
msg = b"Laboratory work 4"
e_hash = int.from_bytes(hashlib.sha256(msg).digest(), 'big') % q

d_sign, Q_sign = proto.generate_keys()
r, s = proto.sign(d_sign, e_hash)
print(f"Открытый ключ Q: {Q_sign.X:064x}, {Q_sign.Y:064x}")
print(f"Подпись (r, s): ({r:064x}, {s:064x})")

is_valid = proto.verify(Q_sign, e_hash, r, s)
print(f"Проверка подписи: {is_valid}")
assert is_valid

# 3. Отбраковка
print_section("3. Отбраковка искаженной подписи")
bad_s = (s + 1) % q
is_valid_bad = proto.verify(Q_sign, e_hash, r, bad_s)
print(f"Проверка искаженной подписи (s+1): {is_valid_bad}")
assert not is_valid_bad
print("-> Искаженная подпись отклонена. (OK)")