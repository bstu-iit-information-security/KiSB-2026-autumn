# main.py
# Демонстрация и тестирование ЛР №4 (Вариант 8 — Ed25519, проективные координаты, Unified Addition)

from ec_math import (
    BASE, IDENTITY,
    add, double,
    is_on_curve, point_equal,
    point_to_hex
)
from constant_time import secure_scalar_mult, ct_compare_bytes
from protocols import (
    public_key, sign, verify,
    ecdh_generate_keys,
    ecdh_shared_secret
)


def main():
    print("ЛАБОРАТОРНАЯ РАБОТА №4")
    print("Вариант 8 — EdDSA (Ed25519), проективные координаты, единая формула сложения")
    print("-" * 72)

    # 1. Проверка базовой точки G
    gx_hex, gy_hex = point_to_hex(BASE)
    print("\n1. Проверка базовой точки G:")
    print("   G.x (hex):", gx_hex)
    print("   G.y (hex):", gy_hex)
    print("   Принадлежит кривой:", is_on_curve(BASE))

    # 2. Проверка единой формулы сложения и удвоения
    p1 = add(BASE, BASE)
    p2 = double(BASE)
    p2_ct = secure_scalar_mult(2, BASE)
    x2_hex, y2_hex = point_to_hex(p2_ct)
    print("\n2. Проверка единой формулы сложения/удвоения:")
    print("   Add(G, G) == Double(G):", point_equal(p1, p2))
    print("   SecureMult(2, G) == Double(G):", point_equal(p2_ct, p2))
    print("   2G.x (hex):", x2_hex)
    print("   2G.y (hex):", y2_hex)

    # 3. Проверка нейтрального элемента
    print("\n3. Проверка нейтрального элемента O = (0 : 1 : 1):")
    print("   G + O == G:", point_equal(add(BASE, IDENTITY), BASE))

    # 4. Тест Ed25519 по RFC 8032 (TEST 1: пустое сообщение)
    print("\n4. Проверка цифровой подписи Ed25519 (RFC 8032, TEST 1):")
    seed_hex = (
        "9d61b19deffd5a60ba844af492ec2cc4"
        "4449c5697b326919703bac031cae7f60"
    )
    msg_hex = ""
    expected_pub_hex = (
        "d75a980182b10ab7d54bfed3c964073a"
        "0ee172f3daa62325af021a68f707511a"
    )
    expected_sig_hex = (
        "e5564300c360ac729086e2cc806e828a"
        "84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46b"
        "d25bf5f0595bbe24655141438e7a100b"
    )

    seed = bytes.fromhex(seed_hex)
    message = bytes.fromhex(msg_hex)

    pub = public_key(seed)
    sig = sign(seed, message)

    print("   Seed (hex):        ", seed.hex())
    print("   Public Key (hex):  ", pub.hex())
    print("   Signature R (hex): ", sig[:32].hex())
    print("   Signature S (hex): ", sig[32:].hex())
    print("   Ключ совпал с RFC: ", pub.hex() == expected_pub_hex)
    print("   Подпись совпала:   ", sig.hex() == expected_sig_hex)
    print("   Верификация:       ", verify(pub, message, sig))

    # 5. Негативный тест: преднамеренное искажение одного байта в параметре S
    print("\n5. Проверка отбраковки подписи при искажении 1 байта в S:")
    bad_sig = bytearray(sig)
    bad_sig[32] ^= 0x01  # Первый байт параметра S (смещение 32)
    print("   Исходный S[0] (hex):", f"{sig[32]:02x}")
    print("   Изменённый S[0] (hex):", f"{bad_sig[32]:02x}")
    print("   Искажённая подпись отклонена:", not verify(pub, message, bytes(bad_sig)))

    # 6. Протокол ECDH
    print("\n6. Проверка протокола согласования ключей ECDH:")
    alice_priv, alice_pub = ecdh_generate_keys()
    bob_priv, bob_pub = ecdh_generate_keys()

    alice_shared = ecdh_shared_secret(alice_priv, bob_pub)
    bob_shared = ecdh_shared_secret(bob_priv, alice_pub)

    print("   Public Alice (hex):", alice_pub.hex())
    print("   Public Bob (hex):  ", bob_pub.hex())
    print("   Secret Alice (hex):", alice_shared.hex())
    print("   Secret Bob (hex):  ", bob_shared.hex())
    print("   Секреты совпадают (CT-сравнение):", ct_compare_bytes(alice_shared, bob_shared))


if __name__ == "__main__":
    main()