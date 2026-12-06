"""RFC 7091 §7 and projective arithmetic checks."""
from blinding import blinded_multiply
from demo import MESSAGE, MESSAGE_DIGEST
from curve import G, INFINITY, P, Q, Point, add, double, multiply
from protocols import public_key, shared_secret, sign, verify

D = int("7A929ADE789BB9BE10ED359DD39A72C11B60961F49397EEE1D19CE9891EC3B28", 16)
K = int("77105C9B20BCD3122823C8CF6FCC7B956DE33814E95B7FE64FED924594DCEAB3", 16)
DIGEST = bytes.fromhex("2DFBC1B372D89A1188C09C52E0EEC61FCE52032AB1022E8E67ECE6672B043EE5")
PUBLIC = (int("7F2B49E270DB6D90D8595BEC458B50C58585BA1D4E9B788F6689DBD8E56FD80B", 16),
          int("26F1B489D6701DD185C8413A977B3CBBAF64D1C593D26627DFFB101A87FF77DA", 16))
SIGNATURE = (int("41AA28D2F1AB148280CD9ED56FEDA41974053554A42767B83AD043FD39DC0493", 16),
             int("1456C64BA4642A1653C235A98A60249BCD6D3F746B631DF928014F6C5BF9C40", 16))


def main():
    assert multiply(Q, G) == INFINITY
    assert add(G, INFINITY) == G
    assert add(G, Point(G.x, (-G.y) % P)) == INFINITY
    assert add(G, G).affine() == double(G).affine()
    assert public_key(D) == PUBLIC
    for scalar in (1, 2, 3, Q-1, K, D):
        for point in (G, double(G)):
            assert blinded_multiply(scalar, point).affine() == multiply(scalar, point).affine()
    print("Арифметика: порядок q, нейтральная и обратная точки, удвоение, 12 сравнений скаляров — OK")
    bob = int("41", 16)
    a = shared_secret(D, *public_key(bob))
    b = shared_secret(bob, *PUBLIC)
    assert a == b == multiply(D*bob % Q, G).affine()[0]
    print(f"ECDH Alice = {a:064x}\nECDH Bob   = {b:064x}")
    assert sign(DIGEST, D, test_nonce=K) == SIGNATURE
    assert sign(DIGEST, D, test_nonce=K) == SIGNATURE
    r, s = SIGNATURE
    assert verify(DIGEST, *PUBLIC, r, s)
    print(f"RFC 7091: r = {r:064x}\nRFC 7091: s = {s:064x}")
    changed_digest = DIGEST[:-1] + bytes([DIGEST[-1] ^ 1])
    assert not verify(changed_digest, *PUBLIC, r, s)
    assert not verify(DIGEST, *PUBLIC, r, s ^ 1)
    assert not verify(DIGEST, 0, 0, r, s)
    assert not verify(DIGEST, *PUBLIC, 0, s)
    assert verify(DIGEST, *PUBLIC, *sign(DIGEST, D))
    assert len(MESSAGE) == 63
    assert verify(MESSAGE_DIGEST, *PUBLIC, *sign(MESSAGE_DIGEST, D))
    print("RFC 6986: сообщение и Стрибог-256 в hex; подпись готового хэша проверена")
    print("Подпись: верная принята; изменение байта s, хэша, точки и нулевой r отклонены")


if __name__ == "__main__":
    main()
