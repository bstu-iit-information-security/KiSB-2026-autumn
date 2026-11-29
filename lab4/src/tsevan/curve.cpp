#include "curve.h"

namespace {
constexpr unsigned words = 8;
constexpr U256 one{1};

constexpr unsigned parameter_digit(char digit) {
    return static_cast<unsigned>(digit <= '9' ? digit - '0' : digit - 'A' + 10);
}

constexpr U256 parameter(const char (&hex)[65]) {
    U256 value{};
    for (unsigned i = 0; i < 32; ++i) {
        const auto byte = 16u * parameter_digit(hex[2 * i]) + parameter_digit(hex[2 * i + 1]);
        value[i / 4] |= byte << (8 * (i % 4));
    }
    return value;
}

// Параметры bign-curve256v1 в порядке байтов стандарта (LE).
constexpr auto p = parameter("43FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF");
constexpr auto a = parameter("40FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF");
constexpr auto b = parameter("F1039CD66B7D2EB253928B976950F54CBEFBD8E4AB3AC1D2EDA8F315156CCE77");
constexpr auto q = parameter("07663D2699BF5A7EFC4DFB0DD68E5CD9FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF");
constexpr auto gx = parameter("0000000000000000000000000000000000000000000000000000000000000000");
constexpr auto gy = parameter("936A510418CF291E52F608C4663991785D83D651A3C9E45C9FD616FB3CFCF76B");

std::uint32_t subtract(const U256& left, const U256& right, U256& result) {
    std::uint64_t borrow = 0;
    for (unsigned i = 0; i < words; ++i) {
        const std::uint64_t difference = std::uint64_t(left[i]) - right[i] - borrow;
        result[i] = static_cast<std::uint32_t>(difference);
        borrow = difference >> 63;
    }
    return static_cast<std::uint32_t>(borrow);
}

std::uint32_t add_words(const U256& left, const U256& right, U256& result) {
    std::uint64_t carry = 0;
    for (unsigned i = 0; i < words; ++i) {
        const std::uint64_t sum = std::uint64_t(left[i]) + right[i] + carry;
        result[i] = static_cast<std::uint32_t>(sum);
        carry = sum >> 32;
    }
    return static_cast<std::uint32_t>(carry);
}

U256 reduce_once(const U256& value, std::uint32_t high, const U256& modulus) {
    U256 reduced{};
    const auto borrow = subtract(value, modulus, reduced);
    return select(value, reduced, high | (borrow ^ 1u));
}

Point choose_point(const Point& left, const Point& right, std::uint32_t bit) {
    return {select(left.x, right.x, bit), select(left.y, right.y, bit),
            left.infinity ^ ((left.infinity ^ right.infinity) & bit)};
}
}

U256 import_le(const Bytes32& bytes) {
    U256 result{};
    for (unsigned i = 0; i < bytes.size(); ++i)
        result[i / 4] |= std::uint32_t(bytes[i]) << (8 * (i % 4));
    return result;
}

Bytes32 export_le(const U256& value) {
    Bytes32 result{};
    for (unsigned i = 0; i < result.size(); ++i)
        result[i] = static_cast<std::uint8_t>(value[i / 4] >> (8 * (i % 4)));
    return result;
}

std::uint32_t scalar_bit(const U256& value, unsigned bit) {
    return (value[bit / 32] >> (bit % 32)) & 1u;
}

std::uint32_t nonzero(const U256& value) {
    std::uint32_t combined = 0;
    for (auto word : value) combined |= word;
    return (combined | (0u - combined)) >> 31;
}

std::uint32_t below(const U256& left, const U256& right) {
    U256 difference{};
    return subtract(left, right, difference);
}

U256 select(const U256& original, const U256& replacement, std::uint32_t bit) {
    U256 result{};
    const std::uint32_t mask = 0u - bit;
    for (unsigned i = 0; i < words; ++i)
        result[i] = original[i] ^ ((original[i] ^ replacement[i]) & mask);
    return result;
}

Modulus::Modulus(const U256& modulus) : modulus_(modulus) {
    subtract(modulus_, U256{2}, exponent_);
    // Находим -m[0]^-1 по модулю 2^32, затем R^2 mod m.
    for (unsigned i = 0; i < 5; ++i)
        factor_ *= 2u - modulus_[0] * factor_;
    factor_ = 0u - factor_;
    r_squared_ = one;
    for (unsigned i = 0; i < 512; ++i)
        r_squared_ = add(r_squared_, r_squared_);
}

U256 Modulus::encode(const U256& value) const {
    // Оба используемых модуля больше 2^255.
    return mul(reduce_once(value, 0, modulus_), r_squared_);
}

U256 Modulus::decode(const U256& value) const {
    return mul(value, one);
}

U256 Modulus::add(const U256& left, const U256& right) const {
    U256 sum{};
    const auto carry = add_words(left, right, sum);
    return reduce_once(sum, carry, modulus_);
}

U256 Modulus::sub(const U256& left, const U256& right) const {
    U256 diff{}, corrected{};
    const auto borrow = subtract(left, right, diff);
    add_words(diff, modulus_, corrected);
    return select(diff, corrected, borrow);
}

U256 Modulus::mul(const U256& left, const U256& right) const {
    std::array<std::uint32_t, 17> work{};
    for (unsigned i = 0; i < words; ++i) {
        std::uint64_t carry = 0;
        for (unsigned j = 0; j < words; ++j) {
            const auto sum = std::uint64_t(left[i]) * right[j] + work[i + j] + carry;
            work[i + j] = static_cast<std::uint32_t>(sum);
            carry = sum >> 32;
        }
        work[i + words] = static_cast<std::uint32_t>(carry);
    }
    // Каждый проход зануляет очередное младшее слово произведения.
    for (unsigned i = 0; i < words; ++i) {
        const std::uint32_t digit = work[i] * factor_;
        std::uint64_t carry = 0;
        for (unsigned j = 0; j < words; ++j) {
            const auto sum = std::uint64_t(digit) * modulus_[j] + work[i + j] + carry;
            work[i + j] = static_cast<std::uint32_t>(sum);
            carry = sum >> 32;
        }
        for (unsigned j = i + words; j < work.size(); ++j) {
            const auto sum = std::uint64_t(work[j]) + carry;
            work[j] = static_cast<std::uint32_t>(sum);
            carry = sum >> 32;
        }
    }
    U256 result{};
    for (unsigned i = 0; i < words; ++i) result[i] = work[i + words];
    return reduce_once(result, work[16], modulus_);
}

U256 Modulus::inverse(const U256& value) const {
    U256 result = encode(one);
    for (unsigned remaining = 256; remaining > 0; --remaining) {
        result = mul(result, result);
        // Ветка зависит от открытого фиксированного показателя m-2.
        if (scalar_bit(exponent_, remaining - 1)) result = mul(result, value);
    }
    return result;
}

Curve::Curve()
    : p_(p), q_(q), field_(p_), scalars_(q_), a_(field_.encode(a)), b_(field_.encode(b)),
      generator_{field_.encode(gx), field_.encode(gy), 0} {}

Point Curve::add(const Point& left, const Point& right) const {
    const auto dx = field_.sub(right.x, left.x);
    const auto dy = field_.sub(right.y, left.y);
    const auto same_x = nonzero(dx) ^ 1u;
    const auto same_point = same_x & (nonzero(dy) ^ 1u);
    const auto x_squared = field_.mul(left.x, left.x);
    const auto three_x_squared = field_.add(x_squared, field_.add(x_squared, x_squared));

    // Один обратный элемент: маска выбирает секущую или касательную.
    const auto numerator = select(dy, field_.add(three_x_squared, a_), same_point);
    const auto denominator = select(dx, field_.add(left.y, left.y), same_point);
    const auto slope = field_.mul(numerator, field_.inverse(denominator));
    const auto x = field_.sub(field_.sub(field_.mul(slope, slope), left.x), right.x);
    const auto y = field_.sub(field_.mul(slope, field_.sub(left.x, x)), left.y);

    // При нулевом знаменателе формальный результат заменяется на O.
    const auto finite = nonzero(denominator);
    const Point sum = choose_point(Point{}, Point{x, y, 0}, finite);
    return choose_point(choose_point(sum, right, left.infinity), left, right.infinity);
}

Point Curve::twice(const Point& point) const {
    return add(point, point);
}

Point Curve::multiply_public(const U256& scalar, const Point& point) const {
    Point result{};
    for (unsigned i = 256; i > 0; --i) {
        if (!result.infinity) result = twice(result);
        if (scalar_bit(scalar, i - 1)) result = add(result, point);
    }
    return result;
}

bool Curve::import_point(const U256& x, const U256& y, Point& output) const {
    if (!below(x, p_) || !below(y, p_)) return false;
    const auto fx = field_.encode(x);
    const auto fy = field_.encode(y);
    const auto lhs = field_.mul(fy, fy);
    const auto rhs = field_.add(field_.mul(fx, field_.add(field_.mul(fx, fx), a_)), b_);
    if (lhs != rhs) return false;
    output = {fx, fy, 0};
    return true;
}

U256 Curve::x_coordinate(const Point& point) const { return field_.decode(point.x); }
U256 Curve::y_coordinate(const Point& point) const { return field_.decode(point.y); }
