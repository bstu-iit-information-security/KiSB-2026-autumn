#pragma once
#include <array>
#include <cstdint>
#include <string_view>

namespace lab4 {
using Word = std::uint64_t;
using UInt = std::array<Word, 4>;
constexpr UInt one{1}, zero{};

bool read_hex(std::string_view text, UInt& out);
void print_hex(const UInt& x);
Word equal_bit(const UInt& x, const UInt& y);
UInt select(const UInt& x, const UInt& y, Word take_y);
Word scalar_bit(const UInt& x, unsigned i);

struct Mod {
    UInt modulus, r2;
    Word n0;
    bool contains(const UInt& x) const;
    UInt reduce(const UInt& x) const;
    UInt encode(const UInt& x) const;
    UInt decode(const UInt& x) const;
    UInt add(const UInt& x, const UInt& y) const;
    UInt sub(const UInt& x, const UInt& y) const;
    UInt mul(const UInt& x, const UInt& y) const;
    UInt inverse(const UInt& x) const;
};
extern const Mod field, order;

// Jacobian: affine x=X/Z², y=Y/Z³; Z=0 denotes infinity.
// Coordinates are stored as Montgomery residues modulo p.
struct Point { UInt x, y, z; };
extern const Point infinity, generator;
Point affine_point(const UInt& x, const UInt& y);
bool on_curve(const UInt& x, const UInt& y);
std::array<UInt, 2> affine_coordinates(const Point& p);
Point point_double(const Point& p);
Point point_add(const Point& p, const Point& q);
Point point_select(const Point& p, const Point& q, Word take_q);
Point multiply_reference(const UInt& k, const Point& p);
}
