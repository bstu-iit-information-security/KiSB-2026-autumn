#pragma once

#include "edwards.hpp"

namespace lab4::ct {

using edwards::Point;
using edwards::ScalarBytes;

// With mask = 0 or all ones, select keep or take, respectively.
ScalarBytes select_scalar(const ScalarBytes& keep, const ScalarBytes& take,
                          std::uint64_t mask);
std::uint64_t canonical_scalar(const ScalarBytes& scalar);
std::uint64_t nonzero_scalar(const ScalarBytes& scalar);
ScalarBytes reduce_scalar(const Bytes<64>& wide);
ScalarBytes scalar_multiply_add(const ScalarBytes& r, const ScalarBytes& k,
                                const ScalarBytes& a);

Point secure_multiply(const ScalarBytes& scalar, const Point& point);

}  // namespace lab4::ct
