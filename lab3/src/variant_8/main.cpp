#include "belt_block.h"
#include "modes.h"

#include <algorithm>
#include <array>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string_view>

namespace {

using belt::Block;
using belt::Byte;
using belt::Key;
using belt::block_size;
using std::string_view;

void require(bool condition, const char* check) {
    if (!condition) {
        throw std::runtime_error(check);
    }
}

Byte hex_digit(char digit) {
    if (digit >= '0' && digit <= '9') {
        return static_cast<Byte>(digit - '0');
    }
    if (digit >= 'A' && digit <= 'F') {
        return static_cast<Byte>(10 + digit - 'A');
    }
    throw std::invalid_argument("bad hex test fixture");
}

template <std::size_t N>
std::array<Byte, N> hex_bytes(string_view hex) {
    require(hex.size() == 2 * N, "incorrect hex fixture length");
    std::array<Byte, N> result{};
    for (std::size_t i = 0; i < N; ++i) {
        result[i] = static_cast<Byte>((hex_digit(hex[2 * i]) << 4) |
                                      hex_digit(hex[2 * i + 1]));
    }
    return result;
}

void print_hex(const Byte* bytes, std::size_t size) {
    const char digits[] = "0123456789ABCDEF";
    for (std::size_t i = 0; i < size; ++i) {
        std::cout << digits[bytes[i] >> 4] << digits[bytes[i] & 0x0F];
    }
}

const Byte* bytes_of(string_view text) {
    return reinterpret_cast<const Byte*>(text.data());
}

Key sample_key() {
    return Key(hex_bytes<belt::key_size>(
        "E9DEE72C8F0C0FA62DDB49F46F73964706075316ED247A3739CBA38303A98BF6"));
}

Block sample_iv(Byte last_byte) {
    auto iv = hex_bytes<block_size>("BE32971343FC9A48A02A885F194B09A1");
    iv.back() = last_byte;
    return iv;
}

void check_vectors(const Key& key) {
    // STB 34.101.31-2020, appendix A, tables A.1, A.4, A.9 and A.10.
    const auto plain = hex_bytes<48>(
        "B194BAC80A08F53B366D008E584A5DE4"
        "8504FA9D1BB6C7AC252E72C202FDCE0D"
        "5BE3D61217B96181FE6786AD716B890B");
    const auto expected_ecb = hex_bytes<48>(
        "69CCA1C93557C9E3D66BC3E0FA88FA6E"
        "5F23102EF109710775017F73806DA9DC"
        "46FB2ED2CE771F26DCB5E5D1569F9AB0");
    Block one_block{};
    std::copy_n(plain.begin(), block_size, one_block.begin());
    const auto actual_block = belt::encrypt_block(one_block, key);
    require(std::equal(actual_block.begin(), actual_block.end(), expected_ecb.begin()), "STB A.1");

    const Key other_key(hex_bytes<belt::key_size>(
        "92BD9B1CE5D141015445FBC95E4D0EF2682080AA227D642F2687F93490405511"));
    const auto other_cipher = hex_bytes<48>(
        "E12BDC1AE28257EC703FCCF095EE8DF1"
        "C1AB76389FE678CAF7C6F860D5BB9C4F"
        "F33C657B637C306ADD4EA7799EB23D31");
    const auto expected_plain = hex_bytes<48>(
        "0DC5300600CAB840B38448E5E993F421"
        "E55A239F2AB5C5D5FDB6E81B40938E2A"
        "54120CA3E6E19C7AD750FC3531DAEAB7");
    std::copy_n(other_cipher.begin(), block_size, one_block.begin());
    const auto actual_plain = belt::decrypt_block(one_block, other_key);
    require(std::equal(actual_plain.begin(), actual_plain.end(), expected_plain.begin()), "STB A.4");

    std::array<Byte, 64> ecb{};
    const auto ecb_size = modes::encrypt_ecb(plain.data(), plain.size(), ecb.data(), ecb.size(), key);
    require(ecb_size == 64 && std::equal(expected_ecb.begin(), expected_ecb.end(), ecb.begin()),
            "STB A.9 data blocks");
    std::copy(other_cipher.begin(), other_cipher.end(), ecb.begin());
    modes::encrypt_ecb(nullptr, 0, ecb.data() + 48, block_size, other_key);
    std::array<Byte, 48> recovered{};
    require(modes::decrypt_ecb(ecb.data(), ecb.size(), recovered.data(), recovered.size(), other_key) ==
                expected_plain.size() && recovered == expected_plain,
            "STB A.10 data blocks");
    std::cout << "STB A.1 encrypt=";
    print_hex(actual_block.data(), actual_block.size());
    std::cout << "\nSTB A.4 decrypt=";
    print_hex(actual_plain.data(), actual_plain.size());
    std::cout << "\nSTB A.9/A.10 ECB full data blocks: OK\n";

    // SP 800-38A section 6.4 applied to Bee2 beltBlockEncr2 (37 bytes, tail of 5).
    const auto expected_ofb = hex_bytes<37>(
        "C31E490A90EFA374626CC99E4B7B8540"
        "A74CED1E9CD76E7AC6C2E44B13F27EFE"
        "5DBCFDD478");
    std::array<Byte, 37> ofb{};
    const auto iv = sample_iv(0xA1);
    modes::crypt_ofb(plain.data(), ofb.size(), ofb.data(), ofb.size(), key, iv);
    require(ofb == expected_ofb, "independent OFB encryption vector");
    modes::crypt_ofb(expected_ofb.data(), ofb.size(), ofb.data(), ofb.size(), key, iv);
    require(std::equal(ofb.begin(), ofb.end(), plain.begin()), "independent OFB decryption vector");
    std::cout << "OFB-37 independent encrypt/decrypt vector: OK, C=";
    print_hex(expected_ofb.data(), expected_ofb.size());
    std::cout << '\n';
}

void show_lengths(const Key& key) {
    const std::array<string_view, 3> samples{"KiSB", "0123456789ABCDEF", "Belt ECB and OFB: lab 3"};
    for (std::size_t i = 0; i < samples.size(); ++i) {
        const auto text = samples[i];
        const auto iv = sample_iv(static_cast<Byte>(0xB0 + i));
        std::array<Byte, 32> ecb{}, ofb{}, restored{};
        const auto ecb_size = modes::encrypt_ecb(bytes_of(text), text.size(), ecb.data(), ecb.size(), key);
        const auto restored_size = modes::decrypt_ecb(ecb.data(), ecb_size, restored.data(), restored.size(), key);
        require(restored_size == text.size() && std::memcmp(restored.data(), text.data(), text.size()) == 0,
                "ECB text round-trip");
        modes::crypt_ofb(bytes_of(text), text.size(), ofb.data(), ofb.size(), key, iv);
        modes::crypt_ofb(ofb.data(), text.size(), restored.data(), restored.size(), key, iv);
        require(std::memcmp(restored.data(), text.data(), text.size()) == 0, "OFB text round-trip");
        Block tail{};
        std::copy_n(ecb.data() + ecb_size - block_size, block_size, tail.begin());
        tail = belt::decrypt_block(tail, key);
        const auto pad = block_size - text.size() % block_size;
        require(std::all_of(tail.end() - pad, tail.end(), [pad](Byte value) { return value == pad; }),
                "exact PKCS#7 suffix");
        std::cout << "length|" << text << '|' << text.size() << '|' << pad << '|'
                  << ecb_size << '|' << text.size() << '|';
        print_hex(tail.data() + block_size - pad, pad);
        std::cout << '|';
        print_hex(ecb.data(), ecb_size);
        std::cout << '|';
        print_hex(ofb.data(), text.size());
        std::cout << "|OK\n";
    }
}

template <class Action>
void require_invalid(const Action& action) {
    try {
        action();
    } catch (const std::invalid_argument&) {
        return;
    }
    throw std::runtime_error("invalid input accepted");
}

void check_validation(const Key& key) {
    // In-place round-trips cover every padding length and an empty message.
    std::array<Byte, 64> plain{};
    for (std::size_t i = 0; i < plain.size(); ++i) {
        plain[i] = static_cast<Byte>((i * 73) % 256);
    }
    for (std::size_t size = 0; size <= 32; ++size) {
        auto buffer = plain;
        const auto encrypted_size = modes::encrypt_ecb(buffer.data(), size, buffer.data(), buffer.size(), key);
        require(encrypted_size == size / block_size * block_size + block_size, "ECB ciphertext length");
        require(modes::decrypt_ecb(buffer.data(), encrypted_size, buffer.data(), buffer.size(), key) == size &&
                    std::equal(buffer.data(), buffer.data() + size, plain.data()),
                "in-place ECB round-trip");
        const auto iv = sample_iv(static_cast<Byte>(size));
        modes::crypt_ofb(buffer.data(), size, buffer.data(), buffer.size(), key, iv);
        modes::crypt_ofb(buffer.data(), size, buffer.data(), buffer.size(), key, iv);
        require(std::equal(buffer.data(), buffer.data() + size, plain.data()), "in-place OFB round-trip");
    }

    std::array<Byte, 32> output{};
    const auto iv = sample_iv(0xF1);
    modes::crypt_ofb(nullptr, 0, nullptr, 0, key, iv);
    const auto empty_cipher_size = modes::encrypt_ecb(nullptr, 0, output.data(), output.size(), key);
    require(modes::decrypt_ecb(output.data(), empty_cipher_size, nullptr, 0, key) == 0, "empty ECB");
    output.fill(0xAA);
    for (Byte pad : {Byte{0}, Byte{17}, Byte{2}}) {
        auto invalid_tail = Block{};
        invalid_tail.back() = pad;  // In the third case the previous byte disagrees.
        const auto cipher_tail = belt::encrypt_block(invalid_tail, key);
        auto bad = std::array<Byte, 32>{};
        std::copy(cipher_tail.begin(), cipher_tail.end(), bad.data() + block_size);
        require_invalid([&] { modes::decrypt_ecb(bad.data(), bad.size(), output.data(), output.size(), key); });
    }
    require_invalid([&] { modes::decrypt_ecb(plain.data(), 15, output.data(), output.size(), key); });
    require_invalid([&] { modes::decrypt_ecb(plain.data(), 0, output.data(), output.size(), key); });
    require_invalid([&] { modes::encrypt_ecb(nullptr, 1, output.data(), output.size(), key); });
    require_invalid([&] { modes::encrypt_ecb(plain.data(), 16, output.data(), 16, key); });
    Block valid_tail{};
    valid_tail.fill(15);
    valid_tail[0] = 0x42;
    const auto valid_cipher = belt::encrypt_block(valid_tail, key);
    require_invalid([&] { modes::decrypt_ecb(valid_cipher.data(), block_size, output.data(), 0, key); });
    require_invalid([&] { modes::crypt_ofb(nullptr, 1, output.data(), output.size(), key, iv); });
    require_invalid([&] { modes::crypt_ofb(plain.data(), 32, output.data(), 16, key, iv); });
    require_invalid([&] { modes::crypt_ofb(plain.data(), 16, plain.data() + 1, 16, key, iv); });
    require(std::all_of(output.begin(), output.end(), [](Byte value) { return value == 0xAA; }),
            "invalid input produced partial output");
    bool overflow_rejected = false;
    try {
        modes::ecb_ciphertext_size(std::numeric_limits<std::size_t>::max());
    } catch (const std::length_error&) {
        overflow_rejected = true;
    }
    require(overflow_rejected, "ECB size overflow accepted");
    std::cout << "Lengths 0..32, in-place, invalid padding/length/buffers and size overflow: OK\n";
}

struct Difference {
    unsigned bits = 0;
    unsigned bytes = 0;
    unsigned blocks = 0;
};

Difference show_difference(const char* mode, string_view text, const Byte* altered) {
    Difference total;
    for (std::size_t offset = 0; offset < text.size(); offset += block_size) {
        Difference block;
        for (std::size_t i = offset; i < std::min(offset + block_size, text.size()); ++i) {
            unsigned delta = bytes_of(text)[i] ^ altered[i];
            block.bytes += (delta != 0);
            for (; delta != 0; delta &= delta - 1) {
                ++block.bits;
            }
        }
        std::cout << "difference|" << mode << '|' << offset / block_size
                  << '|' << block.bytes << '|' << block.bits << '\n';
        require(offset == block_size || block.bits == 0, "ciphertext error crossed block boundary");
        total.bits += block.bits;
        total.bytes += block.bytes;
        total.blocks += (block.bits != 0);
    }
    return total;
}

void show_bit_flip(const Key& key) {
    constexpr string_view text = "0123456789ABCDEF0123456789ABCDEF0123456789ABCDEF";
    constexpr unsigned offset = 20;
    constexpr unsigned bit = 2;
    const auto iv = sample_iv(0xC1);
    std::array<Byte, 64> ecb{}, ofb{}, restored{};
    std::cout << "flip|byte=" << offset << "|bit_lsb0=" << bit << "|plaintext=" << text << '\n';
    const auto ecb_size = modes::encrypt_ecb(bytes_of(text), text.size(), ecb.data(), ecb.size(), key);
    require(modes::decrypt_ecb(ecb.data(), ecb_size, restored.data(), restored.size(), key) == text.size() &&
                std::memcmp(restored.data(), text.data(), text.size()) == 0,
            "ECB flip experiment baseline");
    std::cout << "cipher|ECB|";
    print_hex(ecb.data(), ecb_size);
    ecb[offset] ^= 1u << bit;
    std::cout << '|';
    print_hex(ecb.data(), ecb_size);
    std::cout << '\n';
    require(modes::decrypt_ecb(ecb.data(), ecb_size, restored.data(), restored.size(), key) == text.size(),
            "ECB flip affected padding");
    std::cout << "altered|ECB|";
    print_hex(restored.data(), text.size());
    std::cout << '\n';
    const Difference ecb_delta = show_difference("ECB", text, restored.data());
    require(ecb_delta.blocks == 1 && ecb_delta.bits > 1, "unexpected ECB error spread");

    modes::crypt_ofb(bytes_of(text), text.size(), ofb.data(), ofb.size(), key, iv);
    modes::crypt_ofb(ofb.data(), text.size(), restored.data(), restored.size(), key, iv);
    require(std::memcmp(restored.data(), text.data(), text.size()) == 0, "OFB flip experiment baseline");
    std::cout << "cipher|OFB|";
    print_hex(ofb.data(), text.size());
    ofb[offset] ^= 1u << bit;
    std::cout << '|';
    print_hex(ofb.data(), text.size());
    std::cout << '\n';
    modes::crypt_ofb(ofb.data(), text.size(), restored.data(), restored.size(), key, iv);
    std::cout << "altered|OFB|";
    print_hex(restored.data(), text.size());
    std::cout << '\n';
    const Difference ofb_delta = show_difference("OFB", text, restored.data());
    require(ofb_delta.bits == 1 && ofb_delta.bytes == 1 &&
            (restored[offset] ^ bytes_of(text)[offset]) == (1u << bit),
            "OFB did not preserve exact flipped position");
    std::cout << "flip_total|ECB|" << ecb_delta.blocks << '|' << ecb_delta.bytes << '|' << ecb_delta.bits << '\n'
              << "flip_total|OFB|" << ofb_delta.blocks << '|' << ofb_delta.bytes << '|' << ofb_delta.bits << '\n';
}

constexpr std::size_t width = 128;
constexpr std::size_t height = 96;
constexpr std::size_t image_bytes = width * height;

std::size_t count_distinct_blocks(const Byte* input, std::size_t blocks) {
    std::size_t distinct = 0;
    for (std::size_t i = 0; i < blocks; ++i) {
        std::size_t first = 0;
        for (; first < i; ++first) {
            if (std::memcmp(input + first * block_size, input + i * block_size, block_size) == 0) {
                break;
            }
        }
        distinct += (first == i);
    }
    return distinct;
}

void save_pgm(const char* filename, const Byte* pixels) {
    std::ofstream file(filename, std::ios::binary);
    file << "P5\n" << width << ' ' << height << "\n255\n";
    file.write(reinterpret_cast<const char*>(pixels), image_bytes);
    file.close();
    require(static_cast<bool>(file), "could not write PGM image");
}

void show_pattern(const Key& key, bool save_images) {
    std::array<Byte, image_bytes> pixels{}, ofb{};
    std::array<Byte, image_bytes + block_size> ecb{};
    for (std::size_t y = 0; y < height; ++y) {
        for (std::size_t x = 0; x < width; ++x) {
            const bool shackle = y >= 12 && y < 48 && x >= 32 && x < 96;
            const bool opening = y >= 26 && y < 48 && x >= 48 && x < 80;
            const bool body = y >= 44 && y < 84 && x >= 16 && x < 112;
            const bool keyhole = (y >= 55 && y < 64 && x >= 48 && x < 80) ||
                                 (y >= 64 && y < 74 && x >= 56 && x < 72);
            pixels[y * width + x] = ((shackle && !opening) || (body && !keyhole)) ? 32 : 235;
        }
    }
    const auto ecb_size = modes::encrypt_ecb(pixels.data(), pixels.size(), ecb.data(), ecb.size(), key);
    modes::crypt_ofb(pixels.data(), pixels.size(), ofb.data(), ofb.size(), key, sample_iv(0xD1));
    const auto count = image_bytes / block_size;
    const auto original_unique = count_distinct_blocks(pixels.data(), count);
    const auto ecb_unique = count_distinct_blocks(ecb.data(), count);
    const auto ofb_unique = count_distinct_blocks(ofb.data(), count);
    require(original_unique == ecb_unique && ecb_unique < ofb_unique, "pattern comparison");
    std::cout << "pattern|input|" << count << '|' << original_unique << '\n'
              << "pattern|ECB pictured|" << count << '|' << ecb_unique << '\n'
              << "pattern|OFB|" << count << '|' << ofb_unique << '\n'
              << "pattern|ECB with PKCS#7|" << ecb_size / block_size << '|'
              << count_distinct_blocks(ecb.data(), ecb_size / block_size) << '\n';
    if (save_images) {
        save_pgm("pattern-input.pgm", pixels.data());
        save_pgm("pattern-ecb.pgm", ecb.data());
        save_pgm("pattern-ofb.pgm", ofb.data());
    }
}

}  // namespace

int main(int argc, char* argv[]) {
    const bool save_images = argc == 2 && string_view(argv[1]) == "--images";
    if (argc != 1 && !save_images) {
        std::cerr << "Usage: lab3 [--images]\n";
        return 2;
    }
    try {
        const Key key = sample_key();
        std::cout << "Belt / Lab 3 / Variant 8\n"
                  << "length|text|plaintext_bytes|padding_bytes|ecb_bytes|ofb_bytes|padding_hex|ecb_hex|ofb_hex|roundtrip\n"
                  << "difference|mode|block_index0|changed_bytes|changed_bits\n"
                  << "flip_total|mode|changed_blocks|changed_bytes|changed_bits\n"
                  << "pattern|mode|blocks|distinct_blocks\n";
        check_vectors(key);
        show_lengths(key);
        check_validation(key);
        show_bit_flip(key);
        show_pattern(key, save_images);
        std::cout << "All checks passed.\n";
    } catch (const std::exception& failure) {
        std::cerr << failure.what() << '\n';
        return 1;
    }
}
