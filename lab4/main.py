"""Запуск демонстрации варианта 1: ECDH и создание/проверка подписи."""

if __package__:
    from .ec_algebra import SECP256K1, format_point
    from .protocols import (
        ecdh_shared_secret,
        generate_keypair,
        sign_stb_style,
        verify_stb_style,
    )
else:  # Поддержка запуска командой python main.py из каталога проекта.
    from ec_algebra import SECP256K1, format_point
    from protocols import (
        ecdh_shared_secret,
        generate_keypair,
        sign_stb_style,
        verify_stb_style,
    )


def run_demo() -> None:
    curve = SECP256K1
    width = (curve.p.bit_length() + 7) // 8

    print("=== Лабораторная работа № 4 / Вариант 1 ===")
    print(f"Кривая: {curve.name}")
    print(f"p = {curve.p:064x}")
    print(f"a = {curve.a:064x}")
    print(f"b = {curve.b:064x}")
    print(f"q = {curve.n:064x}\n")

    # Секретные ключи генерируются при каждом запуске и не заданы в main.py.
    alice = generate_keypair(curve)
    bob = generate_keypair(curve)

    print("--- Протокол ECDH ---")
    print("Открытый ключ Алисы:")
    print(format_point(alice.public, width))
    print("Открытый ключ Боба:")
    print(format_point(bob.public, width))

    alice_secret = ecdh_shared_secret(curve, alice.private, bob.public)
    bob_secret = ecdh_shared_secret(curve, bob.private, alice.public)
    print(f"Общий секрет Алисы (x) = {alice_secret.hex()}")
    print(f"Общий секрет Боба (x)  = {bob_secret.hex()}")
    print(f"Общие секреты совпадают: {'да' if alice_secret == bob_secret else 'нет'}\n")
    assert alice_secret == bob_secret, "Общие секреты ECDH не совпали"

    print("--- Электронная подпись по формулам СТБ 34.101.45 из методички ---")
    message = "Лабораторная работа № 4, вариант 1: ECDH и электронная подпись.".encode("utf-8")
    signature = sign_stb_style(curve, alice.private, message)
    print(f"Сообщение (шестнадцатеричный вид) = {message.hex()}")
    print(f"r = {signature.r:064x}")
    print(f"s = {signature.s:064x}")
    valid = verify_stb_style(curve, alice.public, message, signature)
    print(f"Подпись действительна: {'да' if valid else 'нет'}")
    assert valid, "Проверка исходной подписи завершилась неудачно"

    # Изменяем один байт параметра s и проверяем отклонение подписи.
    s_bytes = bytearray(signature.s.to_bytes(width, "big"))
    s_bytes[-1] ^= 0x01
    corrupted_s = int.from_bytes(s_bytes, "big")
    corrupted = type(signature)(signature.r, corrupted_s)
    corrupted_valid = verify_stb_style(curve, alice.public, message, corrupted)
    print(f"Изменённое значение s = {corrupted_s:064x}")
    print(f"Изменённая подпись действительна: {'да' if corrupted_valid else 'нет'}")
    assert not corrupted_valid, "Изменённая подпись не была отклонена"

    print("\nВсе демонстрационные проверки успешно завершены.")
    print("Примечание: Python-реализация учебная и не имеет гарантии постоянного времени выполнения.")


if __name__ == "__main__":
    run_demo()
