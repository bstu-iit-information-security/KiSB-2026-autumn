#pragma once

#include "hex.hpp"

#include <optional>

namespace lab4::edwards {

using Encoded = Bytes<32>;
using ScalarBytes = Bytes<32>;

inline constexpr auto prime = integer_hex<32>(
    "7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffed");
inline constexpr auto order = integer_hex<32>(
    "1000000000000000000000000000000014def9dea2f79cd65812631a5cf5d3ed");

struct Field {
    // Canonical representative in five limbs of 51 bits, least significant first.
    std::array<std::uint64_t, 5> limb;
};

// field_from_bytes requires a representative below p.
Field field_from_bytes(const Encoded& canonical);
Encoded field_to_bytes(const Field& value);
Field operator+(const Field& left, const Field& right);
Field operator-(const Field& left, const Field& right);
Field operator*(const Field& left, const Field& right);
Field inverse(const Field& nonzero);

struct Point {
    Field x;
    Field y;
    Field z;
};

struct Affine {
    Field x;
    Field y;
};

const Point& base();
Point identity();
Point add(const Point& left, const Point& right);
Point twice(const Point& point);
Point negate(const Point& point);
Affine affine(const Point& point);
Encoded encode(const Affine& point);
Encoded encode(const Point& point);
std::optional<Point> decode(const Encoded& compressed);
bool equal(const Point& left, const Point& right);

// Classic Double-and-Add, for public scalars only.
Point multiply_public(const ScalarBytes& scalar, const Point& point);

}  // namespace lab4::edwards
