"""Raw hex command-line interface for lab 4, variant 2."""
import argparse
import re
from protocols import public_key, shared_secret, sign, verify


def hex_int(value):
    if not re.fullmatch(r"[a-fA-F0-9]{1,64}", value):
        raise argparse.ArgumentTypeError("Требуется от 1 до 64 шестнадцатеричных цифр")
    return int(value, 16)


def digest_hex(value):
    if not re.fullmatch(r"[a-fA-F0-9]{64}", value):
        raise argparse.ArgumentTypeError("Требуется хэш из 64 шестнадцатеричных цифр")
    return bytes.fromhex(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("public").add_argument("private", type=hex_int)
    ecdh = modes.add_parser("ecdh")
    for arg in ("private", "x", "y"):
        ecdh.add_argument(arg, type=hex_int)
    signature = modes.add_parser("sign")
    signature.add_argument("digest", type=digest_hex)
    signature.add_argument("private", type=hex_int)
    check = modes.add_parser("verify")
    check.add_argument("digest", type=digest_hex)
    for arg in ("x", "y", "r", "s"):
        check.add_argument(arg, type=hex_int)
    args = parser.parse_args()
    try:
        if args.command == "public":
            x, y = public_key(args.private)
            print(f"{x:064x} {y:064x}")
        elif args.command == "ecdh":
            print(f"{shared_secret(args.private, args.x, args.y):064x}")
        elif args.command == "sign":
            r, s = sign(args.digest, args.private)
            print(f"{r:064x} {s:064x}")
        else:
            valid = verify(args.digest, args.x, args.y, args.r, args.s)
            print("OK" if valid else "INVALID")
            return int(not valid)
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
