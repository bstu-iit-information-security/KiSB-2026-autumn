"""
Точка входа для демонстрации и тестирования лабораторной работы №4 (вариант 8).
Кривая Эдвардса Ed25519, протокол ECDH и ЭЦП EdDSA с Constant-time защитой.
Запуск: python main.py
"""

import ed25519_curve
import crypto_protocols


def main() -> None:
    print("=== 1. Проверка параметров кривой Ed25519 ===")
    print("BASE_POINT on curve:", ed25519_curve.is_on_curve(ed25519_curve.BASE_POINT))

    # Секретные ключи (сырой Hex, 256 бит)
    alice_hex = "9D61B19DEFFD5A60BA844AF492EC2CC44449C5697B326919703BAC031CAE7F60"
    bob_hex   = "4CCD089B28FF96DA9DB6C346EC114E0F5B8A319F35ABA624DA8CF6ED4FB8A6FB"

    d_a, q_a = crypto_protocols.generate_keypair(alice_hex)
    d_b, q_b = crypto_protocols.generate_keypair(bob_hex)

    print("\n=== 2. Протокол согласования ключей ECDH ===")
    k_a = crypto_protocols.ecdh_shared_secret(d_a, q_b)
    k_b = crypto_protocols.ecdh_shared_secret(d_b, q_a)
    ka_x, ka_y = ed25519_curve.to_affine(k_a)
    kb_x, kb_y = ed25519_curve.to_affine(k_b)

    print(f"Общий секрет K_A.x (Алиса): {ka_x:064X}")
    print(f"Общий секрет K_B.x (Боб)  : {kb_x:064X}")
    print("Совпадение ECDH           :", (ka_x, ka_y) == (kb_x, kb_y))

    print("\n=== 3. Электронная цифровая подпись EdDSA (Ed25519) ===")
    msg = bytes.fromhex("4272657374537461746554656368556E695F4C6162345F56617238")
    r_pt, s_val = crypto_protocols.eddsa_sign(msg, d_a, q_a)
    rx, ry = ed25519_curve.to_affine(r_pt)

    print(f"Сообщение (Hex): {msg.hex().upper()}")
    print(f"R.x            : {rx:064X}")
    print(f"R.y            : {ry:064X}")
    print(f"S              : {s_val:064X}")
    print("Проверка корректной подписи             :",
          crypto_protocols.eddsa_verify(msg, (r_pt, s_val), q_a))

    # Преднамеренное искажение одного байта в параметре S
    s_bad = s_val ^ 0xFF
    print("Проверка при искажении 1 байта S (^0xFF):",
          crypto_protocols.eddsa_verify(msg, (r_pt, s_bad), q_a))


if __name__ == "__main__":
    main()