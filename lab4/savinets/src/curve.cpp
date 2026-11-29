#include "curve.hpp"
#include <cinttypes>
#include <cstdio>

namespace lab4 {
using Wide = unsigned __int128;

static constexpr int digit(char c) {
    return c >= '0' && c <= '9' ? c - '0' :
           c >= 'a' && c <= 'f' ? c - 'a' + 10 :
           c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
}

static constexpr UInt literal(std::string_view hex) {
    UInt x{};
    for (std::size_t i = 0; i < hex.size(); ++i) {
        const auto pos = hex.size() - 1 - i;
        x[i / 16] |= static_cast<Word>(digit(hex[pos])) << (4 * (i % 16));
    }
    return x;
}

bool read_hex(std::string_view text, UInt& out) {
    if (text.empty() || text.size() > 64) return false;
    for (char c : text) if (digit(c) < 0) return false;
    out = literal(text);
    return true;
}

void print_hex(const UInt& x) {
    for (std::size_t i = x.size(); i-- > 0;) std::printf("%016" PRIx64, x[i]);
}

Word equal_bit(const UInt& x, const UInt& y) {
    Word diff = 0;
    for (std::size_t i = 0; i < x.size(); ++i) diff |= x[i] ^ y[i];
    return 1 ^ ((diff | (0 - diff)) >> 63);
}

UInt select(const UInt& x, const UInt& y, Word take_y) {
    Word mask = 0 - take_y;
    // Keep the compiler from replacing a bit mask with a branch on take_y.
    asm volatile("" : "+r"(mask));
    UInt result{};
    for (std::size_t i = 0; i < x.size(); ++i) {
        result[i] = x[i] ^ ((x[i] ^ y[i]) & mask);
    }
    return result;
}

Word scalar_bit(const UInt& x, unsigned i) {
    return (x[i / 64] >> (i % 64)) & 1;
}

// Return a-b modulo 2^256 and its borrow bit.
static Word subtract(const UInt& a, const UInt& b, UInt& out) {
    Wide borrow = 0;
    for (std::size_t i = 0; i < a.size(); ++i) {
        const Wide difference = Wide(a[i]) - b[i] - borrow;
        out[i] = static_cast<Word>(difference);
        borrow = difference >> 127;
    }
    return static_cast<Word>(borrow);
}

bool Mod::contains(const UInt& x) const {
    UInt unused;
    return subtract(x, modulus, unused) != 0;
}

UInt Mod::reduce(const UInt& x) const {
    // Both moduli exceed 2^255; a 256-bit input requires at most one subtraction.
    UInt difference;
    const Word borrow = subtract(x, modulus, difference);
    return select(difference, x, borrow);
}

UInt Mod::add(const UInt& x, const UInt& y) const {
    UInt sum, difference;
    Wide carry = 0;
    for (std::size_t i = 0; i < x.size(); ++i) {
        const Wide value = Wide(x[i]) + y[i] + carry;
        sum[i] = static_cast<Word>(value);
        carry = value >> 64;
    }
    const Word borrow = subtract(sum, modulus, difference);
    return select(difference, sum, borrow & (1 ^ static_cast<Word>(carry)));
}

UInt Mod::sub(const UInt& x, const UInt& y) const {
    UInt difference;
    const Word borrow = subtract(x, y, difference);
    const UInt correction = select(zero, modulus, borrow);
    Wide carry = 0;
    for (std::size_t i = 0; i < x.size(); ++i) {
        const Wide value = Wide(difference[i]) + correction[i] + carry;
        difference[i] = static_cast<Word>(value);
        carry = value >> 64;
    }
    return difference;
}

using Product = std::array<Word, 9>;

// Add a 4-word row, shifted by whole words. Carry always uses the same
// number of positions for the given (public) offset, even if it becomes 0.
static void add_row(Product& t, std::size_t offset, Word factor, const UInt& x) {
    Wide carry = 0;
    for (std::size_t j = 0; j < x.size(); ++j) {
        const Wide value = Wide(factor) * x[j] + t[offset + j] + carry;
        t[offset + j] = static_cast<Word>(value);
        carry = value >> 64;
    }
    for (std::size_t j = offset + x.size(); j < t.size(); ++j) {
        const Wide value = Wide(t[j]) + carry;
        t[j] = static_cast<Word>(value);
        carry = value >> 64;
    }
}

UInt Mod::mul(const UInt& x, const UInt& y) const {
    Product t{};
    for (std::size_t i = 0; i < x.size(); ++i) add_row(t, i, x[i], y);
    // Montgomery reduction: n0=-modulus^(-1) mod 2^64.
    // Each row addition cancels the next low word of t.
    for (std::size_t i = 0; i < x.size(); ++i) add_row(t, i, t[i] * n0, modulus);
    const UInt low{t[4], t[5], t[6], t[7]};
    UInt difference;
    const Word borrow = subtract(low, modulus, difference);
    return select(difference, low, borrow & (1 ^ t[8]));
}

UInt Mod::encode(const UInt& x) const { return mul(reduce(x), r2); }
UInt Mod::decode(const UInt& x) const { return mul(x, one); }

UInt Mod::inverse(const UInt& x) const {
    UInt exponent;
    subtract(modulus, UInt{2}, exponent);
    UInt result = encode(one);
    for (unsigned i = 256; i-- > 0;) {
        result = mul(result, result);
        // The exponent is public and fixed for each modulus.
        if (scalar_bit(exponent, i)) result = mul(result, x);
    }
    return result;
}

const Mod field{
    literal("fffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f"),
    literal("0000000000000000000000000000000000000000000001000007a2000e90a1"),
    0xd838091dd2253531ULL
};
const Mod order{
    literal("fffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141"),
    literal("9d671cd581c69bc5e697f5e45bcd07c6741496c20e7cf878896cf21467d7d140"),
    0x4b0dff665588b13fULL
};

static constexpr UInt a = literal("0"), b = literal("7");
static const UInt field_one = field.encode(one);
const Point infinity{field_one, field_one, zero};
const Point generator = affine_point(
    literal("79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"),
    literal("483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8")
);

Point affine_point(const UInt& x, const UInt& y) {
    return {field.encode(x), field.encode(y), field_one};
}

bool on_curve(const UInt& x, const UInt& y) {
    if (!field.contains(x) || !field.contains(y)) return false;
    const Point p = affine_point(x, y);
    const auto square = field.mul(p.x, p.x);
    const auto right = field.add(field.mul(p.x, field.add(square, field.encode(a))), field.encode(b));
    return equal_bit(field.mul(p.y, p.y), right) != 0;
}

std::array<UInt, 2> affine_coordinates(const Point& p) {
    // The caller rejects infinity before using the returned coordinates.
    const auto inv = field.inverse(p.z);
    const auto inv2 = field.mul(inv, inv);
    return {field.decode(field.mul(p.x, inv2)),
            field.decode(field.mul(p.y, field.mul(inv2, inv)))};
}

Point point_select(const Point& p, const Point& q, Word take_q) {
    return {select(p.x, q.x, take_q), select(p.y, q.y, take_q),
            select(p.z, q.z, take_q)};
}

static UInt twice(const UInt& x) { return field.add(x, x); }

Point point_double(const Point& p) {
    const auto yy = field.mul(p.y, p.y);
    const auto yyyy = field.mul(yy, yy);
    const auto xx = field.mul(p.x, p.x);
    const auto s = twice(twice(field.mul(p.x, yy)));
    // a=0 for secp256k1, so the a*Z^4 term vanishes.
    const auto m = field.add(xx, twice(xx));
    const auto x = field.sub(field.mul(m, m), twice(s));
    const auto y = field.sub(field.mul(m, field.sub(s, x)), twice(twice(twice(yyyy))));
    const auto z = twice(field.mul(p.y, p.z));
    return point_select({x, y, z}, infinity, equal_bit(z, zero));
}

Point point_add(const Point& p, const Point& q) {
    const auto zz1 = field.mul(p.z, p.z);
    const auto zz2 = field.mul(q.z, q.z);
    const auto u1 = field.mul(p.x, zz2);
    const auto u2 = field.mul(q.x, zz1);
    const auto s1 = field.mul(p.y, field.mul(zz2, q.z));
    const auto s2 = field.mul(q.y, field.mul(zz1, p.z));
    const auto h = field.sub(u2, u1);
    const auto r = field.sub(s2, s1);
    const auto hh = field.mul(h, h);
    const auto hhh = field.mul(hh, h);
    const auto v = field.mul(u1, hh);
    const auto x = field.sub(field.sub(field.mul(r, r), hhh), twice(v));
    const auto y = field.sub(field.mul(r, field.sub(v, x)), field.mul(s1, hhh));
    const auto z = field.mul(h, field.mul(p.z, q.z));

    // Compute the doubling candidate even when it is not needed. All special
    // cases use masks: equal points, opposites, and either input at infinity.
    const auto same_x = equal_bit(h, zero);
    const auto same_y = equal_bit(r, zero);
    auto result = point_select({x, y, z}, infinity, same_x);
    result = point_select(result, point_double(p), same_x & same_y);
    result = point_select(result, p, equal_bit(q.z, zero));
    return point_select(result, q, equal_bit(p.z, zero));
}

Point multiply_reference(const UInt& k, const Point& p) {
    Point result = infinity;
    for (unsigned i = 256; i-- > 0;) {
        result = point_double(result);
        if (scalar_bit(k, i)) result = point_add(result, p);
    }
    return result;
}
}
