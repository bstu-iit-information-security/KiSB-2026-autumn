#include "modes.h"

#include <algorithm>
#include <functional>
#include <limits>
#include <stdexcept>

namespace modes {
namespace {

using belt::Block;
using belt::Byte;
using belt::block_size;

bool valid_input(const Byte* input, std::size_t size) {
    return size == 0 || input != nullptr;
}

void validate_output(const Byte* input, std::size_t size,
                     Byte* output, std::size_t capacity, std::size_t required) {
    if (required > capacity || (required != 0 && output == nullptr)) {
        throw std::invalid_argument("output buffer is too small");
    }
    const std::less<const Byte*> before;
    if (input != output && size != 0 && required != 0 &&
        before(input, output + required) && before(output, input + size)) {
        throw std::invalid_argument("partially overlapping buffers");
    }
}

Block load_block(const Byte* bytes) {
    Block block{};
    std::copy_n(bytes, block_size, block.begin());
    return block;
}

void add_pkcs7(Block& tail, std::size_t used) {
    std::fill(tail.begin() + used, tail.end(), static_cast<Byte>(block_size - used));
}

std::size_t remove_pkcs7(const Block& tail) {
    constexpr auto block_bytes = static_cast<std::uint32_t>(block_size);
    const std::uint32_t pad = tail.back();
    std::uint32_t invalid = ((pad - 1u) | (block_bytes - pad)) >> 31;
    for (std::uint32_t i = 0; i < block_bytes; ++i) {
        const std::uint32_t mask = 0u - ((i - pad) >> 31);
        invalid |= mask & (tail[block_size - 1 - i] ^ pad);
    }
    if (invalid != 0) {
        throw std::invalid_argument("invalid ECB ciphertext or PKCS#7 padding");
    }
    return block_size - pad;
}

}  // namespace

std::size_t ecb_ciphertext_size(std::size_t plaintext_size) {
    const auto pad = block_size - plaintext_size % block_size;
    if (plaintext_size > std::numeric_limits<std::size_t>::max() - pad) {
        throw std::length_error("ECB ciphertext size overflows");
    }
    return plaintext_size + pad;
}

std::size_t encrypt_ecb(const Byte* input, std::size_t size,
                        Byte* output, std::size_t capacity, const belt::Key& key) {
    if (!valid_input(input, size)) {
        throw std::invalid_argument("input buffer is null");
    }
    const auto result_size = ecb_ciphertext_size(size);
    validate_output(input, size, output, capacity, result_size);
    const auto complete_size = size - size % block_size;
    for (std::size_t offset = 0; offset < complete_size; offset += block_size) {
        const Block encrypted = belt::encrypt_block(load_block(input + offset), key);
        std::copy(encrypted.begin(), encrypted.end(), output + offset);
    }
    Block tail{};
    if (size != complete_size) {
        std::copy_n(input + complete_size, size - complete_size, tail.begin());
    }
    add_pkcs7(tail, size - complete_size);
    const Block encrypted_tail = belt::encrypt_block(tail, key);
    std::copy(encrypted_tail.begin(), encrypted_tail.end(), output + complete_size);
    return result_size;
}

std::size_t decrypt_ecb(const Byte* input, std::size_t size,
                        Byte* output, std::size_t capacity, const belt::Key& key) {
    if (input == nullptr || size == 0 || size % block_size != 0) {
        throw std::invalid_argument("invalid ECB ciphertext or PKCS#7 padding");
    }
    const auto last_offset = size - block_size;
    const Block tail = belt::decrypt_block(load_block(input + last_offset), key);
    const auto tail_size = remove_pkcs7(tail);
    const auto result_size = last_offset + tail_size;
    validate_output(input, size, output, capacity, result_size);
    for (std::size_t offset = 0; offset < last_offset; offset += block_size) {
        const Block decrypted = belt::decrypt_block(load_block(input + offset), key);
        std::copy(decrypted.begin(), decrypted.end(), output + offset);
    }
    if (tail_size != 0) {
        std::copy_n(tail.begin(), tail_size, output + last_offset);
    }
    return result_size;
}

void crypt_ofb(const Byte* input, std::size_t size,
               Byte* output, std::size_t capacity,
               const belt::Key& key, const Block& iv) {
    if (!valid_input(input, size)) {
        throw std::invalid_argument("input buffer is null");
    }
    validate_output(input, size, output, capacity, size);
    Block gamma = iv;
    for (std::size_t offset = 0; offset < size;) {
        gamma = belt::encrypt_block(gamma, key);
        const auto count = std::min(block_size, size - offset);
        for (std::size_t i = 0; i < count; ++i) {
            output[offset + i] = input[offset + i] ^ gamma[i];
        }
        offset += count;
    }
}

}  // namespace modes
