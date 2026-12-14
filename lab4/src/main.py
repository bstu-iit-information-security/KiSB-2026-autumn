import secrets
import ec_algebra as ec
from ec_algebra import BASE, Q, Point
import ct_protect as ct
import protocols as pr

def h(b): return b.hex()

print("=== 0. Проверка базовой точки и порядка ===")
print("G на кривой:", ec.is_on_curve(BASE))
print("q*G == O   :", ec.equal(ec.multiply(Q, BASE), Point.neutral()))
print("G:\n" + BASE.hex())

print("\n=== 1. Тест CSWAP ===")
x, y = 0xAAAA, 0x5555
print("b=0:", ct.ct_swap(0, x, y), "| b=1:", ct.ct_swap(1, x, y))
assert ct.ct_swap(0, x, y) == (x, y) and ct.ct_swap(1, x, y) == (y, x)

print("\n=== 2. SecureMultiply == обычное умножение ===")
for _ in range(5):
    k = secrets.randbits(255)
    assert ec.equal(ct.secure_multiply(k, BASE), ec.multiply(k, BASE))
print("5 случайных скаляров: OK")
for k in (0, 1, 2, Q - 1, Q, (1 << 255) - 1):
    assert ec.equal(ct.secure_multiply(k, BASE), ec.multiply(k, BASE))
print("граничные скаляры (0, 1, 2, q-1, q, 2^255-1): OK")

print("\n=== 3. Число операций не зависит от ключа ===")
for name, k in [("k = 0", 0), ("k = 1", 1), ("k = 2^255-1 (все единицы)", (1 << 255) - 1),
                ("k = 2^254 (одна единица)", 1 << 254), ("k = случайный", secrets.randbits(255))]:
    ec.OpCounter.add = 0; ct.secure_multiply(k, BASE); c1 = ec.OpCounter.add
    ec.OpCounter.add = 0; ec.multiply(k, BASE);        c2 = ec.OpCounter.add
    print("%-28s secure: %d add()   обычный double-and-add: %d add()" % (name, c1, c2))

print("\n=== 4. ECDH (Алиса и Боб) ===")
dA, QA = pr.ecdh_keygen(); dB, QB = pr.ecdh_keygen()
print("Q_A:", h(QA)); print("Q_B:", h(QB))
KA = pr.ecdh_shared(dA, QB); KB = pr.ecdh_shared(dB, QA)
print("K_Alice: %064x" % KA); print("K_Bob  : %064x" % KB)
print("Секреты совпадают:", KA == KB)
assert KA == KB

print("\n=== 5. RFC 8032 тестовые векторы ===")
vecs = [
 ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
  "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
  "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
 ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
  "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
  "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
]
for i, (sk, pk, m, sg) in enumerate(vecs, 1):
    seed, msg = bytes.fromhex(sk), bytes.fromhex(m)
    _, _, A = pr.eddsa_keygen(seed)
    sig = pr.eddsa_sign(seed, msg)
    print("Вектор %d: pub совпал=%s, подпись совпала=%s, verify=%s" %
          (i, h(A) == pk, h(sig) == sg, pr.eddsa_verify(A, msg, sig)))
    assert h(A) == pk and h(sig) == sg

print("\n=== 6. Цикл «подпись-проверка» ===")
seed = secrets.token_bytes(32)
_, _, A = pr.eddsa_keygen(seed)
print("Открытый ключ A:", h(A))
for msg in [b"", b"abc", b"Laboratory work 4", bytes(range(256))]:
    sig = pr.eddsa_sign(seed, msg)
    ok = pr.eddsa_verify(A, msg, sig)
    print("M[%3d байт] R=%s...  S=%s...  verify=%s" % (len(msg), h(sig[:32])[:16], h(sig[32:])[:16], ok))
    assert ok

print("\n=== 7. Искажение одного байта ===")
msg = b"Laboratory work 4"; sig = pr.eddsa_sign(seed, msg)
print("Оригинал              :", pr.eddsa_verify(A, msg, sig))
bad = bytearray(sig); bad[40] ^= 0x01
print("Изменён 1 байт в S    :", pr.eddsa_verify(A, msg, bytes(bad)))
bad = bytearray(sig); bad[5] ^= 0x01
print("Изменён 1 байт в R    :", pr.eddsa_verify(A, msg, bytes(bad)))
print("Изменено сообщение    :", pr.eddsa_verify(A, b"Laboratory work 5", sig))
