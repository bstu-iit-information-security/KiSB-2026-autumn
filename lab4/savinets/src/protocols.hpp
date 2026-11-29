#pragma once
#include "curve.hpp"

namespace lab4 {
struct KeyPair { UInt secret; Point public_key; };
struct Signature { UInt r, s; };
bool generate_key(KeyPair& key);
bool shared_secret(const UInt& secret, const UInt& x, const UInt& y, UInt& out);
bool sign_digest(const UInt& secret, const UInt& digest, Signature& out);
bool verify_digest(const UInt& x, const UInt& y, const UInt& digest, const Signature& sig);
}
