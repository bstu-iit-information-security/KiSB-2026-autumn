#ifndef LAB3_BELT_H
#define LAB3_BELT_H

#include <cstdint>

using Byte = unsigned char;

// Один блок -- 16 байт, ключ -- 32 байта (256 бит).
class Belt {
    std::uint32_t keys[56];
public:
    explicit Belt(const Byte key[32]);
    void encrypt_block(const Byte input[16], Byte output[16]) const;
    void decrypt_block(const Byte input[16], Byte output[16]) const;
};

#endif
