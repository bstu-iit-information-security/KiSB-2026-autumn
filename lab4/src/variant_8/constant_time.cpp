#include "constant_time.hpp"

namespace lab4::ct {
namespace {

using Word = std::uint64_t;
__extension__ using Wide = unsigned __int128;
using Words = std::array<Word, 4>;

constexpr Words unpack(const ScalarBytes& scalar) {
    Words result{};
    for (std::size_t i = 0; i < 32; ++i) {
        result[i / 8] |= Word{scalar[i]} << (8 * (i % 8));
    }
    return result;
}

ScalarBytes pack(const Words& scalar) {
    ScalarBytes result{};
    for (std::size_t i = 0; i < 32; ++i) {
        result[i] = static_cast<std::uint8_t>(scalar[i / 8] >> (8 * (i % 8)));
    }
    return result;
}

constexpr auto order = unpack(edwards::order);

Word select_word(Word keep, Word take, Word mask) {
    return keep ^ (mask & (keep ^ take));
}

Words subtract_order(const Words& value, Word& borrow) {
    Words difference{};
    borrow = 0;
    for (std::size_t i = 0; i < 4; ++i) {
        const Wide limb = Wide{value[i]} - order[i] - borrow;
        difference[i] = static_cast<Word>(limb);
        // The difference is in [-2^64, 2^64-1]. Bit 127 signals underflow.
        borrow = static_cast<Word>(limb >> 127);
    }
    return difference;
}

// A single subtraction suffices for a value in [0, 2q).
Words normalize(const Words& value) {
    Word borrow;
    auto result = subtract_order(value, borrow);
    const Word mask = Word{0} - borrow;
    for (std::size_t i = 0; i < 4; ++i) {
        result[i] = select_word(result[i], value[i], mask);
    }
    return result;
}

Words add_mod(const Words& left, const Words& right) {
    Words sum{};
    Word carry = 0;
    for (std::size_t i = 0; i < 4; ++i) {
        const Wide limb = Wide{left[i]} + right[i] + carry;
        sum[i] = static_cast<Word>(limb);
        carry = static_cast<Word>(limb >> 64);
    }
    return normalize(sum);
}

ScalarBytes scalar_multiply(const ScalarBytes& left, const ScalarBytes& right) {
    Words result{};
    const auto terms = unpack(right);
    for (int bit = 255; bit >= 0; --bit) {
        const Word mask = Word{0} - ((left[bit / 8] >> (bit % 8)) & 1);
        const auto doubled = add_mod(result, result);
        const auto added = add_mod(doubled, terms);
        for (std::size_t i = 0; i < 4; ++i) {
            result[i] = select_word(doubled[i], added[i], mask);
        }
    }
    return pack(result);
}

edwards::Field select_field(const edwards::Field& keep, const edwards::Field& take, Word mask) {
    edwards::Field result{};
    for (std::size_t i = 0; i < 5; ++i) {
        result.limb[i] = select_word(keep.limb[i], take.limb[i], mask);
    }
    return result;
}

}  // namespace

ScalarBytes select_scalar(const ScalarBytes& keep, const ScalarBytes& take, Word mask) {
    ScalarBytes result{};
    for (std::size_t i = 0; i < 32; ++i) {
        result[i] = static_cast<std::uint8_t>(select_word(keep[i], take[i], mask));
    }
    return result;
}

Word canonical_scalar(const ScalarBytes& scalar) {
    Word below_order;
    subtract_order(unpack(scalar), below_order);
    return below_order;
}

Word nonzero_scalar(const ScalarBytes& scalar) {
    Word combined = 0;
    for (const auto byte : scalar) combined |= byte;
    return (combined | (Word{0} - combined)) >> 63;
}

ScalarBytes reduce_scalar(const Bytes<64>& wide) {
    Words result{};
    for (int bit = 511; bit >= 0; --bit) {
        Word carry = (wide[bit / 8] >> (bit % 8)) & 1;
        // After each shift and injection of a bit, result < 2q.
        for (auto& limb : result) {
            const Word next_carry = limb >> 63;
            limb = (limb << 1) | carry;
            carry = next_carry;
        }
        result = normalize(result);
    }
    return pack(result);
}

ScalarBytes scalar_multiply_add(const ScalarBytes& r, const ScalarBytes& k,
                                const ScalarBytes& a) {
    return pack(add_mod(unpack(r), unpack(scalar_multiply(k, a))));
}

Point secure_multiply(const ScalarBytes& scalar, const Point& point) {
    auto result = edwards::identity();
    for (int bit = 255; bit >= 0; --bit) {
        const Word mask = Word{0} - ((scalar[bit / 8] >> (bit % 8)) & 1);
        const auto doubled = edwards::twice(result);
        const auto added = edwards::add(doubled, point);
        result = {select_field(doubled.x, added.x, mask),
                  select_field(doubled.y, added.y, mask),
                  select_field(doubled.z, added.z, mask)};
    }
    return result;
}

}  // namespace lab4::ct
