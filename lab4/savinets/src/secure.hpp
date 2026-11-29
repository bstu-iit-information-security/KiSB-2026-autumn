#pragma once
#include "curve.hpp"

namespace lab4 {
Point multiply_joye(const UInt& scalar, const Point& point);
bool valid_key(const UInt& scalar);
bool random_scalar(UInt& scalar);
}
