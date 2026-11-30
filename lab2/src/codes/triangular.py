"""Треугольный код (вариант 4)."""
from utils import parity

class TriangularCode:
    def __init__(self, k: int = 6):
        self.k = k
        self.r = 3  # Для k=6 треугольник имеет 3 строки
        self.n = k + self.r + 1  # 6 + 3 + 1 = 10

    def encode(self, message: list[int]) -> list[int]:
        """Кодирование точно как в методичке."""
        assert len(message) == self.k
        
        # Разбиваем сообщение на строки: 3 бита, 2 бита, 1 бит
        row0 = message[0:3]
        row1 = message[3:5]
        row2 = message[5:6]
        
        # Считаем проверки на четность для каждой строки
        p0 = parity(row0)
        p1 = parity(row1)
        p2 = parity(row2)
        
        # Общая проверка (по диагонали - первый элемент каждой строки)
        p_total = row0[0] ^ row1[0] ^ row2[0]
        
        # Формируем кодовое слово
        return row0 + [p0] + row1 + [p1] + row2 + [p2] + [p_total]

    def decode(self, received: list[int]) -> tuple[list[int], bool]:
        """Возвращает (исправленное сообщение, флаг успеха)."""
        assert len(received) == self.n
        
        # Распаковываем обратно
        row0 = received[0:3]
        p0 = received[3]
        row1 = received[4:6]
        p1 = received[6]
        row2 = received[7:8]
        p2 = received[8]
        p_total = received[9]
        
        # Считаем синдромы (несовпадения)
        s0 = p0 ^ parity(row0)
        s1 = p1 ^ parity(row1)
        s2 = p2 ^ parity(row2)
        s_total = p_total ^ (row0[0] ^ row1[0] ^ row2[0])
        
        # Если все синдромы 0 - ошибок нет
        if s0 == 0 and s1 == 0 and s2 == 0 and s_total == 0:
            return row0 + row1 + row2, True
            
        # ИСПРАВЛЕНИЕ ОДИНОЧНЫХ ОШИБОК
        # Ошибка в проверочном бите (не влияет на само сообщение)
        if s0 == 1 and s1 == 0 and s2 == 0 and s_total == 0:
            return row0 + row1 + row2, True # Сообщение верное
        if s1 == 1 and s0 == 0 and s2 == 0 and s_total == 0:
            return row0 + row1 + row2, True
        if s2 == 1 and s0 == 0 and s1 == 0 and s_total == 0:
            return row0 + row1 + row2, True
            
        # Ошибка в информационном бите (нарушает две проверки)
        if s_total == 1:
            if s0 == 1:
                row0[0] ^= 1 # Ошибка в row0[0]
                return row0 + row1 + row2, True
            if s1 == 1:
                row1[0] ^= 1 # Ошибка в row1[0]
                return row0 + row1 + row2, True
            if s2 == 1:
                row2[0] ^= 1 # Ошибка в row2[0]
                return row0 + row1 + row2, True
                
        # Ошибка в других битах строк (нарушает только проверку строки)
        if s0 == 1:
            row0[1] ^= 1 # Исправляем row0[1] или row0[2]
            if parity(row0) == p0: return row0 + row1 + row2, True
            row0[1] ^= 1
            row0[2] ^= 1
            return row0 + row1 + row2, True
        if s1 == 1:
            row1[1] ^= 1
            return row0 + row1 + row2, True

        # Кратные ошибки не исправляем
        return row0 + row1 + row2, False