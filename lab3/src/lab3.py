"""Encrypt or decrypt a file in ECB or CTR mode."""
import argparse
from pathlib import Path
from modes import ctr, ecb_decrypt, ecb_encrypt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("encrypt", "decrypt"))
    parser.add_argument("mode", choices=("ecb", "ctr"))
    parser.add_argument("key", help="256-битный ключ в hex")
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--counter", help="начальный 128-битный счётчик в hex")
    args = parser.parse_args()
    if (args.mode == "ctr") != (args.counter is not None):
        parser.error("--counter обязателен только для CTR")
    try:
        key = bytes.fromhex(args.key)
        source = args.source.read_bytes()
        if args.mode == "ctr":
            result = ctr(source, key, bytes.fromhex(args.counter))
        else:
            operation = ecb_encrypt if args.operation == "encrypt" else ecb_decrypt
            result = operation(source, key)
        args.target.write_bytes(result)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
