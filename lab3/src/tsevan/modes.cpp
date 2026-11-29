#include "modes.h"
#include <cstring>

void pad_block(Byte block[16], std::size_t used) {
    const Byte k = Byte(16 - used);
    for (std::size_t j = used; j < 16; ++j) block[j] = k;
}

bool unpad_block(const Byte block[16], std::size_t& used) {
    const unsigned k = block[15];
    unsigned bad = unsigned(k < 1) | unsigned(k > 16);
    for (unsigned j = 0; j < 16; ++j) {
        unsigned mask = 0u - unsigned(j < k);
        bad |= unsigned(block[15 - j] ^ k) & mask;
    }
    used = 0;
    if (bad) return false;
    used = 16 - k;
    return true;
}

bool ecb_encrypt(FILE* input, FILE* output, const Belt& cipher) {
    Byte block[16], encrypted[16];
    for (;;) {
        std::size_t n = std::fread(block, 1, 16, input);
        if (std::ferror(input)) return false;
        if (n < 16) pad_block(block, n);
        cipher.encrypt_block(block, encrypted);
        if (std::fwrite(encrypted, 1, 16, output) != 16) return false;
        // При кратной 16 длине следующий проход добавит полный блок 0x10.
        if (n < 16) return true;
    }
}

bool ecb_decrypt(FILE* input, FILE* output, const Belt& cipher) {
    Byte block[16], next[16], plain[16];
    if (std::fread(block, 1, 16, input) != 16) return false;
    for (;;) {
        std::size_t n = std::fread(next, 1, 16, input);
        if (std::ferror(input) || (n != 0 && n != 16)) return false;
        cipher.decrypt_block(block, plain);
        std::size_t used = 16;
        if (n == 0 && !unpad_block(plain, used)) return false;
        if (std::fwrite(plain, 1, used, output) != used) return false;
        if (n == 0) return true;
        std::memcpy(block, next, 16);
    }
}

void ofb_generate(const Belt& cipher, Byte state[16], Byte* gamma, std::size_t blocks) {
    for (std::size_t i = 0; i < blocks; ++i) {
        cipher.encrypt_block(state, state);
        std::memcpy(gamma + 16 * i, state, 16);
    }
}

void ofb_xor(Byte* data, const Byte* gamma, std::size_t length) {
    for (std::size_t j = 0; j < length; ++j) data[j] ^= gamma[j];
}

bool ofb_file(FILE* input, FILE* output, const Belt& cipher, const Byte iv[16]) {
    Byte state[16], data[256], gamma[256];
    std::memcpy(state, iv, 16);
    for (;;) {
        std::size_t n = std::fread(data, 1, sizeof(data), input);
        if (std::ferror(input)) return false;
        if (n == 0) return true;
        // Сначала готовится порция гаммы, затем выполняется только XOR.
        ofb_generate(cipher, state, gamma, (n + 15) / 16);
        ofb_xor(data, gamma, n);
        if (std::fwrite(data, 1, n, output) != n) return false;
    }
}
