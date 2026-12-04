import argparse
from collections import Counter
from math import gcd
from random import SystemRandom
from time import perf_counter

POLYNOMIALS = (0b10001111, 0b10000011, 0b10001001)
SELECTOR = 0b100101  # x^5 + x^2 + 1


class LFSR:
    def __init__(self, polynomial, seed):
        self.taps = polynomial ^ (1 << (polynomial.bit_length() - 1))
        self.top = polynomial.bit_length() - 2
        if not 0 < seed < (1 << (self.top + 1)):
            raise ValueError("Начальное состояние регистра должно быть ненулевым")
        self.state = seed

    def bit(self):
        value = self.state & 1
        feedback = (self.state & self.taps).bit_count() & 1
        self.state = (self.state >> 1) | (feedback << self.top)
        return value


class Shrinking:
    def __init__(self, polynomial, seed=1):
        self.data = LFSR(polynomial, seed)
        self.selector = LFSR(SELECTOR, 1)

    def bit(self):
        while True:
            value = self.data.bit()
            if self.selector.bit():
                return value

    def bits(self, length):
        for _ in range(length):
            yield self.bit()

    def integer(self, length):
        value = 0
        for bit in self.bits(length):
            value = (value << 1) | bit
        return value


def cycle(polynomial, seed):
    generator = Shrinking(polynomial, seed)
    output = []
    while True:
        value = generator.data.bit()
        if generator.selector.bit():
            output.append(value)
        if (generator.data.state, generator.selector.state) == (seed, 1):
            break
    period = next(
        size for size in range(1, len(output) + 1)
        if len(output) % size == 0
        and output == output[:size] * (len(output) // size)
    )
    return output[:period]


def register_period(polynomial, seed):
    register = LFSR(polynomial, seed)
    period = 1
    register.bit()
    while register.state != seed:
        register.bit()
        period += 1
    return period


def small_primes(limit):
    sieve = [True] * (limit + 1)
    sieve[:2] = [False, False]
    for number in range(2, limit + 1):
        if sieve[number]:
            yield number
            for multiple in range(number * number, limit + 1, number):
                sieve[multiple] = False


SMALL_PRIMES = tuple(small_primes(2000))


def lehmann(n, rounds=32):
    if n < 2:
        return "составное или меньше 2"
    if n in (2, 3):
        return "простое"
    if n % 2 == 0:
        return "составное"
    rng = SystemRandom()
    saw_minus_one = False
    for _ in range(rounds):
        base = rng.randrange(1, n)
        if gcd(base, n) != 1:
            return "составное"
        value = pow(base, (n - 1) // 2, n)
        if value not in (1, n - 1):
            return "составное"
        saw_minus_one |= value == n - 1
    return "вероятно простое" if saw_minus_one else "неопределённо"


def search(bits, rounds, attempts):
    generator = Shrinking(POLYNOMIALS[1])
    counts = Counter()
    start = perf_counter()
    for attempt in range(1, attempts + 1):
        candidate = generator.integer(bits) | (1 << (bits - 1)) | 1
        if any(candidate != p and candidate % p == 0 for p in SMALL_PRIMES):
            counts["просеивание"] += 1
            continue
        result = lehmann(candidate, rounds)
        counts[result] += 1
        if result in ("простое", "вероятно простое"):
            print(f"n={candidate}, бит={candidate.bit_length()}, результат={result}")
            break
    else:
        print("Лимит попыток исчерпан")
    print(f"попыток={attempt}, отсеяно делением={counts['просеивание']}, "
          f"отсеяно тестом={counts['составное']}, "
          f"неопределённых={counts['неопределённо']}, "
          f"время={perf_counter() - start:.6f} с")


def main():
    parser = argparse.ArgumentParser(description="Лабораторная №1, вариант 2")
    sub = parser.add_subparsers(dest="command", required=True)
    stats = sub.add_parser("stats")
    stats.add_argument("length", type=int)
    sequence = sub.add_parser("sequence")
    sequence.add_argument("length", type=int)
    sequence.add_argument("--case", type=int, choices=(1, 2, 3), default=2)
    prime = sub.add_parser("prime")
    prime.add_argument("bits", type=int)
    prime.add_argument("--rounds", type=int, default=32)
    prime.add_argument("--attempts", type=int, default=10000)
    args = parser.parse_args()
    if args.command == "prime":
        if args.bits < 2 or args.rounds < 1 or args.attempts < 1:
            parser.error("Нужно минимум 2 бита, 1 раунд и 1 попытка")
        search(args.bits, args.rounds, args.attempts)
        return
    if args.length < 1:
        parser.error("Длина должна быть положительной")
    if args.command == "sequence":
        print("".join(map(str, Shrinking(POLYNOMIALS[args.case - 1]).bits(args.length))))
        return
    for case, polynomial in enumerate(POLYNOMIALS, 1):
        ones = sum(Shrinking(polynomial).bits(args.length))
        zeros = args.length - ones
        chi_squared = (ones - zeros) ** 2 / args.length
        print(f"{case}: G1={register_period(polynomial, 1)}, "
              f"T={len(cycle(polynomial, 1))}, 0={zeros}, 1={ones}, "
              f"χ²={chi_squared:.4f}")


if __name__ == "__main__":
    main()
