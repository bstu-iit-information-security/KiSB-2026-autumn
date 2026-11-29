#include "constant_time.hpp"
#include "protocols.hpp"

#include <algorithm>
#include <iostream>

namespace {

using namespace lab4;
namespace ec = lab4::edwards;
namespace proto = lab4::protocols;

struct Vector {
    proto::Seed seed;
    proto::PublicKey public_key;
    std::string_view message;
    proto::Digest hash;
    proto::Signature signature;
};

// The seeds, messages, public keys and signatures are from RFC 8032 §7.1.
constexpr Vector vectors[]{
    {
        parse_hex<32>("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"),
        parse_hex<32>("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"),
        "",
        parse_hex<64>("cf83e1357eefb8bdf1542850d66d8007d620e4050b5715dc83f4a921d36ce9ce47"
                      "d0d13c5d85f2b0ff8318d2877eec2f63b931bd47417a81a538327af927da3e"),
        parse_hex<64>("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                      "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    },
    {
        parse_hex<32>("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb"),
        parse_hex<32>("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"),
        "72",
        parse_hex<64>("a882f0ac848b0b6b4ca7b42bfa1d266afd0ddeba9204ae57a984a69376d59816b"
                      "1ef3f4d442ea8a70396067ff5b70e0ae8eab3935b617b8e366d8e35c3bfe14c"),
        parse_hex<64>("92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
                      "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")
    },
    {
        parse_hex<32>("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7"),
        parse_hex<32>("fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025"),
        "af82",
        parse_hex<64>("6dd8afe040a8b72e1d38ec187fa34d557cfe0ef9078bac3d5e979aff1e5a23789"
                      "675cbed8f54c5e32efef2ada3e34ef88bc4a0d432d77b763bc095b196e55cbf"),
        parse_hex<64>("6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac"
                      "18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a")
    }
};

constexpr auto alice_scalar = integer_hex<32>(
    "0000000000000000000000000000000000000000000000000000000000000005");
constexpr auto bob_scalar = integer_hex<32>(
    "0000000000000000000000000000000000000000000000000000000000000007");
constexpr auto alice_key = parse_hex<32>(
    "edc876d6831fd2105d0b4389ca2e283166469289146e2ce06faefe98b22548df");
constexpr auto bob_key = parse_hex<32>(
    "b862409fb5c4c4123df2abf7462b88f041ad36dd6864ce872fd5472be363c5b1");
constexpr auto shared_x = parse_hex<32>(
    "ebf67082b2e574d4c80b33b9c3f5d2acf357a380bd460edc5fc0825bb268d07e");
constexpr auto shared_y = parse_hex<32>(
    "d3b7216adbb1973b1c683a947fdf701d5562a45765d404a7cc8cda87a183da01");
constexpr auto mixed_torsion = parse_hex<32>(
    "9599999999999999999999999999999999999999999999999999999999999919");
constexpr auto non_curve = parse_hex<32>(
    "0200000000000000000000000000000000000000000000000000000000000000");

std::string message_bytes(std::string_view hex) {
    if (hex.size() % 2 != 0) throw std::invalid_argument("message must have an even hex length");
    std::string message(hex.size() / 2, '\0');
    for (std::size_t i = 0; i < message.size(); ++i) {
        message[i] = static_cast<char>(hex_byte(hex[2 * i], hex[2 * i + 1]));
    }
    return message;
}

void print_affine(const ec::Affine& point) {
    std::cout << "X=" << hex_of(ec::field_to_bytes(point.x)) << '\n'
              << "Y=" << hex_of(ec::field_to_bytes(point.y)) << '\n';
}

void print_point(const ec::Point& point) {
    const auto xy = ec::affine(point);
    print_affine(xy);
    std::cout << "compressed=" << hex_of(ec::encode(xy)) << '\n';
}

ec::Point read_point(std::string_view text) {
    const auto point = ec::decode(parse_hex<32>(text));
    if (!point) throw std::invalid_argument("invalid point encoding");
    return *point;
}

void expect(bool condition, const char* description) {
    if (!condition) throw std::runtime_error(description);
}

void test_algebra() {
    const auto& base = ec::base();
    const auto neutral = ec::identity();
    const auto doubled = ec::twice(base);
    const auto tripled = ec::add(base, doubled);
    const auto expected_double = parse_hex<32>(
        "c9a3f86aae465f0e56513864510f3997561fa2c9e85ea21dc2292309f3cd6022");
    const auto expected_triple = parse_hex<32>(
        "d4b4f5784868c3020403246717ec169ff79e26608ea126a1ab69ee77d1b16712");

    expect(ec::encode(doubled) == expected_double, "2B differs from affine reference");
    expect(ec::encode(tripled) == expected_triple, "3B differs from affine reference");
    expect(ec::equal(ec::add(base, neutral), base), "B + O != B");
    expect(ec::equal(ec::add(neutral, base), base), "O + B != B");
    expect(ec::equal(ec::add(base, ec::negate(base)), neutral), "B + (-B) != O");
    expect(ec::equal(ec::twice(neutral), neutral), "2O != O");
    const auto order_four = ec::decode({}).value();
    const auto order_two = ec::twice(order_four);
    const auto expected_order_two = integer_hex<32>(
        "7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffec");
    expect(ec::encode(order_two) == expected_order_two, "2(±sqrt(-1), 0) != (0,-1)");
    expect(ec::equal(ec::twice(order_two), neutral), "2(0,-1) != O");
    expect(ec::equal(ct::secure_multiply(ec::order, base), neutral), "[q]B != O");
    expect(ec::equal(ct::secure_multiply({}, base), neutral), "[0]B != O");

    const auto factor = ec::field_from_bytes(alice_scalar);
    const ec::Point scaled{base.x * factor, base.y * factor, base.z * factor};
    expect(ec::equal(ec::add(scaled, base), doubled), "addition not invariant under rescaling");
    expect(ec::equal(ct::secure_multiply(bob_scalar, scaled), ec::multiply_public(bob_scalar, base)),
           "masked and classic multiplication differ");
    std::cout << "Unified addition and doubling, group identities, projective scaling: OK\n"
              << "2B=" << hex_of(ec::encode(doubled)) << '\n'
              << "3B=" << hex_of(ec::encode(tripled)) << '\n';
}

void test_signatures() {
    unsigned index = 0;
    for (const auto& vector : vectors) {
        const auto message = message_bytes(vector.message);
        const auto hash = proto::sha512(message);
        const auto public_key = proto::signing_public_key(vector.seed);
        const auto signature = proto::sign(vector.seed, message);
        expect(hash == vector.hash, "message SHA-512 differs from reference");
        expect(public_key == vector.public_key, "public key differs from RFC 8032");
        expect(signature == vector.signature, "signature differs from RFC 8032");
        expect(proto::verify(public_key, message, signature), "valid signature rejected");
        std::cout << "RFC 8032 TEST " << ++index << " OK"
                  << " M=" << (vector.message.empty() ? "(empty)" : vector.message) << '\n'
                  << "SHA-512(M)=" << hex_of(hash) << '\n'
                  << "A=" << hex_of(public_key) << '\n'
                  << "R||S=" << hex_of(signature) << '\n';
    }

    const auto& vector = vectors[1];
    const auto message = message_bytes(vector.message);
    auto tampered = vector.signature;
    tampered[32] ^= 1;
    Bytes<32> tampered_s{};
    std::copy_n(tampered.begin() + 32, tampered_s.size(), tampered_s.begin());
    expect(ct::canonical_scalar(tampered_s) != 0, "tampered S unexpectedly noncanonical");
    expect(!proto::verify(vector.public_key, message, tampered), "tampered S accepted");
    std::cout << "S[0]: 08 -> 09, canonical S, verification: REJECTED\n"
              << "R||S'=" << hex_of(tampered) << '\n';

    auto noncanonical_s = vector.signature;
    std::copy(ec::order.begin(), ec::order.end(), noncanonical_s.begin() + 32);
    expect(!proto::verify(vector.public_key, message, noncanonical_s), "S=q accepted");
    expect(!proto::verify(vector.public_key, message_bytes("73"), vector.signature),
           "tampered message accepted");
    expect(!proto::verify(vectors[0].public_key, message, vector.signature), "wrong public key accepted");
    expect(!proto::verify(ec::encode(ec::identity()), message, vector.signature), "neutral public key accepted");
    expect(!proto::verify(mixed_torsion, message, vector.signature), "mixed-subgroup public key accepted");
    std::cout << "Verify rejects S=q, altered M, wrong key, neutral key and mixed-subgroup key: OK\n";
}

void show_exchange(const proto::DhKeyPair& alice, const proto::DhKeyPair& bob, bool fixture) {
    const auto k_alice = proto::dh_shared_point(alice.private_key, bob.public_key);
    const auto k_bob = proto::dh_shared_point(bob.private_key, alice.public_key);
    expect(k_alice.has_value() && k_bob.has_value(), "valid ECDH public key rejected");

    const auto alice_x = ec::field_to_bytes(k_alice->x);
    const auto alice_y = ec::field_to_bytes(k_alice->y);
    const auto bob_x = ec::field_to_bytes(k_bob->x);
    const auto bob_y = ec::field_to_bytes(k_bob->y);
    expect(alice_x == bob_x && alice_y == bob_y, "shared ECDH points differ");
    if (fixture) {
        expect(alice.public_key == alice_key && bob.public_key == bob_key, "ECDH public keys differ from reference");
        expect(alice_x == shared_x && alice_y == shared_y, "shared point differs from affine reference");
    }

    std::cout << "Alice Q=" << hex_of(alice.public_key) << '\n'
              << "Bob Q=" << hex_of(bob.public_key) << '\n'
              << "Alice Shared Secret (X)=" << hex_of(alice_x) << '\n'
              << "Bob Shared Secret (X)=" << hex_of(bob_x) << '\n'
              << "Shared point Y=" << hex_of(alice_y) << '\n'
              << "Edwards ECDH: MATCH\n";
}

void test_ecdh() {
    std::cout << "ECDH fixture d_A=5, d_B=7\n";
    show_exchange({alice_scalar, proto::dh_public_key(alice_scalar)},
                  {bob_scalar, proto::dh_public_key(bob_scalar)}, true);
    auto negative_zero = ec::encode(ec::identity());
    negative_zero.back() |= 0x80;
    expect(!proto::dh_shared_point(alice_scalar, ec::prime), "noncanonical y accepted");
    expect(!proto::dh_shared_point(alice_scalar, non_curve), "non-curve point accepted");
    expect(!proto::dh_shared_point(alice_scalar, negative_zero), "negative zero accepted");
    expect(!proto::dh_shared_point(alice_scalar, ec::encode(ec::identity())), "neutral peer accepted");
    expect(!proto::dh_shared_point(alice_scalar, {}), "order-4 peer accepted");
    expect(ec::decode(mixed_torsion).has_value(), "mixed torsion fixture is not on the curve");
    expect(!proto::dh_shared_point(alice_scalar, mixed_torsion), "mixed-subgroup peer accepted");
    expect(!proto::dh_shared_point({}, bob_key), "zero private scalar accepted");
    expect(!proto::dh_shared_point(ec::order, bob_key), "private scalar q accepted");
    std::cout << "ECDH rejects invalid point encodings, small-order and mixed-subgroup peers, and invalid scalars: OK\n";
}

void usage() {
    std::cerr << "lab4 self-test\n"
              << "lab4 ecdh-demo\n"
              << "lab4 ecdh-public SCALAR_HEX\n"
              << "lab4 ecdh-shared SCALAR_HEX PEER_HEX\n"
              << "lab4 ed25519-keygen\n"
              << "lab4 ed25519-public SEED_HEX\n"
              << "lab4 sign SEED_HEX MESSAGE_HEX\n"
              << "lab4 verify PUBLIC_KEY_HEX MESSAGE_HEX SIGNATURE_HEX\n"
              << "lab4 point-add ENCODED_POINT_HEX ENCODED_POINT_HEX\n"
              << "lab4 point-double ENCODED_POINT_HEX\n";
}

int run(int argc, char** argv) {
    const std::string_view command = argc > 1 ? argv[1] : "";
    if (command == "self-test" && argc == 2) {
        test_algebra();
        test_signatures();
        test_ecdh();
        std::cout << "All checks passed\n";
        return 0;
    }
    if (command == "ecdh-demo" && argc == 2) {
        const auto alice = proto::make_dh_key_pair();
        const auto bob = proto::make_dh_key_pair();
        show_exchange(alice, bob, false);
        return 0;
    }
    if (command == "ecdh-public" && argc == 3) {
        const auto key = proto::dh_public_key(parse_hex<32>(argv[2]));
        print_point(ec::decode(key).value());
        return 0;
    }
    if (command == "ecdh-shared" && argc == 4) {
        const auto point = proto::dh_shared_point(parse_hex<32>(argv[2]), parse_hex<32>(argv[3]));
        if (!point) throw std::invalid_argument("invalid ECDH private scalar or peer point");
        print_affine(*point);
        return 0;
    }
    if (command == "ed25519-keygen" && argc == 2) {
        const auto seed = proto::make_seed();
        std::cout << "seed=" << hex_of(seed) << '\n'
                  << "public=" << hex_of(proto::signing_public_key(seed)) << '\n';
        return 0;
    }
    if (command == "ed25519-public" && argc == 3) {
        const auto key = proto::signing_public_key(parse_hex<32>(argv[2]));
        std::cout << hex_of(key) << '\n';
        return 0;
    }
    if (command == "sign" && argc == 4) {
        std::cout << hex_of(proto::sign(parse_hex<32>(argv[2]), message_bytes(argv[3]))) << '\n';
        return 0;
    }
    if (command == "verify" && argc == 5) {
        const bool valid = proto::verify(parse_hex<32>(argv[2]), message_bytes(argv[3]), parse_hex<64>(argv[4]));
        std::cout << (valid ? "VALID\n" : "INVALID\n");
        return valid ? 0 : 2;
    }
    if (command == "point-add" && argc == 4) {
        print_point(ec::add(read_point(argv[2]), read_point(argv[3])));
        return 0;
    }
    if (command == "point-double" && argc == 3) {
        print_point(ec::twice(read_point(argv[2])));
        return 0;
    }
    usage();
    return 1;
}

}  // namespace

int main(int argc, char** argv) {
    try {
        return run(argc, argv);
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << '\n';
        return 1;
    }
}
