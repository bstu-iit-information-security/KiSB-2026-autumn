#include "edwards.hpp"

namespace lab4::edwards {
namespace {

using Word = std::uint64_t;
__extension__ using Wide = unsigned __int128;
using WideField = std::array<Wide, 5>;

constexpr unsigned limb_bits = 51;
constexpr Word limb_mask = (Word{1} << limb_bits) - 1;
constexpr Field zero{{0, 0, 0, 0, 0}};
constexpr Field one{{1, 0, 0, 0, 0}};

constexpr Field unpack(const Encoded& bytes) {
    Field result{};
    for (unsigned bit = 0; bit < 255; ++bit) {
        const Word value = (bytes[bit / 8] >> (bit % 8)) & 1;
        result.limb[bit / limb_bits] |= value << (bit % limb_bits);
    }
    return result;
}

constexpr auto modulus = unpack(prime);
constexpr auto a = unpack(integer_hex<32>(
    "7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffec"));
constexpr auto d = unpack(integer_hex<32>(
    "52036cee2b6ffe738cc740797779e89800700a4d4141d8ab75eb4dca135978a3"));
constexpr auto sqrt_minus_one = unpack(integer_hex<32>(
    "2b8324804fc1df0b2b4d00993dfbd7a72f431806ad2fe478c4ee1b274a0ea0b0"));
constexpr auto p_minus_two = integer_hex<32>(
    "7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffeb");
constexpr auto p_minus_five_over_eight = integer_hex<32>(
    "0ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffd");

constexpr Point base_point{
    unpack(integer_hex<32>("216936d3cd6e53fec0a4e231fdd6dc5c692cc7609525a7b2c9562d608f25d51a")),
    unpack(integer_hex<32>("6666666666666666666666666666666666666666666666666666666666666658")),
    one
};

Field normalize(WideField value) {
    // Fold each carry at bit 255 into the low limb via 2^255 = 19 (mod p).
    // For products, the first sweep leaves limb 0 below 2^68 and the others
    // below 2^51. The second leaves limb 0 below 2^51+19. If the third
    // wraps again, its low limb before adding 19 is at most 18.
    for (unsigned round = 0; round < 3; ++round) {
        for (std::size_t i = 0; i < 4; ++i) {
            value[i + 1] += value[i] >> limb_bits;
            value[i] &= limb_mask;
        }
        const Wide carry = value[4] >> limb_bits;
        value[4] &= limb_mask;
        value[0] += 19 * carry;
    }

    Field difference{};
    Word borrow = 0;
    for (std::size_t i = 0; i < 5; ++i) {
        const Word reduced = static_cast<Word>(value[i]) - modulus.limb[i] - borrow;
        borrow = reduced >> 63;  // |difference| <= 2^51.
        difference.limb[i] = reduced & limb_mask;
    }
    const Word keep = Word{0} - borrow;
    for (std::size_t i = 0; i < 5; ++i) {
        difference.limb[i] = (difference.limb[i] & ~keep) |
                             (static_cast<Word>(value[i]) & keep);
    }
    return difference;
}

Word field_difference(const Field& left, const Field& right) {
    Word different = 0;
    for (std::size_t i = 0; i < 5; ++i) {
        different |= left.limb[i] ^ right.limb[i];
    }
    return different;
}

Field power(const Field& value, const Encoded& exponent) {
    Field result = one;
    for (int bit = 254; bit >= 0; --bit) {
        result = result * result;
        // Each caller passes a fixed public exponent.
        if ((exponent[bit / 8] >> (bit % 8)) & 1) result = result * value;
    }
    return result;
}

}  // namespace

Field field_from_bytes(const Encoded& canonical) {
    return unpack(canonical);
}

Encoded field_to_bytes(const Field& value) {
    Encoded result{};
    for (unsigned bit = 0; bit < 255; ++bit) {
        const auto bit_value = (value.limb[bit / limb_bits] >> (bit % limb_bits)) & 1;
        result[bit / 8] |= static_cast<std::uint8_t>(bit_value << (bit % 8));
    }
    return result;
}

Field operator+(const Field& left, const Field& right) {
    WideField result{};
    for (std::size_t i = 0; i < 5; ++i) {
        result[i] = left.limb[i] + right.limb[i];
    }
    return normalize(result);
}

Field operator-(const Field& left, const Field& right) {
    WideField result{};
    for (std::size_t i = 0; i < 5; ++i) {
        result[i] = left.limb[i] + 2 * modulus.limb[i] - right.limb[i];
    }
    return normalize(result);
}

Field operator*(const Field& left, const Field& right) {
    std::array<Wide, 9> product{};
    for (std::size_t i = 0; i < 5; ++i) {
        for (std::size_t j = 0; j < 5; ++j) {
            product[i + j] += Wide{left.limb[i]} * right.limb[j];
        }
    }
    WideField folded{};
    for (std::size_t i = 0; i < 5; ++i) {
        folded[i] = product[i];
    }
    for (std::size_t i = 0; i < 4; ++i) {
        folded[i] += 19 * product[i + 5];
    }
    return normalize(folded);
}

Field inverse(const Field& nonzero) {
    return power(nonzero, p_minus_two);
}

const Point& base() {
    return base_point;
}

Point identity() {
    return {zero, one, one};
}

Point add(const Point& left, const Point& right) {
    // Unified projective formula from theory.md, section 4.2.
    const auto A = left.z * right.z;
    const auto B = A * A;
    const auto C = left.x * right.x;
    const auto D = left.y * right.y;
    const auto E = d * C * D;
    const auto F = B - E;
    const auto G = B + E;
    const auto cross = (left.x + left.y) * (right.x + right.y) - C - D;
    // With a = -1, D - a*C = D + C.
    return {A * F * cross, A * G * (D + C), F * G};
}

Point twice(const Point& point) {
    return add(point, point);
}

Point negate(const Point& point) {
    return {zero - point.x, point.y, point.z};
}

Affine affine(const Point& point) {
    const auto z_inverse = inverse(point.z);
    return {point.x * z_inverse, point.y * z_inverse};
}

Encoded encode(const Affine& point) {
    auto compressed = field_to_bytes(point.y);
    compressed.back() |= static_cast<std::uint8_t>((point.x.limb.front() & 1) << 7);
    return compressed;
}

Encoded encode(const Point& point) {
    return encode(affine(point));
}

std::optional<Point> decode(const Encoded& compressed) {
    auto raw_y = compressed;
    const unsigned sign = raw_y.back() >> 7;
    raw_y.back() &= 0x7f;
    // Only public input reaches decoding. The comparison uses numeric order.
    bool below_prime = false;
    for (int i = 31; i >= 0; --i) {
        if (raw_y[i] != prime[i]) {
            below_prime = raw_y[i] < prime[i];
            break;
        }
    }
    if (!below_prime) return std::nullopt;

    const auto y = unpack(raw_y);
    const auto y_squared = y * y;
    // RFC 8032 §5.1.3. Recover x with the p = 5 (mod 8) square-root formula.
    const auto u = y_squared - one;
    const auto v = d * y_squared - a;
    const auto v_squared = v * v;
    const auto v_cubed = v_squared * v;
    auto x = u * v_cubed * power(u * v_cubed * v_squared * v_squared, p_minus_five_over_eight);
    const auto check = v * x * x;
    if (field_difference(check, u) != 0) {
        if (field_difference(check, zero - u) != 0) return std::nullopt;
        x = x * sqrt_minus_one;
    }
    if (sign != 0 && field_difference(x, zero) == 0) return std::nullopt;
    if ((x.limb.front() & 1) != sign) x = zero - x;
    return Point{x, y, one};
}

bool equal(const Point& left, const Point& right) {
    const auto x_diff = field_difference(left.x * right.z, right.x * left.z);
    const auto y_diff = field_difference(left.y * right.z, right.y * left.z);
    return (x_diff | y_diff) == 0;
}

Point multiply_public(const ScalarBytes& scalar, const Point& point) {
    auto result = identity();
    for (int bit = 255; bit >= 0; --bit) {
        result = twice(result);
        if ((scalar[bit / 8] >> (bit % 8)) & 1) result = add(result, point);
    }
    return result;
}

}  // namespace lab4::edwards
