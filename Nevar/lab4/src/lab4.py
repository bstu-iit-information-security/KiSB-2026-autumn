from ct_protection import (
    blinding_point,
    ladder_multiply,
    random_scalar,
    secure_compare,
    secure_compare_points,
    secure_multiply,
)
from ec_algebra import Curve
from protocols import ecdh_shared_secret, generate_keypair, sign, verify

P = "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff43"
A = "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff40"
B = "77ce6c1515f3a8edd2c13aabe4d8fbbe4cf55069978b9253b22e7d6bd69c03f1"
Q = "ffffffffffffffffffffffffffffffffd95c8ed60dfb4dfc7e5abf99263d6607"
GX = "0000000000000000000000000000000000000000000000000000000000000000"
GY = "6bf7fc3cfb16d69f5ce4c9a351d6835d78913966c408f6521e29cf1804516a93"
MESSAGE_HASHES = (
    "b2647774e802425319c4654e57d0d265cd6b3dc965156235c9ac3cd5009f06d5",
    "311a607b859d453e2b676742ff8d34e4791e75d18eb4535af8673a82ace503d6",
    "330aefd78d1389523dde6a24ba870058595dd8f90f357f582d714ad1f6d57470",
)


def emit(text=""):
    print(text)


def status(flag):
    return "да" if flag else "нет"


def show_point(curve, name, point):
    emit(f"{name}.x = {curve.to_hex(point.x)}")
    emit(f"{name}.y = {curve.to_hex(point.y)}")


def check_curve(curve):
    emit("Кривая СТБ 34.101.45 (bign-curve256v1)")
    emit(f"G принадлежит кривой: {status(curve.contains(curve.generator))}")
    emit(f"q*G = O: {status(curve.multiply(curve.q, curve.generator).infinity)}")


def run_ecdh(curve):
    emit("Протокол ECDH")
    private_a, public_a = generate_keypair(curve)
    private_b, public_b = generate_keypair(curve)
    emit(f"dA = {curve.to_hex(private_a)}")
    show_point(curve, "QA", public_a)
    emit(f"dB = {curve.to_hex(private_b)}")
    show_point(curve, "QB", public_b)
    secret_a = ecdh_shared_secret(curve, private_a, public_b)
    secret_b = ecdh_shared_secret(curve, private_b, public_a)
    emit(f"K(A).x = {curve.to_hex(secret_a)}")
    emit(f"K(B).x = {curve.to_hex(secret_b)}")
    equal = secure_compare(
        secret_a.to_bytes(curve.field_size, "big"),
        secret_b.to_bytes(curve.field_size, "big"),
    )
    emit(f"Общие секреты совпадают: {status(equal)}")
    return private_a, public_a


def run_signatures(curve, private, public):
    emit("ЭЦП СТБ 34.101.45")
    for number, hash_hex in enumerate(MESSAGE_HASHES, 1):
        r, s = sign(curve, private, hash_hex)
        damaged = s ^ 0xFF
        accepted = verify(curve, public, hash_hex, r, s)
        rejected = not verify(curve, public, hash_hex, r, damaged)
        emit(f"Сообщение {number}")
        emit(f"e = {hash_hex}")
        emit(f"r = {curve.to_hex(r)}")
        emit(f"s = {curve.to_hex(s)}")
        emit(f"Подпись верна: {status(accepted)}, s с изменённым байтом отклонена: {status(rejected)}")


def count_operations(curve, action):
    curve.reset_counters()
    action()
    return f"{curve.adds}/{curve.doubles}"


def run_constant_time(curve):
    generator = curve.generator
    emit("Число операций (сложений/удвоений) при скалярном умножении")
    emit("Скаляр d         double-and-add  лестница  ослепление точки")
    titles = ("2^255", "2^255 - 1", "2^128 + 1", "случайное")
    scalars = (1 << 255, (1 << 255) - 1, (1 << 128) + 1, random_scalar(curve))
    for title, scalar in zip(titles, scalars):
        classic = count_operations(curve, lambda: curve.multiply(scalar, generator))
        ladder = count_operations(curve, lambda: ladder_multiply(curve, scalar, generator))
        blinded = count_operations(curve, lambda: secure_multiply(curve, scalar, generator))
        emit(f"{title:<16} {classic:<15} {ladder:<9} {blinded}")


def run_blinding(curve):
    scalar = random_scalar(curve)
    first = blinding_point(curve)
    second = blinding_point(curve)
    emit("Ослепление точки")
    emit(f"R1.x = {curve.to_hex(first.x)}")
    emit(f"R2.x = {curve.to_hex(second.x)}")
    expected = curve.multiply(scalar, curve.generator)
    results = (
        secure_multiply(curve, scalar, curve.generator),
        secure_multiply(curve, scalar, curve.generator),
    )
    matches = all(secure_compare_points(curve, result, expected) for result in results)
    emit(f"Результат d*G с ослеплением совпадает с обычным: {status(matches)}")


def main():
    curve = Curve(P, A, B, GX, GY, Q)
    check_curve(curve)
    emit()
    private, public = run_ecdh(curve)
    emit()
    run_signatures(curve, private, public)
    emit()
    run_constant_time(curve)
    emit()
    run_blinding(curve)


if __name__ == "__main__":
    main()
