#!/usr/bin/env python3
# Лабораторная работа №1, вариант 8
# Часть 1: аддитивный генератор, N = 30
# Часть 2: проверка простоты по малой теореме Ферма

import argparse
import math
import random
from collections import Counter


class AdditiveGenerator:
    """Аддитивный генератор: x[i+1] = (x[i] + x[i-1]) mod N."""
    def __init__(self, x0=0, x1=1, modulus=30):
        if modulus < 2:
            raise ValueError("Модуль должен быть не меньше 2")
        self.modulus = modulus
        self.prev = x0 % modulus
        self.curr = x1 % modulus

    def next(self):
        value = self.prev
        self.prev, self.curr = self.curr, (self.prev + self.curr) % self.modulus
        return value

    def generate(self, length):
        return [self.next() for _ in range(length)]


def find_period(x0, x1, modulus=30):
    """Возвращает длину предпериода и периода последовательности."""
    seen = {}
    state = (x0 % modulus, x1 % modulus)
    index = 0
    while state not in seen:
        seen[state] = index
        state = (state[1], (state[0] + state[1]) % modulus)
        index += 1
    return seen[state], index - seen[state]


def find_best_parameters(modulus=30):
    best = []
    max_period = 0
    for x0 in range(modulus):
        for x1 in range(modulus):
            mu, period = find_period(x0, x1, modulus)
            if period > max_period:
                max_period = period
                best = [(x0, x1, mu, period)]
            elif period == max_period:
                best.append((x0, x1, mu, period))
    return max_period, best


def frequency_test(sequence, modulus=30):
    counts = Counter(sequence)
    expected = len(sequence) / modulus
    chi2 = sum((counts.get(i, 0) - expected) ** 2 / expected
               for i in range(modulus))
    return counts, chi2


def fermat_test(n, rounds=5, rng=None):
    """Вероятностный тест Ферма. True означает 'вероятно простое'."""
    if n < 2:
        return False
    small_primes = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small_primes:
        if n == p:
            return True
        if n % p == 0:
            return False
    if n % 2 == 0:
        return False
    rng = rng or random.Random()
    for _ in range(rounds):
        a = rng.randrange(2, n - 1)
        if math.gcd(a, n) != 1:
            return False
        if pow(a, n - 1, n) != 1:
            return False
    return True


def trial_division(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def candidate_from_generator(generator, bits):
    value = 0
    while value.bit_length() < bits:
        value = value * generator.modulus + generator.next()
    mask = (1 << bits) - 1
    return (value & mask) | (1 << (bits - 1)) | 1


def generate_prime(bits=32, rounds=5, seed=8):
    rng = random.Random(seed)
    generator = AdditiveGenerator(0, 1, 30)
    candidate = candidate_from_generator(generator, bits)
    attempts = 0
    while attempts < 100000:
        attempts += 1
        candidate |= 1
        if fermat_test(candidate, rounds, rng):
            return candidate, attempts
        candidate += 2
        if candidate.bit_length() != bits:
            candidate = candidate_from_generator(generator, bits)
    raise RuntimeError("Не удалось найти кандидата за установленное число попыток")


def main():
    parser = argparse.ArgumentParser(description="Лабораторная работа №1, вариант 8")
    parser.add_argument("--length", type=int, default=6000)
    parser.add_argument("--bits", type=int, default=32)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=8)
    args = parser.parse_args()

    modulus = 30
    max_period, best = find_best_parameters(modulus)
    x0, x1, mu, period = best[0]
    print("Лабораторная работа №1, вариант 8")
    print("Генератор: аддитивный")
    print(f"N = {modulus}")
    print(f"Максимальный период = {max_period}")
    print(f"Выбранные начальные значения: x0 = {x0}, x1 = {x1}")
    print("Первые 20 значений:",
          AdditiveGenerator(x0, x1, modulus).generate(20))

    sequence = AdditiveGenerator(x0, x1, modulus).generate(args.length)
    counts, chi2 = frequency_test(sequence, modulus)
    print(f"\\nСтатистика для L = {args.length}")
    print(f"Заполненность алфавита: {sum(counts.get(i, 0) > 0 for i in range(modulus))}/{modulus}")
    print(f"Критерий хи-квадрат: {chi2:.2f}")
    print("Частоты:", " ".join(f"{i}:{counts.get(i, 0)}" for i in range(modulus)))

    print("\\nПроверка теста Ферма:")
    for number in (2, 3, 17, 97, 91, 221, 561):
        result = fermat_test(number, args.rounds, random.Random(args.seed))
        print(f"n={number}: {'вероятно простое' if result else 'составное'} "
              f"(контроль перебором: {'простое' if trial_division(number) else 'составное'})")

    prime, attempts = generate_prime(args.bits, args.rounds, args.seed)
    print("\\nГенерация простого числа")
    print(f"Разрядность: {args.bits} бит")
    print(f"Найденное число: {prime}")
    print(f"Количество попыток: {attempts}")
    print(f"Независимая проверка делением: {'OK' if trial_division(prime) else 'ERROR'}")


if __name__ == "__main__":
    main()
