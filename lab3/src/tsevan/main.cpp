// ЛР 3. Цеван К. А. Вариант 12: БелТ, ECB и OFB.
#include "modes.h"
#include <cstring>
#include <chrono>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif

namespace {
// Открытые тестовые значения, не ключи реальной переписки.
const Byte KEY[32] = {
    0xE9,0xDE,0xE7,0x2C,0x8F,0x0C,0x0F,0xA6,0x2D,0xDB,0x49,0xF4,0x6F,0x73,0x96,0x47,
    0x06,0x07,0x53,0x16,0xED,0x24,0x7A,0x37,0x39,0xCB,0xA3,0x83,0x03,0xA9,0x8B,0xF6
};
const Byte IV[16] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};

struct File {
    FILE* f;
    explicit File(FILE* value) : f(value) {}
    ~File() { if (f) std::fclose(f); }
    File(const File&) = delete;
    File& operator=(const File&) = delete;
};

void hex(const char* label, const Byte* data, std::size_t n) {
    std::printf("%s", label);
    for (std::size_t j = 0; j < n; ++j) std::printf("%02X", unsigned(data[j]));
    std::printf("\n");
}

bool path(char result[1024], const char* folder, const char* name) {
    int n = std::snprintf(result, 1024, "%s/%s", folder, name);
    return n > 0 && n < 1024;
}

bool block_test(const Belt& cipher) {
    const Byte input[16] = {
        0xB1,0x94,0xBA,0xC8,0x0A,0x08,0xF5,0x3B,0x36,0x6D,0x00,0x8E,0x58,0x4A,0x5D,0xE4
    };
    const Byte expected[16] = {
        0x69,0xCC,0xA1,0xC9,0x35,0x57,0xC9,0xE3,0xD6,0x6B,0xC3,0xE0,0xFA,0x88,0xFA,0x6E
    };
    Byte encrypted[16], restored[16];
    cipher.encrypt_block(input, encrypted);
    cipher.decrypt_block(encrypted, restored);
    bool ok = std::memcmp(encrypted, expected, 16) == 0 && std::memcmp(input, restored, 16) == 0;
    std::printf("\n1. Проверка блока по контрольному примеру стандарта\n");
    hex("K=", KEY, 32); hex("X=", input, 16);
    hex("Ожидается Y=", expected, 16); hex("Получено Y=", encrypted, 16);
    hex("Расшифровано X=", restored, 16);
    // Второй, независимый контрольный пример проверяет именно расшифрование.
    const Byte key2[32] = {
        0x92,0xBD,0x9B,0x1C,0xE5,0xD1,0x41,0x01,0x54,0x45,0xFB,0xC9,0x5E,0x4D,0x0E,0xF2,
        0x68,0x20,0x80,0xAA,0x22,0x7D,0x64,0x2F,0x26,0x87,0xF9,0x34,0x90,0x40,0x55,0x11
    };
    const Byte ct2[16] = {
        0xE1,0x2B,0xDC,0x1A,0xE2,0x82,0x57,0xEC,0x70,0x3F,0xCC,0xF0,0x95,0xEE,0x8D,0xF1
    };
    const Byte pt2[16] = {
        0x0D,0xC5,0x30,0x06,0x00,0xCA,0xB8,0x40,0xB3,0x84,0x48,0xE5,0xE9,0x93,0xF4,0x21
    };
    Belt second(key2);
    second.decrypt_block(ct2, restored);
    ok &= std::memcmp(pt2, restored, 16) == 0;
    std::printf("Контроль зашифрования и расшифрования: %s\n", ok ? "OK" : "ОШИБКА");
    return ok;
}

bool restored_text(FILE* file, const Byte* text, std::size_t length) {
    Byte data[64];
    std::rewind(file);
    std::size_t n = std::fread(data, 1, sizeof(data), file);
    return !std::ferror(file) && n == length && std::memcmp(data, text, length) == 0;
}

bool text_demo(const Belt& cipher, const char* text) {
    const Byte* input = reinterpret_cast<const Byte*>(text);
    std::size_t n = std::strlen(text);
    File source(std::tmpfile()), ecb(std::tmpfile()), ecb_back(std::tmpfile());
    File ofb(std::tmpfile()), ofb_back(std::tmpfile());
    if (!source.f || !ecb.f || !ecb_back.f || !ofb.f || !ofb_back.f || n > 64) return false;
    if (std::fwrite(input, 1, n, source.f) != n) return false;
    std::rewind(source.f);
    if (!ecb_encrypt(source.f, ecb.f, cipher)) return false;
    std::rewind(ecb.f);
    Byte encrypted[80];
    std::size_t ecb_n = std::fread(encrypted, 1, sizeof(encrypted), ecb.f);
    std::printf("\nТекст: \"%s\"; длина: %zu байт\n", text, n);
    std::printf("PKCS#7: %zu байт со значением 0x%02X; длина ECB: %zu\n",
        16 - n % 16, unsigned(16 - n % 16), ecb_n);
    hex("ECB=", encrypted, ecb_n);
    std::rewind(ecb.f);
    bool ecb_ok = ecb_decrypt(ecb.f, ecb_back.f, cipher) && restored_text(ecb_back.f, input, n);
    std::rewind(source.f);
    if (!ofb_file(source.f, ofb.f, cipher, IV)) return false;
    std::rewind(ofb.f);
    std::size_t ofb_n = std::fread(encrypted, 1, sizeof(encrypted), ofb.f);
    std::printf("OFB: без паддинга; длина: %zu\n", ofb_n);
    hex("OFB=", encrypted, ofb_n);
    std::rewind(ofb.f);
    bool ofb_ok = ofb_file(ofb.f, ofb_back.f, cipher, IV) && restored_text(ofb_back.f, input, n);
    std::printf("Восстановленный текст ECB и OFB: %s\n", ecb_ok && ofb_ok ? text : "ОШИБКА");
    return ecb_ok && ofb_ok && ecb_n == (n / 16 + 1) * 16 && ofb_n == n;
}

// operation: 0 -- ECB зашифровать, 1 -- ECB расшифровать, 2 -- OFB в обе стороны.
bool process_file(const char* source, const char* destination, const Belt& cipher, unsigned operation) {
    File input(std::fopen(source, "rb")), output(std::fopen(destination, "wb"));
    if (!input.f || !output.f) return false;
    bool ok = operation == 0 ? ecb_encrypt(input.f, output.f, cipher) :
        operation == 1 ? ecb_decrypt(input.f, output.f, cipher) : ofb_file(input.f, output.f, cipher, IV);
    return std::fflush(output.f) == 0 && ok;
}

bool equal_files(const char* first, const char* second) {
    File a(std::fopen(first, "rb")), b(std::fopen(second, "rb"));
    if (!a.f || !b.f) return false;
    Byte x[256], y[256];
    for (;;) {
        std::size_t nx = std::fread(x, 1, sizeof(x), a.f), ny = std::fread(y, 1, sizeof(y), b.f);
        if (std::ferror(a.f) || std::ferror(b.f) || nx != ny || std::memcmp(x, y, nx)) return false;
        if (nx == 0) return true;
    }
}

bool file_demo(const Belt& cipher, const char* folder, const char* source, bool show_blocks) {
    char ecb[1024], ofb[1024], back_ecb[1024], back_ofb[1024];
    const char* prefix = show_blocks ? "pattern" : "message";
    char name[80];
    std::snprintf(name, sizeof(name), "%s_ecb.bin", prefix);
    if (!path(ecb, folder, name)) return false;
    std::snprintf(name, sizeof(name), "%s_ofb.bin", prefix);
    if (!path(ofb, folder, name)) return false;
    std::snprintf(name, sizeof(name), "%s_ecb_restored.bin", prefix);
    if (!path(back_ecb, folder, name)) return false;
    std::snprintf(name, sizeof(name), "%s_ofb_restored.bin", prefix);
    if (!path(back_ofb, folder, name)) return false;
    bool ok = process_file(source, ecb, cipher, 0) && process_file(ecb, back_ecb, cipher, 1) &&
        process_file(source, ofb, cipher, 2) && process_file(ofb, back_ofb, cipher, 2) &&
        equal_files(source, back_ecb) && equal_files(source, back_ofb);
    if (show_blocks && ok) {
        File a(std::fopen(ecb, "rb")), b(std::fopen(ofb, "rb"));
        if (!a.f || !b.f) return false;
        Byte x[128], y[128];
        if (std::fread(x, 1, sizeof(x), a.f) != sizeof(x) ||
            std::fread(y, 1, sizeof(y), b.f) != sizeof(y)) return false;
        unsigned same_ecb = 0, same_ofb = 0;
        for (unsigned j = 0; j < 8; ++j) {
            if (j < 4) {
                std::printf("Блок %u:\n", j + 1);
                hex("  ECB=", x + 16 * j, 16); hex("  OFB=", y + 16 * j, 16);
            }
            if (j) {
                same_ecb += std::memcmp(x, x + 16 * j, 16) == 0;
                same_ofb += std::memcmp(y, y + 16 * j, 16) == 0;
            }
        }
        std::printf("Совпадений с первым блоком среди остальных 7: ECB=%u, OFB=%u\n", same_ecb, same_ofb);
        ok &= same_ecb == 7 && same_ofb == 0;
    }
    std::printf("Восстановление файла %s в обоих режимах: %s\n", prefix, ok ? "OK" : "ОШИБКА");
    return ok;
}

bool precompute_demo(const Belt& cipher, const char* folder) {
    using Clock = std::chrono::steady_clock;
    Byte input[4096], direct[4096], prepared[4096], gamma[4096], state[16];
    for (unsigned j = 0; j < sizeof(input); ++j) input[j] = Byte(j * 17 + 12);
    double direct_ms = 0, prepare_ms = 0, xor_ms = 0;
    bool ok = true;
    const unsigned repeats = 8;
    for (unsigned test = 0; test < repeats; ++test) {
        std::memcpy(direct, input, sizeof(input)); std::memcpy(state, IV, 16);
        auto start = Clock::now();
        for (unsigned j = 0; j < sizeof(input); j += 16) {
            ofb_generate(cipher, state, gamma, 1);
            ofb_xor(direct + j, gamma, 16);
        }
        auto finish = Clock::now();
        direct_ms += std::chrono::duration<double, std::milli>(finish - start).count();
        std::memcpy(prepared, input, sizeof(input)); std::memcpy(state, IV, 16);
        start = Clock::now();
        ofb_generate(cipher, state, gamma, sizeof(input) / 16);
        finish = Clock::now();
        prepare_ms += std::chrono::duration<double, std::milli>(finish - start).count();
        start = Clock::now();
        ofb_xor(prepared, gamma, sizeof(input));
        finish = Clock::now();
        xor_ms += std::chrono::duration<double, std::milli>(finish - start).count();
        ok &= std::memcmp(direct, prepared, sizeof(input)) == 0;
    }
    direct_ms /= repeats; prepare_ms /= repeats; xor_ms /= repeats;
    std::printf("\n4. Предварительная генерация гаммы OFB (4096 байт, %u повторов)\n", repeats);
    std::printf("Обычная обработка, мс: %.6f\nГенерация гаммы заранее, мс: %.6f\n", direct_ms, prepare_ms);
    std::printf("XOR с готовой гаммой, мс: %.6f\nВсего с подготовкой, мс: %.6f\n", xor_ms, prepare_ms + xor_ms);
    std::printf("Совпадение двух способов: %s\n", ok ? "OK" : "ОШИБКА");
    std::printf("Предварительная генерация переносит работу до поступления данных; полное время не обязано уменьшаться.\n");
    char filename[1024];
    if (!path(filename, folder, "ofb_timing.csv")) return false;
    File csv(std::fopen(filename, "w"));
    if (!csv.f) return false;
    std::fprintf(csv.f, "bytes,repeats,direct_ms,prepare_ms,xor_ms,total_ms,equal\n4096,%u,%.9f,%.9f,%.9f,%.9f,%u\n",
        repeats, direct_ms, prepare_ms, xor_ms, prepare_ms + xor_ms, unsigned(ok));
    return std::fflush(csv.f) == 0 && ok;
}
}

int main(int argc, char** argv) {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8); SetConsoleCP(CP_UTF8);
#endif
    if (argc < 2 || argc > 3) {
        std::fprintf(stderr, "Запуск: lab3.exe папка_результатов [файл_сообщения]\n"); return 2;
    }
    Belt cipher(KEY);
    std::printf("ЛАБОРАТОРНАЯ РАБОТА 3. ЦЕВАН К. А. ВАРИАНТ 12\nБелТ: блок 128 бит, ключ 256 бит, 8 раундов.\n");
    bool ok = block_test(cipher);
    if (!ok) return 1;
    std::printf("\n2. Тестовые строки и дополнение PKCS#7\n");
    hex("IV для учебных примеров OFB=", IV, 16);
    ok &= text_demo(cipher, "Lab 3");
    ok &= text_demo(cipher, "0123456789ABCDEF");
    ok &= text_demo(cipher, "Laboratory work 3, variant 12.");
    Byte bad_padding[16] = {};
    std::size_t used = 0;
    bool rejected = !unpad_block(bad_padding, used);
    std::printf("Нулевой байт паддинга: %s\n", rejected ? "отклонён" : "ОШИБКА");
    ok &= rejected;
    std::printf("\n3. Файл с повторяющимися блоками\n");
    char pattern[1024];
    if (!path(pattern, argv[1], "pattern.bin")) return 2;
    {
        File f(std::fopen(pattern, "wb"));
        if (!f.f) return 2;
        for (unsigned j = 0; j < 8; ++j)
            if (std::fwrite("0123456789ABCDEF", 1, 16, f.f) != 16) return 2;
        if (std::fflush(f.f)) return 2;
    }
    std::printf("Вход: 8 одинаковых блоков по 16 байт, всего 128 байт.\n");
    ok &= file_demo(cipher, argv[1], pattern, true);
    ok &= precompute_demo(cipher, argv[1]);
    if (argc == 3) {
        std::printf("\nСообщение из файла: %s\n", argv[2]);
        ok &= file_demo(cipher, argv[1], argv[2], false);
    }
    std::printf("\nИтог: %s. Результаты: %s\n", ok ? "OK" : "ОШИБКА", argv[1]);
    return ok ? 0 : 1;
}
