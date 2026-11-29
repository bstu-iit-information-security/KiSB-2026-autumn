#include "protocols.hpp"
#include "constant_time.hpp"

#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <bcrypt.h>

#include <algorithm>
#include <initializer_list>
#include <limits>

namespace lab4::protocols {
namespace {

using edwards::Point;
using edwards::ScalarBytes;

void check_cng(NTSTATUS status, const char* message) {
    if (status < 0) throw std::runtime_error(message);
}

class Sha512Provider {
public:
    Sha512Provider() {
        check_cng(BCryptOpenAlgorithmProvider(&handle, BCRYPT_SHA512_ALGORITHM, nullptr, 0),
                  "could not open the CNG SHA-512 provider");
    }
    ~Sha512Provider() { BCryptCloseAlgorithmProvider(handle, 0); }

    Sha512Provider(const Sha512Provider&) = delete;
    Sha512Provider& operator=(const Sha512Provider&) = delete;

    BCRYPT_ALG_HANDLE handle = nullptr;
};

class Sha512Hash {
public:
    explicit Sha512Hash(BCRYPT_ALG_HANDLE provider) {
        check_cng(BCryptCreateHash(provider, &handle, nullptr, 0, nullptr, 0, 0),
                  "could not create a SHA-512 hash");
    }
    ~Sha512Hash() { BCryptDestroyHash(handle); }

    Sha512Hash(const Sha512Hash&) = delete;
    Sha512Hash& operator=(const Sha512Hash&) = delete;

    BCRYPT_HASH_HANDLE handle = nullptr;
};

Digest hash_parts(std::initializer_list<std::string_view> parts) {
    const Sha512Provider provider;
    const Sha512Hash hash(provider.handle);
    for (auto data : parts) {
        while (!data.empty()) {
            const auto length = std::min<std::size_t>(data.size(), std::numeric_limits<ULONG>::max());
            // BCryptHashData reads the input. Its signature uses a non-const pointer.
            auto* input = reinterpret_cast<PUCHAR>(const_cast<char*>(data.data()));
            check_cng(BCryptHashData(hash.handle, input, static_cast<ULONG>(length), 0),
                      "could not update SHA-512");
            data.remove_prefix(length);
        }
    }
    Digest digest{};
    check_cng(BCryptFinishHash(hash.handle, digest.data(), digest.size(), 0),
              "could not finish SHA-512");
    return digest;
}

template <std::size_t N>
std::string_view byte_view(const Bytes<N>& bytes) {
    return {reinterpret_cast<const char*>(bytes.data()), bytes.size()};
}

template <std::size_t N>
void random_bytes(Bytes<N>& bytes) {
    static_assert(N <= std::numeric_limits<ULONG>::max());
    check_cng(BCryptGenRandom(nullptr, bytes.data(), bytes.size(), BCRYPT_USE_SYSTEM_PREFERRED_RNG),
              "system random number generator failed");
}

ScalarBytes pruned_scalar(const Digest& expanded_seed) {
    ScalarBytes result{};
    std::copy_n(expanded_seed.begin(), result.size(), result.begin());
    result.front() &= 248;
    result.back() &= 63;
    result.back() |= 64;
    return result;
}

ScalarBytes reduced_scalar(const ScalarBytes& scalar) {
    Bytes<64> wide{};
    std::copy(scalar.begin(), scalar.end(), wide.begin());
    return ct::reduce_scalar(wide);
}

std::optional<Point> decode_nonzero_subgroup(const PublicKey& key) {
    const auto point = edwards::decode(key);
    if (!point) return std::nullopt;
    const auto neutral = edwards::identity();
    if (edwards::equal(*point, neutral)) return std::nullopt;
    if (!edwards::equal(edwards::multiply_public(edwards::order, *point), neutral)) {
        return std::nullopt;
    }
    return point;
}

ScalarBytes challenge(const PublicKey& nonce, const PublicKey& key, std::string_view message) {
    return ct::reduce_scalar(hash_parts({byte_view(nonce), byte_view(key), message}));
}

bool valid_dh_scalar(const ScalarBytes& scalar) {
    return (ct::canonical_scalar(scalar) & ct::nonzero_scalar(scalar)) != 0;
}

ScalarBytes random_dh_scalar() {
    ScalarBytes selected{};
    // 128 candidates from [0, 2^253); select the first candidate in (0, q).
    // One system RNG call and one fixed scan, including after a candidate is found.
    Bytes<128 * 32> entropy{};
    random_bytes(entropy);
    std::uint64_t found = 0;
    for (std::size_t i = 0; i < 128; ++i) {
        ScalarBytes candidate{};
        std::copy_n(entropy.data() + i * candidate.size(), candidate.size(), candidate.data());
        candidate.back() &= 0x1f;
        const auto valid = ct::canonical_scalar(candidate) & ct::nonzero_scalar(candidate);
        const auto select = std::uint64_t{0} - (valid & (found ^ 1));
        selected = ct::select_scalar(selected, candidate, select);
        found |= valid;
        SecureZeroMemory(candidate.data(), candidate.size());
    }
    SecureZeroMemory(entropy.data(), entropy.size());
    if (found == 0) throw std::runtime_error("no valid ECDH scalar among 128 candidates");
    return selected;
}

}  // namespace

Digest sha512(std::string_view bytes) {
    return hash_parts({bytes});
}

Seed make_seed() {
    Seed seed{};
    random_bytes(seed);
    return seed;
}

PublicKey signing_public_key(const Seed& seed) {
    const auto expanded = sha512(byte_view(seed));
    return edwards::encode(ct::secure_multiply(pruned_scalar(expanded), edwards::base()));
}

Signature sign(const Seed& seed, std::string_view message) {
    // Pure Ed25519, RFC 8032 §5.1.6, without prehash or context.
    const auto expanded = sha512(byte_view(seed));
    const auto a = pruned_scalar(expanded);
    const auto key = edwards::encode(ct::secure_multiply(a, edwards::base()));
    const auto prefix = byte_view(expanded).substr(32);
    const auto r = ct::reduce_scalar(hash_parts({prefix, message}));
    const auto nonce = edwards::encode(ct::secure_multiply(r, edwards::base()));
    const auto k = challenge(nonce, key, message);
    const auto s = ct::scalar_multiply_add(r, k, reduced_scalar(a));

    Signature result{};
    std::copy(nonce.begin(), nonce.end(), result.begin());
    std::copy(s.begin(), s.end(), result.begin() + nonce.size());
    return result;
}

bool verify(const PublicKey& key, std::string_view message, const Signature& signature) {
    PublicKey nonce{};
    ScalarBytes s{};
    std::copy_n(signature.begin(), nonce.size(), nonce.begin());
    std::copy_n(signature.begin() + nonce.size(), s.size(), s.begin());
    if (ct::canonical_scalar(s) == 0) return false;

    const auto public_point = decode_nonzero_subgroup(key);
    const auto nonce_point = edwards::decode(nonce);
    if (!public_point || !nonce_point) return false;
    // Check membership of R explicitly, allowing R = O for the case r = 0.
    if (!edwards::equal(edwards::multiply_public(edwards::order, *nonce_point),
                        edwards::identity())) return false;

    const auto k = challenge(nonce, key, message);
    const auto left = edwards::multiply_public(s, edwards::base());
    const auto right = edwards::add(*nonce_point, edwards::multiply_public(k, *public_point));
    // RFC 8032 §5.1.7 allows this equation without multiplying both sides by 8.
    return edwards::equal(left, right);
}

DhKeyPair make_dh_key_pair() {
    const auto scalar = random_dh_scalar();
    return {scalar, edwards::encode(ct::secure_multiply(scalar, edwards::base()))};
}

PublicKey dh_public_key(const ScalarBytes& private_key) {
    if (!valid_dh_scalar(private_key)) throw std::invalid_argument("ECDH scalar must be in (0, q)");
    return edwards::encode(ct::secure_multiply(private_key, edwards::base()));
}

std::optional<edwards::Affine> dh_shared_point(const ScalarBytes& private_key,
                                               const PublicKey& peer_key) {
    if (!valid_dh_scalar(private_key)) return std::nullopt;
    const auto peer = decode_nonzero_subgroup(peer_key);
    if (!peer) return std::nullopt;
    return edwards::affine(ct::secure_multiply(private_key, *peer));
}

}  // namespace lab4::protocols
