
import random
import math
from collections import Counter


# ==================================================
# ЧАСТЬ 1. ЛАБОРАТОРНАЯ РАБОТА №5
# Аддитивный генератор псевдослучайных чисел
# Вариант 8
# ==================================================

N = 30
X0, X1 = 1, 1


def additive_generator(length, x0=X0, x1=X1, modulus=N):
    """Генерирует последовательность аддитивным методом."""

    if length <= 0:
        return []

    if length == 1:
        return [x0 % modulus]

    result = [x0 % modulus, x1 % modulus]

    while len(result) < length:
        next_value = (result[-1] + result[-2]) % modulus
        result.append(next_value)

    return result[:length]


def find_period(x0, x1, modulus=N):
    """Находит период последовательности."""

    start = (x0 % modulus, x1 % modulus)
    state = start
    seen = {}
    step = 0

    while state not in seen:
        seen[state] = step

        a, b = state
        state = (b, (a + b) % modulus)

        step += 1

    return step - seen[state]


def chi_square_uniformity(sequence, alphabet_size):
    """Проверяет равномерность распределения."""

    counts = Counter(sequence)
    expected = len(sequence) / alphabet_size

    statistic = sum(
        (counts[i] - expected) ** 2 / expected
        for i in range(alphabet_size)
    )

    return counts, expected, statistic


# ==================================================
# ЧАСТЬ 2. ЛАБОРАТОРНАЯ РАБОТА №6
# Тестирование чисел на простоту
# Малая теорема Ферма
# Вариант 8
# ==================================================


def small_primes(limit=256):
    """Находит малые простые числа методом Эратосфена."""

    sieve = [True] * (limit + 1)
    sieve[0] = False
    sieve[1] = False

    for p in range(2, int(limit ** 0.5) + 1):
        if sieve[p]:
            for multiple in range(p * p, limit + 1, p):
                sieve[multiple] = False

    return [
        i for i in range(limit + 1)
        if sieve[i]
    ]


SMALL_PRIMES = small_primes(256)


def passes_small_prime_filter(n):
    """Проверяет делимость на малые простые числа."""

    for p in SMALL_PRIMES:

        if n == p:
            return True

        if n % p == 0:
            return False

    return True


def fermat_test(n, rounds=5):
    """Проверяет число с помощью теста Ферма."""

    if n < 2:
        return False, []

    if n in (2, 3):
        return True, []

    if n % 2 == 0:
        return False, []

    bases = []

    for _ in range(rounds):

        a = random.randrange(2, n - 1)
        bases.append(a)

        if math.gcd(a, n) != 1:
            return False, bases

        if pow(a, n - 1, n) != 1:
            return False, bases

    return True, bases


def generate_m_bit_probable_prime(bits, rounds=5):
    """Генерирует вероятно простое число заданной разрядности."""

    if bits < 2:
        raise ValueError("Разрядность должна быть не меньше 2.")

    attempts = 0

    while True:

        attempts += 1

        # Генерация случайного числа
        candidate = random.getrandbits(bits)

        # Установка старшего бита
        candidate |= (1 << (bits - 1))

        # Установка младшего бита
        candidate |= 1

        # Проверка на делимость
        if not passes_small_prime_filter(candidate):
            continue

        # Проверка тестом Ферма
        probable, bases = fermat_test(candidate, rounds)

        if probable:
            return candidate, attempts, bases


# ==================================================
# ГЛАВНАЯ ФУНКЦИЯ ПРОГРАММЫ
# ==================================================


def main():

    print("=" * 55)
    print("ЧАСТЬ 1. АДДИТИВНЫЙ ГЕНЕРАТОР")
    print("=" * 55)

    period = find_period(X0, X1)

    print(f"Модуль N: {N}")
    print(f"Начальное значение X0: {X0}")
    print(f"Начальное значение X1: {X1}")
    print(f"Период генератора: {period}")

    sequence = additive_generator(period)

    print("\nСгенерированная последовательность:")
    print(sequence)

    counts, expected, chi2 = chi_square_uniformity(
        sequence, N
    )

    print("\nЧастоты появления чисел от 0 до 29:")

    for i in range(N):
        print(f"{i:2}: {counts[i]}")

    print(f"\nОжидаемая частота: {expected:.2f}")
    print(f"Статистика хи-квадрат: {chi2:.4f}")

    critical_value = 42.56

    print(f"Критическое значение: {critical_value}")

    if chi2 < critical_value:
        print("Гипотеза о равномерности не отвергается.")
    else:
        print("Гипотеза о равномерности отвергается.")

    print("\n" + "=" * 55)
    print("ЧАСТЬ 2. ТЕСТ ФЕРМА")
    print("=" * 55)

    bits = int(input(
        "\nВведите разрядность генерируемого числа (например, 16): "
    ))

    number, attempts, bases = generate_m_bit_probable_prime(
        bits, rounds=5
    )

    print("\nРезультаты генерации:")
    print(f"Разрядность числа: {bits}")
    print(f"Найденное число: {number}")
    print(f"Количество попыток: {attempts}")
    print(f"Основания теста Ферма: {bases}")

    print("\nЧисло прошло 5 раундов теста Ферма.")
    print("Результат: вероятно простое число.")

    print("=" * 55)
    print("ВЫПОЛНЕНИЕ ПРОГРАММЫ ЗАВЕРШЕНО")
    print("=" * 55)


# ==================================================
# ЗАПУСК ПРОГРАММЫ
# ==================================================

if __name__ == "__main__":
    main()
