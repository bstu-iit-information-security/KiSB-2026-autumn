#include "protocols.hpp"
#include "secure.hpp"

namespace lab4 {
bool generate_key(KeyPair& key) {
    if (!random_scalar(key.secret)) return false;
    key.public_key = multiply_joye(key.secret, generator);
    return true;
}

bool shared_secret(const UInt& secret, const UInt& x, const UInt& y, UInt& out) {
    // secp256k1 has cofactor 1: a finite on-curve point belongs to the subgroup.
    if (!valid_key(secret) || !on_curve(x, y)) return false;
    const Point result = multiply_joye(secret, affine_point(x, y));
    if (equal_bit(result.z, zero)) return false;
    out = affine_coordinates(result)[0];
    return true;
}

bool sign_digest(const UInt& secret, const UInt& digest, Signature& out) {
    if (!valid_key(secret)) return false;
    const UInt d = order.encode(secret);
    const UInt e = order.encode(digest);
    do {
        UInt k;
        if (!random_scalar(k)) return false;
        const Point point = multiply_joye(k, generator);
        out.r = order.reduce(affine_coordinates(point)[0]);
        const UInt inv = order.inverse(order.encode(k));
        const UInt sum = order.add(e, order.mul(order.encode(out.r), d));
        out.s = order.decode(order.mul(inv, sum));
    } while (equal_bit(out.r, zero) | equal_bit(out.s, zero));
    return true;
}

bool verify_digest(const UInt& x, const UInt& y, const UInt& digest, const Signature& sig) {
    if (!valid_key(sig.r) || !valid_key(sig.s) || !on_curve(x, y)) return false;
    const UInt inv = order.inverse(order.encode(sig.s));
    const UInt u1 = order.decode(order.mul(order.encode(digest), inv));
    const UInt u2 = order.decode(order.mul(order.encode(sig.r), inv));
    // The verification scalars are public; ordinary Double-and-Add is enough.
    const Point result = point_add(multiply_reference(u1, generator),
                                   multiply_reference(u2, affine_point(x, y)));
    if (equal_bit(result.z, zero)) return false;
    return equal_bit(order.reduce(affine_coordinates(result)[0]), sig.r) != 0;
}
}
