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
constexpr const auto& slider = kz2rows::mouse_sensitivity_slider;

std::mutex settings_mutex;
double values[Count] = {slider.def, slider.def, 0};
unsigned dirty = 0;
std::chrono::steady_clock::time_point save_after;

// The INI stores normalized gains, while the menu now shows the direct sensitivity.
double from_gain(double gain)
{
    return kz2rows::snap(slider, gain * KZ2_MOUSE_HIP_SCALE);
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
                                  i == Invert ? kz2rows::num(values[i], 0) : kz2rows::num(values[i] / KZ2_MOUSE_HIP_SCALE, 3));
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
        set_value(Hip, slider.def);
        set_value(Aim, slider.def);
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
    snprintf(reply, capacity, "%.*f", slider.decimals, values[axis]);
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
    const double hip_gain = startup.mouse_hip > 0.0f && !startup.mouse_sens_override ?
        startup.mouse_hip : startup.mouse_sens / KZ2_MOUSE_SENS_DEF;
    // Keep legacy values in the original slider units. The new hip and aim
    // scales apply only when the opt-in sliders drive the on-foot look.
    const double aim_gain = startup.mouse_ads > 0.0f ?
        startup.mouse_ads : startup.mouse_sens * startup.mouse_zoom / KZ2_MOUSE_SENS_DEF;
    values[Hip] = from_gain(hip_gain);
    values[Aim] = from_gain(aim_gain);
    values[Invert] = startup.mouse_foot_invert >= 0 ? startup.mouse_foot_invert : startup.mouse_invert;
    enabled = true;

    const char* editor = getenv("KZ2_KEYBOARD_EDITOR");
    const char* pages = getenv("KZ2_MENU_PAGES");
    if (editor && strcmp(editor, "1") == 0 && !(pages && pages[0] == '0'))
        kz2menu::connect(kz2menu::Settings::Mouse, handle);
#endif
}

bool kz2_mouse_settings_enabled()
{
    return enabled;
}

void kz2_mouse_settings_snapshot(kz2_gameplay_cfg* cfg)
{
    *cfg = *kz2_gameplay_get();
    cfg->mouse_ads = 0.0f;
#ifdef _WIN32
    if (!enabled) return;
    std::lock_guard<std::mutex> lock(settings_mutex);
    cfg->mouse_sens = (float)values[Hip];
    cfg->mouse_ads = (float)(values[Aim] / KZ2_MOUSE_HIP_SCALE);
    cfg->mouse_invert = (int)values[Invert];
#endif
}
