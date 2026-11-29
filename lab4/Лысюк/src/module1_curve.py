# module1_curve.py
# Ed25519: -x^2 + y^2 = 1 + d*x^2*y^2 (mod p), a = -1
# Расширенные проективные координаты: (X : Y : Z : T), где T = X*Y/Z,
# x = X/Z, y = Y/Z. Единая формула сложения add-2008-hwcd-3 (a = -1).

P  = 0x7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffed
A  = -1 % P
D  = 0x52036cee2b6ffe738cc740797779e89800700a4d4141d8ab75eb4dca135978a3
Q  = 0x1000000000000000000000000000000014def9dea2f79cd65812631a5cf5d3ed

GX = 0x216936d3cd6e53fec0a4e231fdd6dc5c692cc7609525a7b2c9562d608f25d51a
GY = 0x6666666666666666666666666666666666666666666666666666666666666658

IDENTITY = (0, 1, 1, 0)   # x=0, y=1, T=0


def f_add(a, b): return (a + b) % P
def f_sub(a, b): return (a - b) % P
def f_mul(a, b): return (a * b) % P
def f_inv(a):    return pow(a, P - 2, P)


def point_from_affine(x, y):
    x %= P; y %= P
    return (x, y, 1, (x * y) % P)


def point_to_affine(pt):
    X, Y, Z, T = pt
    zi = f_inv(Z)
    return (f_mul(X, zi), f_mul(Y, zi))


def point_is_on_curve(pt):
    x, y = point_to_affine(pt)
    left  = (A * x * x + y * y) % P
    right = (1 + D * x * x * y * y) % P
    return left == right


def point_add(P1, P2):
    """Единая формула для сложения и удвоения (add-2008-hwcd-3, a=-1)."""
    X1, Y1, Z1, T1 = P1
    X2, Y2, Z2, T2 = P2

    A_ = ((Y1 - X1) * (Y2 - X2)) % P
    B_ = ((Y1 + X1) * (Y2 + X2)) % P
    C_ = (T1 * (2 * D) * T2) % P        # 2*d*T1*T2
    D_ = (Z1 * 2 * Z2) % P              # 2*Z1*Z2
    E_ = (B_ - A_) % P
    F_ = (D_ - C_) % P
    G_ = (D_ + C_) % P
    H_ = (B_ + A_) % P

    X3 = (E_ * F_) % P
    Y3 = (G_ * H_) % P
    T3 = (E_ * H_) % P
    Z3 = (F_ * G_) % P
    return (X3, Y3, Z3, T3)


def point_double(pt):
    return point_add(pt, pt)