"""CLI: кодирование/декодирование + эксперименты."""
import json
from pathlib import Path
from codes.triangular import TriangularCode
from codes.rectangular import RectangularCode
from codes.coset_leader import CosetLeaderDecoder
from experiments.runner import stats_for_decoder, measure_memory
from utils import to_str

def demo_triangular():
    print("=== 1-2. Кодирование и декодирование (родной алгоритм) ===")
    code = TriangularCode(6)
    msg = [1, 1, 0, 1, 0, 1]
    cw = code.encode(msg)
    print(f"Сообщение:        {to_str(msg)}")
    print(f"Кодовое слово:    {to_str(cw)}  (n={code.n})")
    
    dec, ok = code.decode(cw)
    print(f"Декодировано:     {to_str(dec)}  ok={ok}")
    
    # Ошибка в 0-м бите (информационный)
    err = [0] * code.n; err[0] = 1
    bad = [a ^ b for a, b in zip(cw, err)]
    dec, ok = code.decode(bad)
    print(f"С 1 ошибкой:      {to_str(bad)} -> {to_str(dec)}  ok={ok}")

    # Ошибка в 3-м бите (проверочный)
    err = [0] * code.n; err[3] = 1
    bad = [a ^ b for a, b in zip(cw, err)]
    dec, ok = code.decode(bad)
    print(f"С 1 ошибкой в p0: {to_str(bad)} -> {to_str(dec)}  ok={ok}")

def run_experiments(outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)
    code = TriangularCode(6)
    msg = [1, 1, 0, 1, 0, 1]
    cw = code.encode(msg)

    all_cws = [code.encode(m) for m in _all_messages(code.k)]
    coset = CosetLeaderDecoder(all_cws)

    print("\n=== 3. Декодер по таблице смежных классов ===")
    def coset_decode(received):
        corrected, ok = coset.decode(received)
        # Возвращаем только информационные биты
        info = [corrected[0], corrected[1], corrected[2], corrected[4], corrected[5], corrected[7]]
        return info, ok
        
    stats_coset = stats_for_decoder(coset_decode, cw, msg, code.n, t_max=3)
    print(json.dumps(stats_coset, indent=2))
    (outdir / "coset_stats.json").write_text(json.dumps(stats_coset, indent=2))

    print("\n=== 4-5. Генерация ошибок и сравнение (Родной vs Смежные классы) ===")
    stats_tri = stats_for_decoder(code.decode, cw, msg, code.n, t_max=3)
    print("Родной декодер:")
    print(json.dumps(stats_tri, indent=2))
    (outdir / "triangular_stats.json").write_text(json.dumps(stats_tri, indent=2))

    print("\n=== Сравнение с прямоугольным итеративным кодом 3x2 ===")
    rect = RectangularCode(3, 2)
    rcw = rect.encode(msg)
    stats_rect = stats_for_decoder(rect.decode, rcw, msg, rect.n, t_max=3)
    print(json.dumps(stats_rect, indent=2))
    (outdir / "rectangular_stats.json").write_text(json.dumps(stats_rect, indent=2))

    print("\n=== 6. Время выполнения и объем памяти ===")
    peak = measure_memory(CosetLeaderDecoder, all_cws)
    print(f"Пиковая память для таблицы смежных классов: {peak / 1024:.1f} KiB")

def _all_messages(k: int):
    from itertools import product
    return [list(p) for p in product([0, 1], repeat=k)]

if __name__ == "__main__":
    demo_triangular()
    run_experiments(Path(__file__).resolve().parents[1] / "results")