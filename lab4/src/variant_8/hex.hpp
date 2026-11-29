#pragma once

#include <array>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <string_view>

namespace lab4 {

template <std::size_t N>
using Bytes = std::array<std::uint8_t, N>;

constexpr unsigned nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    throw std::invalid_argument("expected hexadecimal input");
}

constexpr std::uint8_t hex_byte(char high, char low) {
    return static_cast<std::uint8_t>((nibble(high) << 4) | nibble(low));
}

template <std::size_t N>
constexpr Bytes<N> parse_hex(std::string_view hex) {
    if (hex.size() != 2 * N) throw std::invalid_argument("wrong hex length");
    Bytes<N> result{};
    for (std::size_t i = 0; i < N; ++i) {
        result[i] = hex_byte(hex[2 * i], hex[2 * i + 1]);
    }
    return result;
}

// The constants in the formulas are written in ordinary numeric hex order.
template <std::size_t N>
constexpr Bytes<N> integer_hex(std::string_view hex) {
    const auto bytes = parse_hex<N>(hex);
    Bytes<N> result{};
    for (std::size_t i = 0; i < N; ++i) {
        result[i] = bytes[N - 1 - i];
    }
    return result;
}

template <std::size_t N>
std::string hex_of(const Bytes<N>& bytes) {
    constexpr char digits[] = "0123456789abcdef";
    std::string hex(2 * N, '0');
    for (std::size_t i = 0; i < N; ++i) {
        hex[2 * i] = digits[bytes[i] >> 4];
        hex[2 * i + 1] = digits[bytes[i] & 15];
    }
    return hex;
}

}  // namespace lab4
