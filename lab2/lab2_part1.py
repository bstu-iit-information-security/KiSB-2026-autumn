import random

def build_hamming(k, d_min=3):
    # r = ceil(log2(k + 1))
    r = 1
    while (1 << r) < (k + 1):
        r += 1

    # Подматрица P^T: столбцы веса 2, потом 3 и т.д.
    cols = []
    wt = 2
    while len(cols) < k and wt <= r:
        for num in range(1, 1 << r):
            bits = [(num >> (r - 1 - i)) & 1 for i in range(r)]
            if sum(bits) == wt:
                cols.append(bits)
                if len(cols) == k:
                    break
        wt += 1

    n = k + r
    H3 = [[0] * n for _ in range(r)]
    for j in range(k):
        for i in range(r):
            H3[i][j] = cols[j][i]
    for j in range(k, n):
        H3[j - k][j] = 1

    if d_min == 3:
        return H3, cols, r, n, None

    # d_min = 4: матрица (4.8) + приведение к каноническому виду (стр. 41)
    n4 = n + 1
    H4_raw = [[0] * n4 for _ in range(r + 1)]
    for i in range(r):
        for j in range(n):
            H4_raw[i][j] = H3[i][j]
    H4_raw[r][n] = 1
    for j in range(n4):
        H4_raw[r][j] = 1

    sum_rows = [0] * n4
    for i in range(r):
        for j in range(n4):
            sum_rows[j] ^= H4_raw[i][j]

    H4_can = [row[:] for row in H4_raw]
    for j in range(n4):
        H4_can[r][j] ^= sum_rows[j]

    return H3, cols, r, n4, H4_can

def encode(xk, cols, r, d_min=3):
    xr = [0] * r
    for j in range(len(xk)):
        if xk[j] == 1:
            for i in range(r):
                xr[i] ^= cols[j][i]
    if d_min == 3:
        return xk + xr, xr
    xnv = sum(xk + xr) % 2
    return xk + xr + [xnv], xr + [xnv]

def syndrome(y, H):
    r = len(H)
    n = len(y)
    s = [0] * r
    for i in range(r):
        val = 0
        for j in range(n):
            val ^= (H[i][j] & y[j])
        s[i] = val
    return s

def find_error_pos(s, H):
    r = len(H)
    n = len(H[0])
    for j in range(n):
        col = [H[i][j] for i in range(r)]
        if col == s:
            return j
    return -1

def run_case(k, d_min, error_mult):
    H3, cols, r, n, H4_can = build_hamming(k, d_min)
    # 16-битное сообщение (ASCII "Da" = 01000100 01100001)
    xk = [int(b) for b in "0100010001100001"]
    x_n, x_r = encode(xk, cols, r, d_min)
    n = len(x_n)

    e_n = [0] * n
    if error_mult > 0:
        for p in random.sample(range(n), error_mult):
            e_n[p] = 1

    y_n = [x_n[i] ^ e_n[i] for i in range(n)]
    H = H3 if d_min == 3 else H4_can
    s = syndrome(y_n, H)
    pos = find_error_pos(s, H)

    detected = sum(s) != 0
    corrected = False
    y_fixed = y_n[:]

    if error_mult == 0:
        detected = False
        corrected = True
    elif error_mult == 1:
        detected = sum(s) != 0
        if pos != -1:
            corrected = True
            y_fixed[pos] ^= 1
    else:
        # при 2 ошибках
        detected = sum(s) != 0
        corrected = False

    print(f"\n=== d_min={d_min}, k={len(xk)}, r={len(x_r)}, n={n}, ошибок={error_mult} ===")
    print("H:", H)
    print("X_k:", "".join(map(str, xk)))
    print("X_r:", "".join(map(str, x_r)))
    print("X_n:", "".join(map(str, x_n)))
    print("E_n:", "".join(map(str, e_n)))
    print("Y_n:", "".join(map(str, y_n)))
    print("Синдром S:", "".join(map(str, s)))
    print("Позиция ошибки по синдрому:", pos if pos != -1 else "не определена")
    print("Обнаружена:", detected, "| Исправлена:", corrected)
    if corrected and error_mult == 1:
        print("Y_n' (исправлено):", "".join(map(str, y_fixed)))

if __name__ == "__main__":
    random.seed(7)
    for d in (3, 4):
        for mult in (0, 1, 2):
            run_case(16, d, mult)