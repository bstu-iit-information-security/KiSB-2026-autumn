"""Demonstrate ECDH, signing and rejection of a modified signature."""
from secrets import randbelow

from curve import Q
from protocols import public_key, shared_secret, sign, verify

# RFC 6986 §10.1: message and Streebog-256 digest in the RFC order.
MESSAGE = bytes.fromhex("32313039383736353433323130393837"
                        "36353433323130393837363534333231"
                        "30393837363534333231303938373635"
                        "343332313039383736353433323130")
MESSAGE_DIGEST = bytes.fromhex("00557BE5E584FD52A449B16B0251D05D"
                               "27F94AB76CBAA6DA890B59D8EF1E159D")


def main():
    alice_private = randbelow(Q - 1) + 1
    bob_private = randbelow(Q - 1) + 1
    alice = public_key(alice_private)
    bob = public_key(bob_private)
    alice_secret = shared_secret(alice_private, *bob)
    bob_secret = shared_secret(bob_private, *alice)

    print(f"Сообщение: {MESSAGE.hex()}")
    print(f"Стрибог-256: {MESSAGE_DIGEST.hex()}")
    print(f"Открытый ключ Алисы: {alice[0]:064x} {alice[1]:064x}")
    print(f"Открытый ключ Боба:  {bob[0]:064x} {bob[1]:064x}")
    print(f"ECDH Alice: {alice_secret:064x}")
    print(f"ECDH Bob:   {bob_secret:064x}")

    r, s = sign(MESSAGE_DIGEST, alice_private)
    valid = verify(MESSAGE_DIGEST, *alice, r, s)
    tampered_valid = verify(MESSAGE_DIGEST, *alice, r, s ^ 1)
    print(f"Подпись r: {r:064x}")
    print(f"Подпись s: {s:064x}")
    print(f"Проверка подписи: {'OK' if valid else 'INVALID'}")
    print(f"После изменения байта s: {'OK' if tampered_valid else 'INVALID'}")
    return int(alice_secret != bob_secret or not valid or tampered_valid)


if __name__ == "__main__":
    raise SystemExit(main())
