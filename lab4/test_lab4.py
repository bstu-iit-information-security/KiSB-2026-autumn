"""Автоматические тесты стандартной библиотеки unittest."""

import unittest

if __package__:
    from .constant_time import conditional_swap, montgomery_ladder
    from .ec_algebra import Point, SECP256K1, is_on_curve, point_add, point_double
    from .protocols import ecdh_shared_secret, generate_keypair, sign_stb_style, verify_stb_style
    from .protocols import Signature
else:  # Поддержка запуска обнаружения тестов из самого каталога проекта.
    from constant_time import conditional_swap, montgomery_ladder
    from ec_algebra import Point, SECP256K1, is_on_curve, point_add, point_double
    from protocols import ecdh_shared_secret, generate_keypair, sign_stb_style, verify_stb_style
    from protocols import Signature


class Variant1Tests(unittest.TestCase):
    def test_базовая_точка_и_закон_группы(self):
        g = Point(SECP256K1.gx, SECP256K1.gy)
        self.assertTrue(is_on_curve(SECP256K1, g))
        self.assertEqual(point_add(SECP256K1, g, Point.zero()), g)
        self.assertEqual(
            point_add(SECP256K1, g, point_add(SECP256K1, g, Point.zero())),
            point_double(SECP256K1, g),
        )
        self.assertTrue(montgomery_ladder(SECP256K1, SECP256K1.n, g).infinity)

    def test_лестница_совпадает_с_повторным_сложением(self):
        g = Point(SECP256K1.gx, SECP256K1.gy)
        expected = Point.zero()
        for scalar in range(16):
            self.assertEqual(montgomery_ladder(SECP256K1, scalar, g), expected)
            expected = point_add(SECP256K1, expected, g)

    def test_условный_обмен(self):
        p = Point(SECP256K1.gx, SECP256K1.gy)
        q = Point.zero()
        self.assertEqual(conditional_swap(0, p, q), (p, q))
        self.assertEqual(conditional_swap(1, p, q), (q, p))

    def test_обмен_ключами_ecdh(self):
        # Фиксированные секреты допустимы в тестах для воспроизводимости результата.
        alice = generate_keypair(SECP256K1, 0x123456789ABCDEF)
        bob = generate_keypair(SECP256K1, 0x23456789ABCDEF1)
        self.assertEqual(
            ecdh_shared_secret(SECP256K1, alice.private, bob.public),
            ecdh_shared_secret(SECP256K1, bob.private, alice.public),
        )

    def test_подпись_проверка_и_искажение(self):
        # Фиксированный секрет используется только для воспроизводимости теста.
        key = generate_keypair(SECP256K1, 0x123456789ABCDEF)
        message = b"test message"
        signature = sign_stb_style(SECP256K1, key.private, message)
        self.assertTrue(verify_stb_style(SECP256K1, key.public, message, signature))
        self.assertFalse(verify_stb_style(SECP256K1, key.public, message + b"!", signature))

        # Дополнительно искажаем один байт параметра s и проверяем отказ.
        width = (SECP256K1.p.bit_length() + 7) // 8
        s_bytes = bytearray(signature.s.to_bytes(width, "big"))
        s_bytes[-1] ^= 0x01
        changed_signature = Signature(signature.r, int.from_bytes(s_bytes, "big"))
        self.assertFalse(verify_stb_style(SECP256K1, key.public, message, changed_signature))


if __name__ == "__main__":
    unittest.main(verbosity=2)
