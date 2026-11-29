#pragma once

#include "edwards.hpp"

namespace lab4::protocols {

using PublicKey = edwards::Encoded;
using Seed = Bytes<32>;
using Signature = Bytes<64>;
using Digest = Bytes<64>;

struct DhKeyPair {
    edwards::ScalarBytes private_key;
    PublicKey public_key;
};

Digest sha512(std::string_view bytes);
Seed make_seed();
PublicKey signing_public_key(const Seed& seed);
Signature sign(const Seed& seed, std::string_view message);
bool verify(const PublicKey& key, std::string_view message, const Signature& signature);

DhKeyPair make_dh_key_pair();
PublicKey dh_public_key(const edwards::ScalarBytes& private_key);
std::optional<edwards::Affine> dh_shared_point(const edwards::ScalarBytes& private_key,
                                               const PublicKey& peer_key);

}  // namespace lab4::protocols
