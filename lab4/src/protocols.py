"""Модуль 2. ECDH и ГОСТ Р 34.10-2012 над хэшами сообщений."""
import ct_guard as ct


def norm_e(c, e): return e % c.q or 1


def generate_keypair(c, d=None):
    d = ct.random_scalar(c.q) if d is None else d
    ct.guard_scalar(c, d)
    Q = ct.secure_multiply(c, d, c.G)
    ct.guard_keypair(c, d, Q)
    return d, Q


def ecdh_shared(c, d, Q):
    ct.guard_scalar(c, d)
    ct.guard_public(c, Q)
    K = ct.secure_multiply(c, d, Q)
    ct.guard_point(c, K, 'K')
    return K.x


def gost_verify(c, Q, e, r, s):
    q = c.q
    if not (0 < r < q and 0 < s < q) or not c.valid_public(Q):
        return False
    v = pow(norm_e(c, e), -1, q)
    z1, z2 = s*v % q, -r*v % q
    C = c.add(c.multiply(z1, c.G), c.multiply(z2, Q))
    return not C.inf and C.x % q == r


def gost_sign(c, d, Q, e, k=None, fault=None):
    """fault(stage,value) — только симулятор одиночного сбоя в тестах."""
    fault = fault or (lambda stage, value: value)
    q, e = c.q, norm_e(c, e)
    d, Q = fault('d_pre', d), fault('Q_pre', Q)
    ct.guard_keypair(c, d, Q)
    for _ in range(100):
        kk = ct.random_scalar(q) if k is None else k
        ct.guard_scalar(c, kk)
        C = fault('C', ct.secure_multiply(c, kk, c.G))
        ct.guard_point(c, C, 'C')
        r = C.x % q
        dd, kk = fault('d_mid', d), fault('k', kk)
        ct.guard_scalar(c, kk)
        ct.guard_keypair(c, dd, Q)
        # Независимая проверка C = -(q-k)G, включая допустимые точки.
        expected = ct.secure_multiply(c, q-kk, c.G)
        if not ct.point_equal(C, c.neg(expected)):
            raise ct.FaultInjectionError('C != k*G')
        s = (r*dd + kk*e) % q
        if not r or not s:
            if k is not None: raise ct.FaultInjectionError('r or s is zero')
            continue
        s = fault('s', s)
        Q = fault('Q_final', Q)
        dd = fault('d_final', dd)
        ct.guard_keypair(c, dd, Q)  # непосредственно перед выдачей
        if not gost_verify(c, Q, e, r, s):
            raise ct.FaultInjectionError('Signature self-check failed')
        return r, s
    raise ct.FaultInjectionError('Signing attempts exhausted')


def streebog256(message):
    """Стрибог-256: gostcrypto (Windows) или системная Libgcrypt (Linux)."""
    try:
        from gostcrypto import gosthash
    except ImportError:
        import ctypes as C
        from ctypes.util import find_library
        path = find_library('gcrypt')
        if not path:
            raise ValueError('Install gostcrypto: python -m pip install gostcrypto')
        lib = C.CDLL(path)
        lib.gcry_check_version.restype = C.c_char_p
        lib.gcry_check_version(None)
        lib.gcry_md_map_name.argtypes = [C.c_char_p]
        algo = lib.gcry_md_map_name(b'STRIBOG256')
        if not algo: raise ValueError('Streebog-256 unavailable')
        lib.gcry_md_hash_buffer.argtypes = [C.c_int, C.c_void_p, C.c_char_p, C.c_size_t]
        lib.gcry_md_hash_buffer.restype = None
        out = C.create_string_buffer(32)
        lib.gcry_md_hash_buffer(algo, out, message, len(message))
        return out.raw
    return bytes(gosthash.new('streebog256', data=bytearray(message)).digest())


def hash_to_int(digest):
    """Байты Стрибог интерпретируются как little-endian целое."""
    return int.from_bytes(digest, 'little')
