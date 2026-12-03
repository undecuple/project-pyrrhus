/* SPDX-License-Identifier: MIT */
#pragma once

#include "kz2_menu_connections.h"
#include "kz2_port_rows.h"

#ifdef _WIN32
#include <windows.h>
#include <cerrno>
#include <cstdlib>
#include <mutex>

extern "C" int pad_kb_sibling_path(const wchar_t* name, wchar_t* out, size_t capacity);
extern "C" void cellAudioSetOutputMode(unsigned channels);

namespace kz2audio {

struct AudioOutput {
    const char* name;
    unsigned channels;
};

constexpr AudioOutput outputs[] = {{"AUTO", 0}, {"2.0", 2}, {"2.1", 3}, {"5.1", 6}};
constexpr size_t output_count = sizeof outputs / sizeof outputs[0];
inline std::mutex audio_mutex;
inline size_t selected_output = 1;

inline bool read_gameplay(const wchar_t* path, std::string& text)
{
    FILE* file = _wfopen(path, L"rb");
    if (!file) return errno == ENOENT;
    constexpr size_t limit = 1u << 20;
    char buffer[4096];
    size_t count;
    while ((count = fread(buffer, 1, sizeof buffer, file)) != 0 && text.size() + count <= limit)
        text.append(buffer, count);
    const bool ok = count == 0 && !ferror(file);
    fclose(file);
    return ok;
}

inline bool save_output(size_t index)
{
    wchar_t path[1100];
    std::string text;
    if (!pad_kb_sibling_path(L"gameplay.ini", path, 1100) || !read_gameplay(path, text))
        return false;
    text = kz2rows::ini_set(text, "audio", "output", outputs[index].name);
    const std::wstring temporary = std::wstring(path) + L".audio." + std::to_wstring(GetCurrentProcessId()) + L".tmp";
    FILE* file = _wfopen(temporary.c_str(), L"wb");
    if (!file) return false;
    const bool written = fwrite(text.data(), 1, text.size(), file) == text.size();
    const bool closed = fclose(file) == 0;
    if (written && closed &&
        MoveFileExW(temporary.c_str(), path, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH))
        return true;
    DeleteFileW(temporary.c_str());
    return false;
}

inline bool audio_setting(const char* command, char* reply, size_t capacity)
{
    std::lock_guard<std::mutex> lock(audio_mutex);
    if (strcmp(command, "cycle") == 0) {
        const size_t next = (selected_output + 1) % output_count;
        if (save_output(next)) selected_output = next;
        else fprintf(stderr, "[audio-settings] Could not save output to gameplay.ini\n");
    } else if (strcmp(command, "get") != 0) {
        return false;
    }
    snprintf(reply, capacity, "%s", outputs[selected_output].name);
    return true;
}

/* ENHANCEMENT: Windows speaker selection, independent of the guest stereo setting (#119). */
inline void initialize()
{
    const char* enabled = getenv("KZ2_AUDIO_OUTPUT_MENU");
    if (!enabled || strcmp(enabled, "1") != 0) return;

    wchar_t path[1100];
    std::string text, name;
    if (pad_kb_sibling_path(L"gameplay.ini", path, 1100) && read_gameplay(path, text) &&
        kz2rows::ini_get(text, "audio", "output", &name)) {
        for (size_t i = 0; i < output_count; ++i) {
            if (kz2rows::ieq(name, outputs[i].name)) {
                selected_output = i;
                break;
            }
        }
    }

    cellAudioSetOutputMode(outputs[selected_output].channels);
    fprintf(stderr, "[audio-settings] Requested WASAPI output: %s\n", outputs[selected_output].name);
    const char* bridge = getenv("KZ2_MENU_PAGES");
    if (!bridge || bridge[0] != '0') kz2menu::connect(kz2menu::Settings::Audio, audio_setting);
}

}  // namespace kz2audio
#else
namespace kz2audio {
inline void initialize() {}
}
#endif
