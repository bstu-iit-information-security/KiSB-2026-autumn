#ifndef KISB_LAB3_BELT_BLOCK_H
#define KISB_LAB3_BELT_BLOCK_H

#include <array>
#include <cstddef>
#include <cstdint>

namespace belt {

using Byte = std::uint8_t;
constexpr std::size_t block_size = 16;
constexpr std::size_t key_size = 32;
using Block = std::array<Byte, block_size>;
using KeyBytes = std::array<Byte, key_size>;

class Key {
public:
    explicit Key(const KeyBytes& bytes);

private:
    std::array<std::uint32_t, 56> round_keys_{};

    friend Block encrypt_block(const Block& block, const Key& key);
    friend Block decrypt_block(const Block& block, const Key& key);
};

Block encrypt_block(const Block& block, const Key& key);
Block decrypt_block(const Block& block, const Key& key);

}  // namespace belt

#endif
