import os
import hashlib
from ecc import Point
from secure import SecureECC


class Protocols:
    def __init__(self, curve):
        self.curve = curve
        self.secure = SecureECC(curve)

    def generate_keys(self):
        d = int.from_bytes(os.urandom(32), 'big') % self.curve.q
        Q = self.curve.multiply(d, self.curve.G)
        return d, Q

    def ecdh_shared_secret(self, d_own: int, Q_other: Point) -> int:
        K = self.curve.multiply(d_own, Q_other)
        x, _ = K.to_affine(self.curve.p)
        return x

    def sign(self, d: int, e_hash: int) -> tuple:
        while True:
            # 1. Ослепление скаляра
            d_blind = self.secure.blind_scalar(d)

            # 2. Эфемерный ключ k
            k = int.from_bytes(os.urandom(32), 'big') % self.curve.q
            if k == 0: continue

            # 3. C = k * G
            C = self.curve.multiply(k, self.curve.G)
            r = C.to_affine(self.curve.p)[0] % self.curve.q
            if r == 0: continue

            # 4. s = (r * d' + k * e) mod q
            s = (r * d_blind + k * e_hash) % self.curve.q
            if s == 0: continue

            return r, s

    def verify(self, Q: Point, e_hash: int, r: int, s: int) -> bool:
        if not (0 < r < self.curve.q and 0 < s < self.curve.q):
            return False

        v = pow(e_hash, -1, self.curve.q)
        z1 = (s * v) % self.curve.q
        z2 = (-r * v) % self.curve.q

        C_prime = self.curve.add(
            self.curve.multiply(z1, self.curve.G),
            self.curve.multiply(z2, Q)
        )

        if C_prime.is_infinity():
            return False

        R = C_prime.to_affine(self.curve.p)[0] % self.curve.q
        return R == r