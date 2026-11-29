#ifndef LAB3_MODES_H
#define LAB3_MODES_H

#include "belt.h"
#include <cstdio>
#include <cstddef>

// used -- число полезных байтов последнего блока, от 0 до 15.
void pad_block(Byte block[16], std::size_t used);
bool unpad_block(const Byte block[16], std::size_t& used);

// Файлы уже открыты в двоичном режиме. ECB использует PKCS#7.
bool ecb_encrypt(FILE* input, FILE* output, const Belt& cipher);
bool ecb_decrypt(FILE* input, FILE* output, const Belt& cipher);

// state первоначально равен IV; после вызова содержит последнюю гамму.
void ofb_generate(const Belt& cipher, Byte state[16], Byte* gamma, std::size_t blocks);
void ofb_xor(Byte* data, const Byte* gamma, std::size_t length);
bool ofb_file(FILE* input, FILE* output, const Belt& cipher, const Byte iv[16]);

#endif
