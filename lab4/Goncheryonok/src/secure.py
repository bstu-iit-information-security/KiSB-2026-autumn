import os

class SecureECC:
    def __init__(self, curve):
        self.curve = curve

    def blind_scalar(self, d: int) -> int:
        r = int.from_bytes(os.urandom(32), 'big')
        return d + r * self.curve.q