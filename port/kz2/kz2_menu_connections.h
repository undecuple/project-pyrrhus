/* SPDX-License-Identifier: MIT */
#pragma once

#include <atomic>
#include <cstdio>
#include <cstring>

namespace kz2menu {

enum class Settings { Mouse, Audio };
using SettingsHandler = bool (*)(const char* command, char* reply, size_t capacity);

namespace detail {
inline std::atomic<SettingsHandler> mouse_handler{nullptr}, audio_handler{nullptr};

inline std::atomic<SettingsHandler>& handler_for(Settings settings)
{
    return settings == Settings::Mouse ? mouse_handler : audio_handler;
}
}  // namespace detail

// Register once before guest menu pages can load. The handler lives for the process.
inline bool connect(Settings settings, SettingsHandler handler)
{
    SettingsHandler empty = nullptr;
    return handler && detail::handler_for(settings).compare_exchange_strong(empty, handler);
}

inline bool connected(Settings settings)
{
    return detail::handler_for(settings).load() != nullptr;
}

// A settings prefix belongs to its provider, even when it is disconnected.
// Return false only for unrelated commands so Display keeps its existing bridge.
inline bool dispatch(const char* command, char* reply, size_t capacity)
{
    Settings settings;
    if (std::strncmp(command, "mouse ", 6) == 0) settings = Settings::Mouse;
    else if (std::strncmp(command, "audio ", 6) == 0) settings = Settings::Audio;
    else return false;

    if (!reply || capacity == 0) return true;
    const auto handler = detail::handler_for(settings).load();
    reply[0] = '\0';
    if (!handler || !handler(command + 6, reply, capacity) || !reply[0])
        std::snprintf(reply, capacity, "%s", "error");
    reply[capacity - 1] = '\0';
    return true;
}

}  // namespace kz2menu
