/* SPDX-License-Identifier: MIT */
#include "kz2_mouse_settings.h"
#include "kz2_menu_connections.h"
#include "kz2_port_rows.h"

#include <cerrno>
#include <chrono>
#include <mutex>
#include <string>
#ifdef _WIN32
#include <windows.h>
extern "C" int pad_kb_sibling_path(const wchar_t* name, wchar_t* out, size_t n);
#endif

namespace {

bool enabled = false;

#ifdef _WIN32
enum Axis { Hip, Aim, Invert, Count };
constexpr const char* keys[] = {"mouse_hip_sensitivity", "mouse_ads_sensitivity", "mouse_foot_invert_y"};
const kz2rows::Row slider = {
    nullptr, nullptr, nullptr, kz2rows::RANGE, 0.5, 5.0, 0.5, 1.0, 1,
    nullptr, nullptr, 0, "gameplay.ini", "mouse", nullptr
};

std::mutex settings_mutex;
double values[Count] = {KZ2_MOUSE_HIP_DEF, KZ2_MOUSE_ADS_DEF, 0};
double gains[2] = {KZ2_MOUSE_HIP_DEF, KZ2_MOUSE_ADS_DEF};
unsigned dirty = 0;
std::chrono::steady_clock::time_point save_after;

double gain(double value)
{
    return value <= 1.0 ? value : 1.0 + (value - 1.0) * 0.5;
}

double from_gain(double value)
{
    return kz2rows::snap(slider, value <= 1.0 ? value : 1.0 + (value - 1.0) * 2.0);
}

bool read_ini(const wchar_t* path, std::string& ini)
{
    FILE* file = _wfopen(path, L"rb");
    if (!file) return errno == ENOENT;
    constexpr size_t limit = 1u << 20;
    char buffer[4096];
    size_t n;
    while ((n = fread(buffer, 1, sizeof buffer, file)) && ini.size() + n <= limit)
        ini.append(buffer, n);
    const bool ok = !n && !ferror(file);
    fclose(file);
    return ok;
}

bool save_ini()
{
    wchar_t path[1100];
    std::string ini;
    if (!pad_kb_sibling_path(L"gameplay.ini", path, 1100) || !read_ini(path, ini)) return false;
    for (unsigned i = 0; i < Count; ++i) {
        if (dirty & (1u << i))
            ini = kz2rows::ini_set(ini, "mouse", keys[i],
                                  i == Invert ? kz2rows::num(values[i], 0) : kz2rows::num(gain(values[i]), 2));
    }

    // Keep the previous file available until the entire update is written.
    const std::wstring temporary = std::wstring(path) + L".mouse.tmp";
    FILE* file = _wfopen(temporary.c_str(), L"wb");
    if (!file) return false;
    const bool written = fwrite(ini.data(), 1, ini.size(), file) == ini.size();
    const bool closed = fclose(file) == 0;
    if (written && closed && MoveFileExW(temporary.c_str(), path, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        dirty = 0;
        return true;
    }
    DeleteFileW(temporary.c_str());
    return false;
}

void set_value(Axis axis, double value)
{
    values[axis] = value;
    if (axis != Invert) gains[axis] = gain(value);
    dirty |= 1u << axis;
    save_after = std::chrono::steady_clock::now() + std::chrono::milliseconds(350);
}

bool handle(const char* command, char* reply, size_t capacity)
{
    std::lock_guard<std::mutex> lock(settings_mutex);
    const std::string cmd(command);
    if (cmd == "save" || cmd == "flush") {
        const char* result = "ok";
        if (dirty) {
            if (cmd == "save" && std::chrono::steady_clock::now() < save_after) result = "pending";
            else if (!save_ini()) result = "error";
        }
        snprintf(reply, capacity, "%s", result);
        return true;
    }
    if (cmd == "reset") {
        set_value(Hip, KZ2_MOUSE_HIP_DEF);
        set_value(Aim, KZ2_MOUSE_ADS_DEF);
        set_value(Invert, 0);
        snprintf(reply, capacity, "ok");
        return true;
    }
    if (cmd == "get invert" || cmd == "cycle invert") {
        if (cmd == "cycle invert") set_value(Invert, values[Invert] == 0);
        snprintf(reply, capacity, "%d", (int)values[Invert]);
        return true;
    }

    Axis axis;
    if (cmd == "get sens" || cmd.rfind("set sens ", 0) == 0) axis = Hip;
    else if (cmd == "get zoom" || cmd.rfind("set zoom ", 0) == 0) axis = Aim;
    else return false;
    if (cmd.rfind("set ", 0) == 0) {
        double value;
        if (!kz2rows::parse(slider, cmd.substr(9), &value)) return false;
        if (values[axis] != value) set_value(axis, value);
    }
    snprintf(reply, capacity, "%.1f", values[axis]);
    return true;
}
#endif

} // namespace

void kz2_mouse_settings_install()
{
#ifdef _WIN32
    // Enable independent sensitivity and inversion for on-foot mouse look.
    const char* feature = getenv("KZ2_MOUSE_MENU");
    if (!feature || strcmp(feature, "1") != 0) return;
    const auto& startup = *kz2_gameplay_get();
    if (!startup.mouse_look) return;
    gains[Hip] = startup.mouse_hip > 0.0f && !startup.mouse_sens_override ?
        startup.mouse_hip : startup.mouse_sens / KZ2_MOUSE_HIP_SCALE;
    gains[Aim] = startup.mouse_ads > 0.0f ?
        startup.mouse_ads : startup.mouse_sens * startup.mouse_zoom / KZ2_MOUSE_ADS_SCALE;
    values[Hip] = from_gain(gains[Hip]);
    values[Aim] = from_gain(gains[Aim]);
    values[Invert] = startup.mouse_foot_invert >= 0 ? startup.mouse_foot_invert : startup.mouse_invert;
    enabled = true;

    const char* editor = getenv("KZ2_KEYBOARD_EDITOR");
    const char* pages = getenv("KZ2_MENU_PAGES");
    if (editor && strcmp(editor, "1") == 0 && !(pages && pages[0] == '0'))
        kz2menu::connect(kz2menu::Settings::Mouse, handle);
#endif
}

void kz2_mouse_settings_snapshot(kz2_gameplay_cfg* cfg)
{
    *cfg = *kz2_gameplay_get();
    cfg->mouse_ads = 0.0f;
#ifdef _WIN32
    if (!enabled) return;
    std::lock_guard<std::mutex> lock(settings_mutex);
    cfg->mouse_sens = (float)gains[Hip] * KZ2_MOUSE_HIP_SCALE;
    cfg->mouse_ads = (float)gains[Aim];
    cfg->mouse_invert = (int)values[Invert];
#endif
}
