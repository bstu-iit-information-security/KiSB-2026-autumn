"""Прогон ошибок через декодеры, подсчёт статистики, замеры."""
from __future__ import annotations
import time, tracemalloc
from experiments.error_generator import all_errors
from utils import xor

def stats_for_decoder(decoder_fn, code_word, original_message, n, t_max):
    result = {}
    for t in range(1, t_max + 1):
        errors = all_errors(n, t)
        detected = 0
        corrected = 0
        t0 = time.perf_counter()
        
        for e in errors:
            received = xor(code_word, e)
            decoded, ok = decoder_fn(received)
            
            # Декодер может вернуть 10 бит (если это смежные классы) или 6 бит.
            # Нам нужны только первые 6 бит, которые являются исходным сообщением.
            # Но в треугольном коде информация "размазана", поэтому мы сравниваем
            # декодированное сообщение с оригиналом.
            
            # Проверяем, совпадает ли декодированное с оригиналом
            if decoded == original_message:
                corrected += 1
            else:
                detected += 1
                
        dt = time.perf_counter() - t0
        result[t] = {
            "total": len(errors),
            "detected": detected,
            "corrected": corrected,
            "avg_time_ms": round(dt * 1000 / max(len(errors), 1), 4),
        }
    return result

def measure_memory(fn, *args):
    tracemalloc.start()
    fn(*args)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak