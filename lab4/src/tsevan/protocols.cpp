#include "protocols.h"
#include "belt_hash.h"
#include "constant_time.h"

#include <algorithm>

namespace {
// Фиксированное представление OID belt-hash. Форматы ключей не разбираются.
constexpr std::array<std::uint8_t, 11> hash_oid{
    0x06, 0x09, 0x2a, 0x70, 0x00, 0x02, 0x00, 0x22, 0x65, 0x1f, 0x51};

std::array<std::uint8_t, 16> challenge(const Curve& curve, const Point& point,
                                      const Bytes32& hash) {
    std::array<std::uint8_t, 75> input{};
    const auto x = export_le(curve.x_coordinate(point));
    auto out = std::copy(hash_oid.begin(), hash_oid.end(), input.begin());
    out = std::copy(x.begin(), x.end(), out);
    std::copy(hash.begin(), hash.end(), out);
    const auto digest = belt_hash(input.data(), input.size());
    std::array<std::uint8_t, 16> r{};
    std::copy_n(digest.begin(), r.size(), r.begin());
    return r;
}

U256 signature_multiplier(const std::array<std::uint8_t, 16>& r) {
    Bytes32 bytes{};
    std::copy(r.begin(), r.end(), bytes.begin());
    bytes[16] = 1;
    return import_le(bytes);
}
}

Point public_key(const Curve& curve, const U256& private_key) {
    return multiply_secret(curve, private_key, curve.generator());
}

bool ecdh(const Curve& curve, const U256& private_key, const Point& peer, U256& shared_x) {
    // peer получена из public_key или проверена через import_point.
    if (peer.infinity) return false;
    const auto shared = multiply_secret(curve, private_key, peer);
    if (shared.infinity) return false;
    shared_x = curve.x_coordinate(shared);
    return true;
}

bool sign(const Curve& curve, const U256& private_key, const Bytes32& hash,
          Signature& signature) {
    U256 nonce{};
    if (!random_scalar(curve.order(), nonce)) return false;
    const auto point = multiply_secret(curve, nonce, curve.generator());
    signature.r = challenge(curve, point, hash);

    const auto& field = curve.scalar_field();
    auto d = field.encode(private_key);
    auto k = field.encode(nonce);
    auto term = field.mul(field.encode(signature_multiplier(signature.r)), d);
    const auto e = field.encode(import_le(hash));
    signature.s = export_le(field.decode(field.sub(field.sub(k, term), e)));
    wipe(nonce);
    wipe(d);
    wipe(k);
    wipe(term);
    return true;
}

bool verify(const Curve& curve, const Point& key, const Bytes32& hash,
            const Signature& signature) {
    const auto s = import_le(signature.s);
    if (key.infinity || !below(s, curve.order())) return false;
    const auto& field = curve.scalar_field();
    const auto e = field.encode(import_le(hash));
    const auto u = field.decode(field.add(field.encode(s), e));
    const auto v = signature_multiplier(signature.r);
    const auto point = curve.add(curve.multiply_public(u, curve.generator()),
                                 curve.multiply_public(v, key));
    return !point.infinity && challenge(curve, point, hash) == signature.r;
}
