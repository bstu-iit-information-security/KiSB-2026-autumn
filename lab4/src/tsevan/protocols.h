#pragma once

#include "curve.h"

struct Signature {
    std::array<std::uint8_t, 16> r{};
    Bytes32 s{};
};

Point public_key(const Curve& curve, const U256& private_key);
bool ecdh(const Curve& curve, const U256& private_key, const Point& peer, U256& shared_x);
bool sign(const Curve& curve, const U256& private_key, const Bytes32& hash,
          Signature& signature);
bool verify(const Curve& curve, const Point& key, const Bytes32& hash,
            const Signature& signature);
