
import argparse
import math
import random
import time
from collections import Counter

N = 15
B1 = [(3, 0), (3, 1), (3, 2)]
B2 = [(1, 1), (2, 1), (4, 3), (7, 2), (11, 4)]
BAD = [(3, 0)]


class Generator:
    def __init__(self, params=B1, x0=1, seed=42):
        if not params or not 0 <= x0 < N:
            raise ValueError('Некорректные параметры')
        self.params, self.x = params, x0
        self.selector = random.Random(seed)

    def next(self):
        a, b = self.selector.choice(self.params)
        self.x = (a * self.x + b) % N
        return self.x

    def sequence(self, length):
        if length < 0:
            raise ValueError('Отрицательная длина')
        return [self.next() for _ in range(length)]

    def below(self, bound):
        """Число в [0,bound), составленное из цифр генератора по основанию 15."""
        if bound <= 0:
            raise ValueError('Пустой диапазон')
        if bound == 1:
            return 0
        capacity = N
        digits = 1
        while capacity < bound:
            capacity *= N
            digits += 1
        cutoff = capacity - capacity % bound
        while True:
            value = 0
            for _ in range(digits):
                value = N * value + self.next()
            if value < cutoff:
                return value % bound


def full_cycle(params, start=0):
    """Поиск простого замкнутого пути через все N состояний (не период RNG)."""
    def visit(path, used):
        x = path[-1]
        if len(path) == N:
            return path + [start] if any((a*x+b)%N == start for a,b in params) else None
        for a,b in params:
            y = (a*x+b)%N
            if y not in used:
                found = visit(path+[y], used|{y})
                if found:
                    return found
        return None
    return visit([start], {start})


def statistics(seq):
    counts = Counter(seq)
    expected = len(seq)/N
    return [counts[i] for i in range(N)], sum((counts[i]-expected)**2/expected for i in range(N))


def small_primes(limit):
    return [n for n in range(2,limit+1) if all(n%d for d in range(2,math.isqrt(n)+1))]


SMALL = small_primes(256)


def trial(n):
    return n >= 2 and all(n%d for d in range(2,math.isqrt(n)+1))


def miller_rabin(n, rng, rounds=5):
    if n in (2, 3):
        return True
    if n < 2 or n%2 == 0:
        return False
    d, s = n-1, 0
    while d%2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = 2+rng.below(n-3)
        x = pow(a,d,n)
        if x in (1,n-1):
            continue
        for _ in range(s-1):
            x = x*x%n
            if x == n-1:
                break
        else:
            return False
    return True


def verify(cert):
    """Проверка сертификата независимо от генератора и Миллера—Рабина."""
    n = cert['n']
    if 'q' not in cert:
        return 2 <= n < 2**31 and trial(n)
    sub = cert['q']
    q, a = sub['n'], cert['a']
    F = q**3
    return (verify(sub) and n > 2 and (n-1)%(2*F)==0 and F*F > n
            and 1 < a < n and pow(a,n-1,n)==1
            and math.gcd(pow(a,(n-1)//q,n)-1,n)==1)


def mihailescu(m, rng, log, depth=0):
    """e=1/5, c=4, s=1, B=32. Достаточное условие Поклингтона."""
    if m < 2:
        raise ValueError('Разрядность должна быть не менее 2')
    start = time.perf_counter()
    record = dict(bits=m, depth=depth, candidates=0, sieve_rejected=0,
                  test_rejected=0, proof_rejected=0, batches=0)
    if m < 32:
        lo = 1 << (m-1)
        while True:
            n = lo | rng.below(lo) | 1
            record['candidates'] += 1
            if trial(n):
                cert = {'n':n}
                break
            record['test_rejected'] += 1
    else:
        # q имеет ceil(m/5) бит; F=q^3. Для m>=32 выполняется F>sqrt(n).
        sub = mihailescu((m+4)//5, rng, log, depth+1)
        q = sub['n']
        F = q**3
        assert F**5 > 2**m and F**5 < 2**(4*m) and F*F > 2**m
        # Строгие границы для t из методички при s=1.
        low = (1 << (m-2))//F + 1
        high = ((1 << (m-1))-1)//F - m
        if low > high:
            raise RuntimeError('Пустой интервал t')
        while True:
            t = low + rng.below(high-low+1)
            record['batches'] += 1
            for i in range(2):
                n = 2*F*(t+i)+1
                record['candidates'] += 1
                if any(n%p == 0 and n != p for p in SMALL):
                    record['sieve_rejected'] += 1
                    continue
                if not miller_rabin(n,rng):
                    record['test_rejected'] += 1
                    continue
                # Поклингтон: F полностью разложено, единственный простой делитель q.
                for _ in range(20):
                    a = 2+rng.below(n-3)
                    if pow(a,n-1,n)==1 and math.gcd(pow(a,(n-1)//q,n)-1,n)==1:
                        cert = {'n':n,'q':sub,'a':a}
                        break
                else:
                    record['proof_rejected'] += 1
                    continue
                break
            else:
                continue
            break
        record.update(F=F,q=q,t=t,i=i)
    assert n.bit_length() == m and verify(cert)
    record.update(prime=n, elapsed_ms=round((time.perf_counter()-start)*1000,3))
    log.append(record)
    return cert


def main():
    parser = argparse.ArgumentParser(description='Лабораторная работа №1, вариант 5')
    parser.add_argument('--bits', type=int, default=32)
    parser.add_argument('--length', type=int, default=6000)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    if args.bits < 2 or args.length < 1:
        parser.error('bits >= 2, length >= 1')

    print('Лабораторная работа №1, вариант 5')
    print('Конгруэнтный генератор со случайными параметрами, N = 15')
    for name, params in [('B1', B1), ('B2', B2), ('BAD', BAD)]:
        seq = Generator(params, seed=args.seed).sequence(args.length)
        counts, chi = statistics(seq)
        cycle = full_cycle(params)
        print(f'\n{name} = {params}')
        print('Цикл длины 15 возможен:', 'да' if cycle else 'нет')
        if cycle:
            print('Цикл:', *cycle)
        print('Первые 12 значений:', *seq[:12])
        print(f'L = {args.length}; покрытие: {sum(c > 0 for c in counts)/N:.1%}')
        print(f'Хи-квадрат = {chi:.2f}; критическое значение 23.685 (df=14)')
        print('Частоты:', ' '.join(f'{i}:{c}' for i, c in enumerate(counts)))

    print('\nПроверка простоты пробными делениями:')
    for n in (49, 97, 221):
        print(f'{n}: {"простое" if trial(n) else "составное"}')
    print('\nМетод Михалеску, e = 1/5')
    log = []
    cert = mihailescu(args.bits, Generator(B2, seed=args.seed + args.bits), log)
    n, row = cert['n'], log[-1]
    print(f'Разрядность: {n.bit_length()} бит')
    print(f'Найденное простое: {n}')
    print(f'Кандидатов: {row["candidates"]}')
    print(f'Отсеяно делением: {row["sieve_rejected"]}')
    print(f'Отсеяно тестом: {row["test_rejected"]}')
    print(f'Отсеяно проверкой доказательства: {row["proof_rejected"]}')
    print(f'Время: {row["elapsed_ms"]:.3f} мс')
    print('Сертификат простоты:', 'OK' if verify(cert) else 'ERROR')
    if args.bits <= 32:
        print('Независимая проверка:', 'OK' if trial(n) else 'ERROR')


if __name__ == '__main__':
    main()
