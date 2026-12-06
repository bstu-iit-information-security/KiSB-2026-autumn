# Лабораторная работа №3 · Вариант 2

**Дисциплина:** Криптография и сетевая безопасность
**Выполнил:** Батулин Михаил, студент 4 курса, группа АС 66

## Цель и задание

Реализовать блочный шифр «БелТ» (СТБ 34.101.31) на Python, обработку сообщений в режимах ECB и CTR, дополнение PKCS#7 для ECB и обработку неполного блока в CTR.

## 1. Блочный шифр

Блок длиной 16 байт интерпретируется как четыре 32-битных слова в порядке little-endian. Ключ из восьми таких слов повторяется семь раз, образуя 56 подключей. Восемь раундов используют по семь подключей. В функции Gᵣ четыре байта независимо подставляются через таблицу H, после чего выполняется циклический поворот слова на r бит влево.

Для раунда i и подключей k₁…k₇ вычисления идут по порядку. Все сложения и вычитания слов выполняются по модулю 2³².

```text
b ← b XOR G₅(a+k₁)
c ← c XOR G₂₁(d+k₂)
a ← a − G₁₃(b+k₃)
e ← G₂₁(b+c+k₄) XOR i
b ← b+e
c ← c−e
d ← d+G₁₃(c+k₅)
b ← b XOR G₂₁(a+k₆)
c ← c XOR G₅(d+k₇)
(a,b,c,d) ← (b,d,a,c)
```

Выход после восьми раундов записывается в порядке (b,d,a,c). Расшифрование отменяет операции в обратном порядке. Сумма b+c сохраняется при прибавлении e и вычитании e, поэтому e можно восстановить по обновлённым словам.

## 2. Режимы и структура программы

В ECB каждый блок шифруется независимо. PKCS#7 добавляет k = 16 − (L mod 16) байтов со значением k. При снятии дополнения проверяются длина и значения всех байтов хвоста.

В CTR каждый блок складывается по XOR с Eₖ(Tᵢ), где Tᵢ — начальный 128-битный счётчик плюс i, в big-endian. Та же операция восстанавливает исходное сообщение. Для последнего неполного блока используется соответствующий префикс гаммы. Переполнение счётчика отклоняется. Это обобщённый режим CTR из задания. Порядок формирования гаммы в отдельном режиме belt-ctr стандарта отличается. Для одного ключа диапазоны счётчика не должны пересекаться.

Модуль `belt.py` реализует только блочный примитив, `modes.py` использует его для ECB, CTR и PKCS#7, `lab3.py` принимает файлы и hex-параметры, `selftest.py` содержит проверки.

## 3. Проверка

| Вход, байт | ECB, байт | CTR, байт |
|---:|---:|---:|
| 0 | 16 | 0 |
| 5 | 16 | 5 |
| 16 | 32 | 16 |
| 17 | 32 | 17 |
| 23 | 32 | 23 |
| 256 | 272 | 256 |

Для всех входов, включая строку UTF-8, расшифрование восстановило исходные байты. Три полных блока совпали с контрольными значениями из таблицы А.9. Проверены перенос счётчика 0xFE → 0xFF → 0x0100 и восемь некорректных входов. В файле из 16 одинаковых блоков ECB дал один уникальный блок шифротекста без учёта блока дополнения, CTR дал 16.

![Исходное изображение, ECB и CTR. Заголовки файла исключены из шифрования, пиксельные данные обработаны побайтно.](patterns.png)

## Ключевые листинги

```python
def encrypt_block(pt_block, key):
    return Belt(key).encrypt_block(pt_block)
```

```python
def pad(data):
    count = BLOCK_SIZE - len(data) % BLOCK_SIZE
    return data + bytes([count]) * count
```

```python
def unpad(data):
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("Некорректная длина данных PKCS#7")
    count = data[-1]
    if not 1 <= count <= BLOCK_SIZE or data[-count:] != bytes([count]) * count:
        raise ValueError("Некорректное дополнение PKCS#7")
    return data[:-count]
```

```python
def ecb_encrypt(data, key):
    cipher = Belt(key)
    return b"".join(cipher.encrypt_block(block) for block in blocks(pad(data)))
```

```python
def ecb_decrypt(data, key):
    if not data or len(data) % BLOCK_SIZE:
        raise ValueError("Шифротекст ECB должен содержать целые блоки")
    cipher = Belt(key)
    return unpad(b"".join(cipher.decrypt_block(block) for block in blocks(data)))
```

```python
def ctr(data, key, initial_counter):
    if len(initial_counter) != BLOCK_SIZE:
        raise ValueError("Начальное значение счётчика должно занимать 16 байт")
    cipher = Belt(key)
    number = int.from_bytes(initial_counter, "big")
    count = (len(data) + BLOCK_SIZE - 1) // BLOCK_SIZE
    if number + count > 1 << 128:
        raise ValueError("Диапазон 128-битного счётчика исчерпан")
    output = bytearray()
    for offset, block in enumerate(blocks(data)):
        stream = cipher.encrypt_block((number + offset).to_bytes(BLOCK_SIZE, "big"))
        output.extend(a ^ b for a, b in zip(block, stream))
    return bytes(output)
```

## Лог проверки

```text
БелТ: три контрольных блока совпали с таблицей А.9 (в обе стороны)
Длина входа, байт | ECB, байт | CTR, байт
0 | 16 | 0
5 | 16 | 5
16 | 32 | 16
17 | 32 | 17
23 | 32 | 23
256 | 272 | 256
Перенос счётчика FE → FF → 0100, отклонение 8 неверных входов: OK
Повторяющийся вход, 16 блоков: ECB 1 уникальный, CTR 16 уникальных
```

Запуск из корня репозитория: `python lab3/src/selftest.py`.

[Методичка курса](https://github.com/bstu-iit-information-security/KiSB-2026-autumn/blob/main/lab3/theory.md)

[Контрольные векторы «БелТ»](https://github.com/agievich/bee2/blob/master/test/crypto/belt_test.c)
