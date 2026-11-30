# КиСБ, лабораторная №4, вариант 4

EdDSA (Ed25519), кривая Эдвардса, проективные координаты, branchless CSWAP в лестнице Монтгомери.

## Структура
- `src/curve.py` модуль 1: параметры, `Point(X, Y, Z)`, единая формула сложения
- `src/protocol.py` модуль 2: ECDH и EdDSA
- `src/ct.py` модуль 3: CSWAP, лестница Монтгомери, сравнение точек
- `src/main.py` демонстрация и CLI
- `src/test_lab4.py` тесты (векторы RFC 8032)
- `results/demo.txt` вывод демонстрации

## Запуск (Python 3.10+, внешних библиотек нет)
```
cd src
python main.py
python -m unittest -v test_lab4
```
