import random

VARIANTS = [
    {"k1": 4, "k2": 5,  "z": None, "groups_list": [2, 3]},
    {"k1": 2, "k2": 10, "z": None, "groups_list": [2, 3]},
    {"k1": 2, "k2": 5,  "z": 2,    "groups_list": [2, 3, 4, 5]},
    {"k1": 2, "k2": 2,  "z": 5,    "groups_list": [2, 3, 4, 5]},
]

INFO_BITS = [int(b) for b in "01000100011000010101"]  # 20 бит


def build_structure(bits, k1, k2, z=None):
    if z is None:
        mat = []
        idx = 0
        for _ in range(k1):
            row = bits[idx:idx + k2]
            mat.append(row)
            idx += k2
        return mat
    else:
        cube = []
        idx = 0
        for _ in range(z):
            plane = []
            for _ in range(k1):
                plane.append(bits[idx:idx + k2])
                idx += k2
            cube.append(plane)
        return cube


def encode_iterative(info_bits, k1, k2, z, num_groups):
    info = build_structure(info_bits, k1, k2, z)
    parities = []

    if z is None:
        horiz = [sum(row) % 2 for row in info]
        vert = [sum(info[i][j] for i in range(k1)) % 2 for j in range(k2)]
        parities.extend(horiz)
        parities.extend(vert)

        if num_groups >= 3:
            overall = (sum(info_bits) + sum(horiz) + sum(vert)) % 2
            parities.append(overall)
    else:
        horiz = []
        for layer in range(z):
            for i in range(k1):
                horiz.append(sum(info[layer][i]) % 2)
        vert = []
        for layer in range(z):
            for j in range(k2):
                vert.append(sum(info[layer][i][j] for i in range(k1)) % 2)
        parities.extend(horiz)
        parities.extend(vert)

        if num_groups >= 3:
            z_par = []
            for i in range(k1):
                for j in range(k2):
                    z_par.append(sum(info[layer][i][j] for layer in range(z)) % 2)
            parities.extend(z_par)

        if num_groups >= 4:
            overall = (sum(info_bits) + sum(horiz) + sum(vert) + sum(z_par)) % 2
            parities.append(overall)

        if num_groups >= 5:
            diag = []
            for layer in range(z):
                d_sum = 0
                m = min(k1, k2)
                for t in range(m):
                    d_sum ^= info[layer][t][t]
                diag.append(d_sum)
            parities.extend(diag)

    return info_bits + parities, parities


def decode_iterative(y_bits, k1, k2, z, num_groups, n_info):
    info_bits = y_bits[:n_info]
    recv_par = y_bits[n_info:]

    _, calc_par = encode_iterative(info_bits, k1, k2, z, num_groups)
    syn = [recv_par[i] ^ calc_par[i] for i in range(len(calc_par))]
    detected = any(syn)

    y_fixed = y_bits[:]
    corrected = False

    if not detected:
        corrected = True
        return False, True, y_fixed

    if z is None:
        pos = 0
        h_syn = syn[pos:pos + k1]
        pos += k1
        v_syn = syn[pos:pos + k2]
        pos += k2

        bad_rows = [i for i, v in enumerate(h_syn) if v]
        bad_cols = [j for j, v in enumerate(v_syn) if v]

        if len(bad_rows) == 1 and len(bad_cols) == 1:
            i, j = bad_rows[0], bad_cols[0]
            bit_idx = i * k2 + j
            y_fixed[bit_idx] ^= 1
            _, calc_par2 = encode_iterative(y_fixed[:n_info], k1, k2, z, num_groups)
            syn2 = [y_fixed[n_info + t] ^ calc_par2[t] for t in range(len(calc_par2))]
            if not any(syn2):
                corrected = True
    else:
        pos = 0
        h_syn = syn[pos:pos + z * k1]
        pos += z * k1
        v_syn = syn[pos:pos + z * k2]
        pos += z * k2

        if num_groups >= 3:
            z_syn = syn[pos:pos + k1 * k2]
            pos += k1 * k2
        else:
            z_syn = []

        bad_h = [(idx // k1, idx % k1) for idx, v in enumerate(h_syn) if v]
        bad_v = [(idx // k2, idx % k2) for idx, v in enumerate(v_syn) if v]
        bad_z = [(idx // k2, idx % k2) for idx, v in enumerate(z_syn) if v]

        if len(bad_h) == 1 and len(bad_v) == 1 and bad_h[0][0] == bad_v[0][0]:
            layer = bad_h[0][0]
            i = bad_h[0][1]
            j = bad_v[0][1]
            if num_groups < 3 or (i, j) in bad_z:
                bit_idx = layer * (k1 * k2) + i * k2 + j
                y_fixed[bit_idx] ^= 1
                _, calc_par2 = encode_iterative(y_fixed[:n_info], k1, k2, z, num_groups)
                syn2 = [y_fixed[n_info + t] ^ calc_par2[t] for t in range(len(calc_par2))]
                if not any(syn2):
                    corrected = True

    if not corrected and sum(syn) == 1:
        par_idx = syn.index(1)
        y_fixed[n_info + par_idx] ^= 1
        corrected = True

    return detected, corrected, y_fixed


def run_experiment(k1, k2, z, num_groups, n_info, trials=1000, error_mult=1):
    x_n, _ = encode_iterative(INFO_BITS, k1, k2, z, num_groups)
    n = len(x_n)

    n2 = 0
    n3 = 0

    for _ in range(trials):
        y_n = x_n[:]
        pos = random.sample(range(n), error_mult)
        for p in pos:
            y_n[p] ^= 1

        detected, corrected, y_fixed = decode_iterative(
            y_n, k1, k2, z, num_groups, n_info
        )

        if detected == (error_mult > 0):
            n2 += 1
        if corrected and y_fixed == x_n:
            n3 += 1

    return n2 / trials, n3 / trials


if __name__ == "__main__":
    random.seed(7)
    k_total = 20

    for v_idx, v in enumerate(VARIANTS, 1):
        k1, k2, z = v["k1"], v["k2"], v["z"]
        print(f"\n======================")
        print(f"Параметры {v_idx}: k1={k1}, k2={k2}, z={z}")

        for ng in v["groups_list"]:
            x_n, par = encode_iterative(INFO_BITS, k1, k2, z, ng)
            n = len(x_n)
            r = n - k_total

            print(f"\n--- Групп паритетов: {ng} ---")
            print(f"k={k_total}, r={r}, n={n}")
            print("X_k:", "".join(map(str, INFO_BITS)))
            print("Паритеты:", "".join(map(str, par)))
            print("X_n:", "".join(map(str, x_n)))

            y_n = x_n[:]
            err_pos = random.randrange(n)
            y_n[err_pos] ^= 1
            det, corr, y_fix = decode_iterative(y_n, k1, k2, z, ng, k_total)
            print(f"Демо 1 ошибка (позиция {err_pos}): обнаружена={det}, исправлена={corr}")

            for mult in (1, 2, 3):
                n2_ratio, n3_ratio = run_experiment(
                    k1, k2, z, ng, k_total, trials=1000, error_mult=mult
                )
                print(f"Кратность {mult}: обнаружено N2/N1 = {n2_ratio:.3f}, исправлено N3/N1 = {n3_ratio:.3f}")