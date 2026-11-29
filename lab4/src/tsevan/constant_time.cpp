#include "constant_time.h"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>

namespace {
void swap_words(U256& left, U256& right, std::uint32_t mask) {
    for (unsigned i = 0; i < left.size(); ++i) {
        const auto diff = (left[i] ^ right[i]) & mask;
        left[i] ^= diff;
        right[i] ^= diff;
    }
}

void swap_points(Point& left, Point& right, std::uint32_t bit) {
    const auto mask = 0u - bit;
    swap_words(left.x, right.x, mask);
    swap_words(left.y, right.y, mask);
    const auto diff = (left.infinity ^ right.infinity) & mask;
    left.infinity ^= diff;
    right.infinity ^= diff;
}
}

void wipe(U256& value) {
    SecureZeroMemory(value.data(), sizeof(value));
}

bool first_valid_scalar(const Candidates& candidates, const U256& order, U256& result) {
    result = {};
    std::uint32_t found = 0;
    for (const auto& bytes : candidates) {
        auto candidate = import_le(bytes);
        const auto valid = nonzero(candidate) & below(candidate, order);
        result = select(result, candidate, valid & (found ^ 1u));
        found |= valid;
        wipe(candidate);
    }
    return found != 0;
}

bool random_scalar(const U256& order, U256& result) {
    Candidates candidates{};
    const auto size = static_cast<ULONG>(sizeof(candidates));
    const auto status = BCryptGenRandom(nullptr, reinterpret_cast<PUCHAR>(&candidates), size,
                                         BCRYPT_USE_SYSTEM_PREFERRED_RNG);
    if (status < 0) {
        SecureZeroMemory(candidates.data(), sizeof(candidates));
        wipe(result);
        return false;
    }
    const bool ok = first_valid_scalar(candidates, order, result);
    SecureZeroMemory(candidates.data(), sizeof(candidates));
    return ok;
}

Point multiply_secret(const Curve& curve, const U256& scalar, const Point& point) {
    Point r0{}, r1 = point;
    for (unsigned i = 256; i > 0; --i) {
        const auto bit = scalar_bit(scalar, i - 1);
        swap_points(r0, r1, bit);
        r1 = curve.add(r0, r1);
        r0 = curve.twice(r0);
        swap_points(r0, r1, bit);
    }
    return r0;
}
