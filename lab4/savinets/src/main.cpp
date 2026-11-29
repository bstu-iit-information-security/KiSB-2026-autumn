#include "curve.hpp"
#include "protocols.hpp"
#include "secure.hpp"
#include <cstdio>

using namespace lab4;

static void print_pair(const UInt& x, const UInt& y) {
    print_hex(x);
    std::putchar(' ');
    print_hex(y);
    std::putchar('\n');
}

static void print_point(const Point& p) {
    if (equal_bit(p.z, zero)) {
        std::puts("INFINITY");
    } else {
        const auto xy = affine_coordinates(p);
        print_pair(xy[0], xy[1]);
    }
}

static bool demo() {
    KeyPair alice, bob;
    if (!generate_key(alice) || !generate_key(bob)) return false;
    const auto a = affine_coordinates(alice.public_key);
    const auto b = affine_coordinates(bob.public_key);
    UInt s_a, s_b;
    if (!shared_secret(alice.secret, b[0], b[1], s_a) ||
        !shared_secret(bob.secret, a[0], a[1], s_b)) return false;
    std::printf("Alice X Y: "); print_pair(a[0], a[1]);
    std::printf("Bob   X Y: "); print_pair(b[0], b[1]);
    std::printf("Alice shared x: "); print_hex(s_a); std::putchar('\n');
    std::printf("Bob   shared x: "); print_hex(s_b); std::putchar('\n');
    const bool same = equal_bit(s_a, s_b) != 0;
    std::printf("ECDH: %s\n", same ? "OK" : "FAIL");

    // Literal message bytes and corresponding SHA-256 digests, both in hex.
    struct Vector { const char* msg; const char* digest; };
    constexpr Vector vectors[]{
        {"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
        {"4c616234", "851bd15e6e970ae1df50fd07443d5fac214c263ff260505e652d4715b1bafd2f"},
        {"616263", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}
    };
    bool all_ok = same;
    for (const auto& v : vectors) {
        UInt digest;
        Signature signature;
        if (!read_hex(v.digest, digest) || !sign_digest(alice.secret, digest, signature)) return false;
        std::printf("Message hex: [%s]\nSHA-256: %s\n", v.msg, v.digest);
        std::printf("Signature r s: "); print_pair(signature.r, signature.s);
        const bool correct = verify_digest(a[0], a[1], digest, signature);
        signature.s[0] ^= 1;  // Change the last byte by flipping one bit.
        const bool rejected = !verify_digest(a[0], a[1], digest, signature);
        std::printf("Verify: %s; changed s: %s\n", correct ? "OK" : "FAIL",
                    rejected ? "INVALID" : "FAIL");
        all_ok = all_ok && correct && rejected;
    }
    return all_ok;
}

static int error(const char* message) {
    std::fprintf(stderr, "%s\n", message);
    return 2;
}

int main(int argc, char** argv) {
    if (argc == 1 || (argc == 2 && std::string_view(argv[1]) == "demo")) {
        return demo() ? 0 : error("demo failed");
    }
    const std::string_view command = argv[1];
    const bool is_mul = command == "mul" || command == "ref";
    const int expected = is_mul ? 3 : command == "sign" ? 4 :
                         command == "ecdh" ? 5 : command == "verify" ? 7 : 0;
    if (argc != expected) {
        return error("usage: demo | mul k | ref k | ecdh d X Y | sign d digest | verify X Y digest r s");
    }
    std::array<UInt, 5> arg{};
    for (int i = 2; i < argc; ++i) {
        if (!read_hex(argv[i], arg[static_cast<std::size_t>(i - 2)])) {
            return error("expected 1..64 hex digits per argument");
        }
    }
    if (is_mul) {
        print_point(command == "mul" ? multiply_joye(arg[0], generator)
                                      : multiply_reference(arg[0], generator));
    } else if (command == "sign") {
        if (std::string_view(argv[3]).size() != 64) return error("expected a 64-digit SHA-256 digest");
        Signature sig;
        if (!sign_digest(arg[0], arg[1], sig)) return error("invalid private scalar or RNG failure");
        print_pair(sig.r, sig.s);
    } else if (command == "ecdh") {
        UInt result;
        if (!shared_secret(arg[0], arg[1], arg[2], result)) return error("invalid key");
        print_hex(result); std::putchar('\n');
    } else {
        if (std::string_view(argv[4]).size() != 64) return error("expected a 64-digit SHA-256 digest");
        const bool valid = verify_digest(arg[0], arg[1], arg[2], {arg[3], arg[4]});
        std::puts(valid ? "OK" : "INVALID");
        return valid ? 0 : 1;
    }
    return 0;
}
