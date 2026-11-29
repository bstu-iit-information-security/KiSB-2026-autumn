#ifndef KISB_LAB3_MODES_H
#define KISB_LAB3_MODES_H

#include "belt_block.h"

namespace modes {

// Buffers may have the same base address or be disjoint. Lengths are in bytes.
std::size_t ecb_ciphertext_size(std::size_t plaintext_size);
std::size_t encrypt_ecb(const belt::Byte* input, std::size_t size,
                        belt::Byte* output, std::size_t capacity, const belt::Key& key);
std::size_t decrypt_ecb(const belt::Byte* input, std::size_t size,
                        belt::Byte* output, std::size_t capacity, const belt::Key& key);
void crypt_ofb(const belt::Byte* input, std::size_t size,
               belt::Byte* output, std::size_t capacity,
               const belt::Key& key, const belt::Block& iv);

}  // namespace modes

#endif
