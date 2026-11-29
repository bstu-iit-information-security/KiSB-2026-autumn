import sys
import io
import unittest

if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from belt import encrypt_block, decrypt_block, key_schedule
from modes import (
    BLOCK_SIZE, pkcs7_pad, pkcs7_unpad, 
    ecb_encrypt, ecb_decrypt, ofb_encrypt, ofb_decrypt, ofb_keystream
)

KEY = bytes(range(32))
IV  = bytes(range(16, 32))

def flip_bit(data: bytes, bit_pos: int) -> bytes:
    ba = bytearray(data)
    ba[bit_pos // 8] ^= 1 << (bit_pos % 8)
    return bytes(ba)

class TestBelt(unittest.TestCase):
    def test_round_trip(self):
        pt = bytes(range(16))
        ct = encrypt_block(pt, KEY)
        self.assertEqual(decrypt_block(ct, KEY), pt)

    def test_different_blocks(self):
        for i in range(256):
            pt = bytes([i]) * 16
            self.assertEqual(decrypt_block(encrypt_block(pt, KEY), KEY), pt)

class TestPKCS7(unittest.TestCase):
    def test_pad_unpad(self):
        for L in range(0, 65):
            msg = bytes([L % 256]) * L
            self.assertEqual(pkcs7_unpad(pkcs7_pad(msg)), msg)
            
    def test_pad_exact_block(self):
        padded = pkcs7_pad(b"A" * 16)
        self.assertEqual(len(padded), 32)
        self.assertEqual(padded[16:], b"\x10" * 16)

class TestECB(unittest.TestCase):
    def test_round_trip(self):
        for L in (0, 1, 15, 16, 17, 100):
            msg = b"X" * L
            self.assertEqual(ecb_decrypt(ecb_encrypt(msg, KEY), KEY), msg)

    def test_pattern_leak(self):
        msg = b"A"*16 + b"B"*16 + b"A"*16
        ct = ecb_encrypt(msg, KEY)
        self.assertEqual(ct[0:16], ct[32:48])

class TestOFB(unittest.TestCase):
    def test_round_trip(self):
        for L in (0, 1, 15, 16, 17, 100):
            msg = b"X" * L
            self.assertEqual(ofb_decrypt(ofb_encrypt(msg, KEY, IV), KEY, IV), msg)

    def test_no_pattern_leak(self):
        msg = b"A"*16 + b"B"*16 + b"A"*16
        ct = ofb_encrypt(msg, KEY, IV)
        self.assertNotEqual(ct[0:16], ct[32:48])

    def test_error_propagation(self):
        msg = b"0123456789ABCDEF" * 3
        ct = ofb_encrypt(msg, KEY, IV)
        bad = flip_bit(ct, 16 * 8 + 1)
        dec = ofb_decrypt(bad, KEY, IV)
        diff = sum(1 for a, b in zip(dec, msg) if a != b)
        self.assertEqual(diff, 1)

if __name__ == "__main__":
    unittest.main()