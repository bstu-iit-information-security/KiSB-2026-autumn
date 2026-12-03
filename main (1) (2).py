"""Лабораторная №4, вариант 4: Ed25519, кривая Эдвардса, проективные координаты, CSWAP.

Без аргументов запускает демонстрацию. Команды (только сырые hex-значения):
  python main.py public <d_hex>
  python main.py ecdh <d_hex> <Qx_hex> <Qy_hex>
  python main.py sign <seed_hex> <msg_hex>
  python main.py verify <pub_hex> <msg_hex> <sig_hex>
"""
import sys
import curve
from curve import Point, generator, to_affine, scalar_mult_public, Q, P
from ct import montgomery_ladder, ct_point_eq
import protocol as pr


def hx(v):
    return f"{v:064x}"


def demo():
    G = generator()
    print("ЛР №4, вариант 4. EdDSA (Ed25519), кривая Эдвардса, проективные координаты, CSWAP")
    print(f"p  = {hx(P)}\nq  = {hx(Q)}\nGx = {hx(G.X)}\nGy = {hx(G.Y)}")

    print("\nСравнение точек")
    print("G и (4X, 4Y, 4Z):", bool(ct_point_eq(G, Point(4 * G.X % P, 4 * G.Y % P, 4))))
    print("G и (4X, 4Y, 2Z):", bool(ct_point_eq(G, Point(4 * G.X % P, 4 * G.Y % P, 2))))
    print("G и 2G различаются:", not ct_point_eq(G, curve.double(G)))

    print("\nECDH, Ed25519")
    dA, QA = pr.ecdh_keypair()
    dB, QB = pr.ecdh_keypair()
    for name, pt in (("QA", QA), ("QB", QB)):
        x, y = to_affine(pt)
        print(f"{name}.x = {hx(x)}\n{name}.y = {hx(y)}")
    KA, KB = pr.ecdh_shared(dA, QB), pr.ecdh_shared(dB, QA)
    print(f"KA.x = {hx(to_affine(KA)[0])}\nKB.x = {hx(to_affine(KB)[0])}")
    print("Общий секрет совпал:", bool(ct_point_eq(KA, KB)))

    print("\nЭЦП Ed25519, тестовый вектор RFC 8032 (TEST 2)")
    seed = bytes.fromhex("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb")
    msg = bytes.fromhex("72")
    pub = pr.public_key(seed)
    sig = pr.sign(seed, msg)
    print("seed =", seed.hex(), "\nA    =", pub.hex(), "\nM    =", msg.hex())
    print("R    =", sig[:32].hex(), "\nS    =", sig[32:].hex())
    print("Исходная подпись принята:", pr.verify(pub, msg, sig))
    bad = bytearray(sig)
    bad[32] ^= 0x01
    print("S после изменения первого байта (XOR 01):\n     ", bytes(bad[32:]).hex())
    print("Искажённая подпись принята:", pr.verify(pub, msg, bytes(bad)))

    print("\nАнализ времени: число операций в скалярном умножении")
    for label, k in (("k = 1          ", 1), ("k = 2^255 - 1  ", 2**255 - 1), ("k = q - 1       ", Q - 1)):
        curve.OPS["add"] = curve.OPS["double"] = 0
        montgomery_ladder(k, G)
        lad = dict(curve.OPS)
        curve.OPS["add"] = curve.OPS["double"] = 0
        scalar_mult_public(k, G)
        print(f"{label} лестница: add={lad['add']}, double={lad['double']} | Double-and-Add: add={curve.OPS['add']}, double={curve.OPS['double']}")


def main(argv):
    if not argv:
        return demo()
    cmd, a = argv[0], argv[1:]
    if cmd == "public" and len(a) == 1:
        x, y = to_affine(pr.secure_multiply(int(a[0], 16), generator()))
        print(f"x = {hx(x)}\ny = {hx(y)}")
    elif cmd == "ecdh" and len(a) == 3:
        K = pr.ecdh_shared(int(a[0], 16), Point(int(a[1], 16), int(a[2], 16), 1))
        print(f"K.x = {hx(to_affine(K)[0])}")
    elif cmd == "sign" and len(a) == 2:
        sig = pr.sign(bytes.fromhex(a[0]), bytes.fromhex(a[1]))
        print("A =", pr.public_key(bytes.fromhex(a[0])).hex(), "\nsig =", sig.hex())
    elif cmd == "verify" and len(a) == 3:
        print(pr.verify(bytes.fromhex(a[0]), bytes.fromhex(a[1]), bytes.fromhex(a[2])))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
