#include "secure.hpp"
#if defined(__APPLE__)
#include <sys/random.h>
#else
#include <unistd.h>
#endif

namespace lab4 {
Point multiply_joye(const UInt& scalar, const Point& point) {
    Point r0 = infinity;
    Point r1 = point;
    // Algorithm 1 (Joye, CHES 2007): for bit b replace R[1-b]
    // by 2*R[1-b]+R[b], without indexing the register pair with b.
    for (unsigned i = 0; i < 256; ++i) {
        const Word b = scalar_bit(scalar, i);
        const Point keep = point_select(r0, r1, b);
        const Point target = point_select(r1, r0, b);
        const Point updated = point_add(point_double(target), keep);
        r0 = point_select(keep, updated, b);
        r1 = point_select(updated, keep, b);
    }
    return r0;
}

bool valid_key(const UInt& scalar) {
    return (Word(order.contains(scalar)) & (1 ^ equal_bit(scalar, zero))) != 0;
}

bool random_scalar(UInt& scalar) {
    do {
        if (getentropy(scalar.data(), sizeof scalar) != 0) return false;
    } while (!valid_key(scalar));
    return true;
}
}
