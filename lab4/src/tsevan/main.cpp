#include "belt_hash.h"
#include "constant_time.h"
#include "protocols.h"

#include <iostream>
#include <string>
#include <string_view>

namespace {
constexpr std::string_view test_message = "B194BAC80A08F53B366D008E58";
constexpr std::string_view test_hash =
    "ABEF9725D4C5A83597A367D14494CC2542F20F659DDFECC961A3EC550CBA8C75";
constexpr std::string_view test_private =
    "1F66B5B84B7339674533F0329C74F21834281FED0732429E0C79235FC273E269";
constexpr std::string_view test_public =
    "BD1A5650179D79E03FCEE49D4C2BD5DDF54CE46D0CF11E4FF87BF7A890857FD0"
    "7AC6A60361E8C8173491686D461B2826190C2EDA5909054A9AB84D2AB9D99A90";
constexpr std::string_view test_signature =
    "E36B7F0377AE4C524027C387FADF1B20"
    "CE72F1530B71F2B5FD3A8C584FE2E1AED20082E30C8AF65011F4FB54649DFD3D";

int hex_digit(char ch) {
    if (ch >= '0' && ch <= '9') return ch - '0';
    if (ch >= 'A' && ch <= 'F') return ch - 'A' + 10;
    if (ch >= 'a' && ch <= 'f') return ch - 'a' + 10;
    return -1;
}

template <std::size_t size>
bool parse_hex(std::string_view hex, std::array<std::uint8_t, size>& output) {
    if (hex.size() != 2 * size) return false;
    for (std::size_t i = 0; i < size; ++i) {
        const int high = hex_digit(hex[2 * i]);
        const int low = hex_digit(hex[2 * i + 1]);
        if (high < 0 || low < 0) return false;
        output[i] = static_cast<std::uint8_t>(16 * high + low);
    }
    return true;
}

template <std::size_t size>
std::string print_hex(const std::array<std::uint8_t, size>& data) {
    constexpr char digits[] = "0123456789ABCDEF";
    std::string result;
    for (auto byte : data) {
        result += digits[byte >> 4];
        result += digits[byte & 15];
    }
    return result;
}

bool read_point(const Curve& curve, std::string_view text, Point& point) {
    Bytes32 x{}, y{};
    return text.size() == 128 && parse_hex(text.substr(0, 64), x)
        && parse_hex(text.substr(64), y)
        && curve.import_point(import_le(x), import_le(y), point);
}

bool read_signature(std::string_view text, Signature& signature) {
    return text.size() == 96 && parse_hex(text.substr(0, 32), signature.r)
        && parse_hex(text.substr(32), signature.s);
}

std::string point_hex(const Curve& curve, const Point& point) {
    return print_hex(export_le(curve.x_coordinate(point)))
        + print_hex(export_le(curve.y_coordinate(point)));
}

bool report(const char* title, bool ok) {
    std::cout << title << ": " << (ok ? "OK" : "FAIL") << '\n';
    return ok;
}

bool check_sampler(const U256& order) {
    Candidates candidates{};
    U256 result{};
    candidates[0] = export_le(order);
    const bool rejects_all = !first_valid_scalar(candidates, order, result) && !nonzero(result);
    candidates.back() = export_le(U256{7});
    const bool accepts_last = first_valid_scalar(candidates, order, result) && result == U256{7};
    candidates[1] = export_le(U256{2});
    const bool chooses_first = first_valid_scalar(candidates, order, result) && result == U256{2};
    return rejects_all && accepts_last && chooses_first;
}

bool self_check(const Curve& curve, const Bytes32& fixture_hash) {
    std::array<std::uint8_t, 13> message{};
    Bytes32 private_bytes{};
    Point public_fixture;
    Signature signature_fixture;
    if (!parse_hex(test_message, message) || !parse_hex(test_private, private_bytes)
        || !read_point(curve, test_public, public_fixture)
        || !read_signature(test_signature, signature_fixture)) return false;
    bool ok = report("belt-hash, контрольный пример А.24",
                     belt_hash(message.data(), message.size()) == fixture_hash);
    ok &= report("bign, открытый ключ (Г.1)",
                 point_hex(curve, public_key(curve, import_le(private_bytes))) == test_public);
    ok &= report("bign, проверка контрольной подписи (Г.2)",
                 verify(curve, public_fixture, fixture_hash, signature_fixture));
    ok &= report("Нулевая точка и порядок q",
                 curve.add(Point{}, curve.generator()).x == curve.generator().x
                 && curve.add(curve.generator(), Point{}).y == curve.generator().y
                 && curve.multiply_public(curve.order(), curve.generator()).infinity == 1);
    ok &= report("Отбор k: ноль, граница q, последний и первый допустимые",
                 check_sampler(curve.order()));
    return ok;
}

struct Secrets {
    U256 alice{}, bob{}, shared_alice{}, shared_bob{};
    ~Secrets() {
        wipe(alice);
        wipe(bob);
        wipe(shared_alice);
        wipe(shared_bob);
    }
};

bool run_demo(const Curve& curve, const Bytes32& hash) {
    Secrets secrets;
    if (!random_scalar(curve.order(), secrets.alice) || !random_scalar(curve.order(), secrets.bob))
        return report("Системный генератор или отбор закрытого ключа", false);
    const auto alice = public_key(curve, secrets.alice);
    const auto bob = public_key(curve, secrets.bob);
    std::cout << "\n2. ECDH, координаты x || y в Hex (LE)\n"
              << "Q_A=" << point_hex(curve, alice) << '\n'
              << "Q_B=" << point_hex(curve, bob) << '\n';
    if (!ecdh(curve, secrets.alice, bob, secrets.shared_alice)
        || !ecdh(curve, secrets.bob, alice, secrets.shared_bob))
        return report("Вычисление общей точки", false);
    std::cout << "X_A=" << print_hex(export_le(secrets.shared_alice)) << '\n'
              << "X_B=" << print_hex(export_le(secrets.shared_bob)) << '\n';
    bool ok = report("Совпадение общих значений x", secrets.shared_alice == secrets.shared_bob);

    std::cout << "\n3. Подпись СТБ 34.101.45\nХэш=" << print_hex(hash) << '\n';
    Signature signature;
    if (!sign(curve, secrets.alice, hash, signature))
        return report("Системный генератор или отбор k", false);
    std::cout << "r=" << print_hex(signature.r) << '\n'
              << "s=" << print_hex(signature.s) << '\n';
    ok &= report("Исходная подпись принята", verify(curve, alice, hash, signature));
    signature.s[0] ^= 1;
    ok &= report("Подпись с изменённым байтом s[0] отклонена",
                 !verify(curve, alice, hash, signature));
    return ok;
}
}

int main(int argc, char** argv) {
    const Curve curve;
    Bytes32 fixture_hash{};
    if (!parse_hex(test_hash, fixture_hash)) return 1;
    if (argc == 4) {
        Bytes32 hash{};
        Point key;
        Signature signature;
        if (!parse_hex(argv[1], hash) || !read_point(curve, argv[2], key)
            || !read_signature(argv[3], signature)) {
            report("Некорректные входные данные", false);
            return 1;
        }
        return report("Проверка подписи", verify(curve, key, hash, signature)) ? 0 : 1;
    }
    Bytes32 hash = fixture_hash;
    if (argc > 2 || (argc == 2 && !parse_hex(argv[1], hash))) {
        std::cerr << "Запуск: run_lab4.cmd [HASH_HEX [PUBLIC_KEY_HEX SIGNATURE_HEX]]\n";
        return 1;
    }

    std::cout << "ЛАБОРАТОРНАЯ РАБОТА 4. ЦЕВАН К. А. ВАРИАНТ 12\n"
              << "bign-curve256v1, аффинные координаты\n\n"
              << "1. Контрольные проверки\n";
    const bool ok = self_check(curve, fixture_hash) && run_demo(curve, hash);
    return report("\nИтог", ok) ? 0 : 1;
}
