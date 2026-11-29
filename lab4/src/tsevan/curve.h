#pragma once

#include <array>
#include <cstdint>

using U256 = std::array<std::uint32_t, 8>;
using Bytes32 = std::array<std::uint8_t, 32>;

U256 import_le(const Bytes32& bytes);
Bytes32 export_le(const U256& value);
std::uint32_t scalar_bit(const U256& value, unsigned bit);
std::uint32_t nonzero(const U256& value);
std::uint32_t below(const U256& left, const U256& right);
U256 select(const U256& original, const U256& replacement, std::uint32_t bit);

class Modulus {
public:
    explicit Modulus(const U256& modulus);
    U256 encode(const U256& value) const;
    U256 decode(const U256& value) const;
    U256 add(const U256& left, const U256& right) const;
    U256 sub(const U256& left, const U256& right) const;
    U256 mul(const U256& left, const U256& right) const;
    U256 inverse(const U256& value) const;

private:
    U256 modulus_;
    U256 exponent_;
    U256 r_squared_{};
    std::uint32_t factor_ = 1;
};

struct Point {
    U256 x{};
    U256 y{};
    std::uint32_t infinity = 1;
};

// Для операций координаты хранятся в представлении Монтгомери.
class Curve {
public:
    Curve();
    Point add(const Point& left, const Point& right) const;
    Point twice(const Point& point) const;
    Point multiply_public(const U256& scalar, const Point& point) const;
    bool import_point(const U256& x, const U256& y, Point& output) const;
    U256 x_coordinate(const Point& point) const;
    U256 y_coordinate(const Point& point) const;
    const Point& generator() const { return generator_; }
    const U256& order() const { return q_; }
    const Modulus& scalar_field() const { return scalars_; }

private:
    U256 p_, q_;
    Modulus field_, scalars_;
    U256 a_, b_;
    Point generator_;
};
