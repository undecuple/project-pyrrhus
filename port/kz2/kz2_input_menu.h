/* SPDX-License-Identifier: MIT */
#pragma once

#include "kz2_menu_text.h"
#include "kz2_menu_translations.h"

namespace kz2mt {

struct NativeKbInput { const char* host; const char* shown; const char* label; };
static const NativeKbInput NativeKB_INPUTS[] = {
    {"up", "D-PAD UP", "objective / scope zoom"},
    /* EDeviceFunction 52..54 are InventoryQuickSelect1..3; the 1.29 profile maps them to Left, Down, Right. */
    {"down", "D-PAD DOWN", "select grenade"},
    {"left", "D-PAD LEFT", "select lightning grenade"},
    {"right", "D-PAD RIGHT", "select combat knife"},
    {"cross", "CROSS", "jump, vault; menu accept"},
    {"circle", "CIRCLE", "use; menu back"},
    {"square", "SQUARE", "reload, pick up weapon"},
    {"triangle", "TRIANGLE", "next weapon"},
    {"l1", "L1", "close combat"},
    {"r1", "R1", "fire"},
    {"l2", "L2", "crouch, cover"},
    {"r2", "R2", "throw grenade"},
    {"l3", "L3", "sprint (hold)"},
    {"r3", "R3", "zoom / flashlight"},
    {"start", "START", "pause menu"},
    {"select", "SELECT", "select"},
    {"ls_up", "LEFT STICK UP", "move forward (left stick up)"},
    {"ls_down", "LEFT STICK DOWN", "move back"},
    {"ls_left", "LEFT STICK LEFT", "strafe left"},
    {"ls_right", "LEFT STICK RIGHT", "strafe right"},
    {"rs_up", "RIGHT STICK UP", "look up (right stick up)"},
    {"rs_down", "RIGHT STICK DOWN", "look down"},
    {"rs_left", "RIGHT STICK LEFT", "turn left"},
    {"rs_right", "RIGHT STICK RIGHT", "turn right"},
};
static constexpr int KB_INPUT_COUNT = sizeof NativeKB_INPUTS / sizeof NativeKB_INPUTS[0];
static const char* const KB_ES[][2] = {
    {"CRUCETA ARR.", "Objetivo/Zoom X2 - X5"},
    {"CRUCETA ABA.", "Seleccionar granada"}, {"CRUCETA IZQ.", "Granada eléctrica"},
    {"CRUCETA DER.", "Cuchillo de combate"},
    {"CRUZ", "Saltar / aceptar"}, {"CÍRCULO", "Usar / volver"},
    {"CUADRADO", "Recargar/Recoger (Mantener)"}, {"TRIÁNGULO", "Arma siguiente"},
    {"L1", "Cuerpo a cuerpo"}, {"R1", "Disparar"}, {"L2", "Agacharse / cubrirse"}, {"R2", "Lanzar granada"},
    {"L3", "Carrera rápida (mantener)"}, {"R3", "Zoom / linterna"}, {"START", "Pausa"}, {"SELECT", "Seleccionar"},
    {"STICK IZQ. ARR.", "Avanzar"}, {"STICK IZQ. ABA.", "Retroceder"},
    {"STICK IZQ. IZQ.", "Desplazarse a la izquierda"}, {"STICK IZQ. DER.", "Desplazarse a la derecha"},
    {"STICK DER. ARR.", "Mirar arriba"}, {"STICK DER. ABA.", "Mirar abajo"},
    {"STICK DER. IZQ.", "Girar a la izquierda"}, {"STICK DER. DER.", "Girar a la derecha"},
};
static_assert(KB_INPUT_COUNT == sizeof KB_ES / sizeof KB_ES[0], "Keyboard translations must match the editor");
static_assert(sizeof KB_ES / sizeof KB_ES[0] == sizeof NativeKB_INPUTS / sizeof NativeKB_INPUTS[0]);
static const int NativeKB_LIST_Y = 40, NativeKB_LIST_H = 316, NativeKB_ROW_H = 29;
static const int NativeKB_COL_NAME = 0, NativeKB_COL_CAP = 200, NativeKB_COL_K0 = 530, NativeKB_COL_K1 = 735;

/* ---------------------------------------------------------------- small helpers */
inline std::string kb_script(MenuLanguage language)
{
    std::string script = "global gKbNames = { ";
    for (size_t i = 0; i < sizeof NativeKB_INPUTS / sizeof NativeKB_INPUTS[0]; ++i)
        script += lua(tr(language, NativeKB_INPUTS[i].label, KB_ES[i][1])) + ", ";
    script += R"lua(}
global gKbList = nil
global gKbHint = nil
global gKbTags = {}
global gKbValues = {}
global gKbRow = -1
global gKbSlot = 0
global gKbResetArmed = false

function Kb(cmd)
    gPlayerProfile:SetTimeZone("kb:" .. cmd)
    return gPlayerProfile:GetTimeZone()
end

function RefreshHint()
    local st = Kb("state")
    if gKbResetArmed then
        gKbHint:SetValue(CONFIRM_RESET)
    elseif st == "capture" then
        gKbHint:SetValue(CAPTURE_HINT)
    elseif st == "taken" then
        local row = Kb("taken row") + 0
        local owner = OTHER_ACTION
        if row >= 0 then owner = gKbNames[row + 1] end
        gKbHint:SetValue(KbKeyLabel(Kb("taken key")) .. ALREADY_ASSIGNED .. owner)
    elseif st == "conflict" then
        gKbHint:SetValue(KbKeyLabel(Kb("cf key")) .. EXISTING_CONFLICT)
    elseif st == "timeout" then
        gKbHint:SetValue(NO_INPUT)
    else
        gKbHint:SetValue(EDIT_HINT)
    end
end

function DrawCell(row, slot)
    if row < 0 or row >= getn(gKbNames) then return end
    local index = row * 2 + slot + 1
    local value = gKbValues[index]
    if row == gKbRow and slot == gKbSlot then value = "[ " .. value .. " ]" end
    gKbTags[index]:SetValue(value)
end

function Refresh()
    for row = 0, getn(gKbNames) - 1 do
        for slot = 0, 1 do
            local value = Kb("key " .. row .. " " .. slot)
            value = KbKeyLabel(value)
            if Kb("dup " .. row .. " " .. slot) == "1" then value = value .. " !" end
            gKbValues[row * 2 + slot + 1] = value
            DrawCell(row, slot)
        end
    end
    RefreshHint()
end

function OnRowChange()
    if not gKbList then return end
    local old = gKbRow
    gKbRow = gKbList:GetSelectedIndex()
    if old ~= gKbRow then gKbResetArmed = false end
    Kb("sel " .. gKbRow .. " " .. gKbSlot)
    DrawCell(old, gKbSlot)
    DrawCell(gKbRow, gKbSlot)
    RefreshHint()
end

function SelectColumn(slot)
    if gKbRow < 0 or gKbRow >= getn(gKbNames) or slot == gKbSlot then return end
    local old = gKbSlot
    gKbSlot = slot
    Kb("sel " .. gKbRow .. " " .. gKbSlot)
    DrawCell(gKbRow, old)
    DrawCell(gKbRow, gKbSlot)
    RefreshHint()
end

function SelectPrimary() SelectColumn(0) end
function SelectSecondary() SelectColumn(1) end

function Capture()
    local row = gKbList:GetSelectedIndex()
    if row < 0 or row >= getn(gKbNames) then return end
    Kb("sel " .. row .. " " .. gKbSlot)
    Kb("capture " .. row .. " " .. gKbSlot)
    Refresh()
end

function ResetDefaults()
    if not gKbResetArmed then
        gKbResetArmed = true
        RefreshHint()
        return
    end
    Kb("reset")
    gKbResetArmed = false
    Refresh()
    gKbHint:SetValue(RESET_DONE)
end

function OpenPanel()
    gKbResetArmed = false
    gBrowserContext:SetPageValue("buttonlegend.ok", LABEL_SELECT)
    gBrowserContext:SetPageValue("buttonlegend.cancel", LABEL_BACK)
    gBrowserContext:SetPageValue("buttonlegend.updown", LABEL_NAVIGATE)
    gKbList = gBrowser:GetTagByName("listKeyboard")
    gKbHint = gBrowser:GetTagByName("kbHint")
    for row = 0, getn(gKbNames) - 1 do
        for slot = 0, 1 do
            gKbTags[row * 2 + slot + 1] = gBrowser:GetTagByName("kbk_" .. row .. "_" .. slot)
            gKbValues[row * 2 + slot + 1] = "---"
        end
    end
    local panel = gBrowser:GetTagByName("panelKeyboard")
    panel:SetOnClick(LEFT_BUTTON, "keyboardscript.SelectPrimary()")
    panel:SetOnClick(RIGHT_BUTTON, "keyboardscript.SelectSecondary()")
    gKbList:SetOnChange("keyboardscript.OnRowChange")
    if gKbList:GetSelectedIndex() < 0 then gKbList:SetSelectedIndex(0) end
    gKbList:SetSelected(true)
    OnRowChange()
    Refresh()
end

function OnLeavePage()
    if gKbList then Kb("cancel") end
end

function OnUpdatePage()
    if gKbList and Kb("poll") == "changed" then Refresh() end
end

function ClosePanel()
    if gKbResetArmed then
        gKbResetArmed = false
        RefreshHint()
        return
    end
    Kb("cancel")
    gKbList:SetSelected(false)
    gKbList = nil
    gBrowser:CallFunction("inputscript", "ReturnFromBindings()")
end
)lua";
    const char* labels[][3] = {
        { "CONFIRM_RESET", "Press Enter again to restore all bindings.", "Pulsa Intro otra vez para restablecer todas las asignaciones." },
        { "CAPTURE_HINT", "Press a key, a mouse button or scroll. Esc cancels.", "Pulsa una tecla, un botón o gira la rueda. Esc cancela." },
        { "OTHER_ACTION", "another action", "otra acción" },
        { "ALREADY_ASSIGNED", " is already assigned to ", " ya está asignada a " },
        { "EXISTING_CONFLICT", " is assigned twice. Select one slot to clear it.", " está asignada dos veces. Selecciona una casilla y bórrala." },
        { "NO_INPUT", "No input received.", "No se ha detectado ninguna entrada." },
        { "EDIT_HINT", "Choose the primary or secondary slot with Left / Right. Enter to assign.", "Elige la tecla 1 o 2 con Izq. / Der. Pulsa Intro para asignar." },
        { "RESET_DONE", "Default bindings restored.", "Asignaciones predeterminadas restauradas." },
        { "LABEL_SELECT", "SELECT", "SELECCIONAR" },
        { "LABEL_BACK", "BACK", "ATRÁS" },
        { "LABEL_NAVIGATE", "NAVIGATE", "NAVEGAR" },
    };
    for (const auto& label : labels)
        script.replace(script.find(label[0]), strlen(label[0]), lua(tr(language, label[1], label[2])));
    const char* key_labels[][2] = {
        { "Wheel Up", "Rueda arriba" }, { "Wheel Down", "Rueda abajo" },
        { "Space", "Espacio" }, { "Backspace", "Retroceso" }, { "Enter", "Intro" },
        { "Caps Lock", "Bloq Mayús" }, { "Page Up", "Re Pág" }, { "Page Down", "Av Pág" },
        { "Insert", "Insert" }, { "Delete", "Supr" }, { "Home", "Inicio" }, { "End", "Fin" },
        { "Left", "Izquierda" }, { "Up", "Arriba" }, { "Right", "Derecha" }, { "Down", "Abajo" },
        { "L Shift", "Mayús izq." }, { "R Shift", "Mayús der." }, { "L Ctrl", "Ctrl izq." },
        { "R Ctrl", "Ctrl der." }, { "L Alt", "Alt izq." }, { "R Alt", "Alt der." }, { "Minus", "-" },
    };
    std::string names = "global gKbKeyLabels = {\n";
    for (const auto& entry : key_labels)
        names += "[" + lua(entry[0]) + "] = " + lua(tr(language, entry[0], entry[1])) + ",\n";
    for (int button = 1; button <= 5; ++button)
        names += "[" + lua("Mouse " + std::to_string(button)) + "] = " +
            lua(std::string(tr(language, "Mouse ", "Ratón ")) + std::to_string(button)) + ",\n";
    return names + "}\nfunction KbKeyLabel(key) return gKbKeyLabels[key] or key end\n" + script;
}

inline std::string kb_body(MenuLanguage language)
{
    std::vector<std::string> t;
    auto a = [&](const std::string& s) { t.push_back(s); };
    auto I = [](long v) { return std::to_string(v); };
    a("<_p name=\"panelKeyboard\" c=\"_Normal\" p=\"196,196,956,410\" a=\"default\" g=\"0\" m=\"true\" />");
    a("<_t name=\"kbHeadAction\" c=\"_Small\" p=\"14,10," + I(NativeKB_COL_CAP - NativeKB_COL_NAME) + ",29\" l=\"#FFFFFFC0\" >" + tr(language, "INPUT", "ENTRADA") + "</_t>");
    a("<_t name=\"kbHeadFunction\" c=\"_Small\" p=\"" + I(14 + NativeKB_COL_CAP) + ",10,320,29\" l=\"#FFFFFFC0\" >" + tr(language, "FUNCTION", "FUNCIÓN") + "</_t>");
    a("<_t name=\"kbHeadKey0\" c=\"_Small\" p=\"" + I(14 + NativeKB_COL_K0) + ",10,200,29\" l=\"#FFFFFFC0\" >" + tr(language, "KEY", "TECLA") + "</_t>");
    a("<_t name=\"kbHeadKey1\" c=\"_Small\" p=\"" + I(14 + NativeKB_COL_K1) + ",10,200,29\" l=\"#FFFFFFC0\" >" + tr(language, "2ND KEY", "2.ª TECLA") + "</_t>");
    a("<_l name=\"listKeyboard\" c=\"TransparentListScroll\" p=\"14," + I(NativeKB_LIST_Y) + ",928," + I(NativeKB_LIST_H) +
      "\" a=\"true\" bn=\"DOWN_BUTTON\" bp=\"UP_BUTTON\" g=\"1\" m=\"true\" sa=\"300\" sh=\"false\" />");
    long y = 0;
    for (int r = 0; r < KB_INPUT_COUNT; r++) {
        const long g = 2 + r;
        const long row_height = NativeKB_ROW_H;
        const std::string h = I(row_height);
        a("<_i name=\"kbrow_" + I(r) + "\" c=\"_Medium\" p=\"," + I(y) + ",," + h + "\" g=\"" + I(g) +
          "\" h=\"static://script.keyboardscript.Capture()\" />");
        a("<_t name=\"kbn_" + I(r) + "\" c=\"_Medium\" p=\"0,0,194," + h + "\" av=\"middle\" >" +
          attr(tr(language, NativeKB_INPUTS[r].shown, KB_ES[r][0])) + "</_t>");
        a("<_t name=\"kbc_" + I(r) + "\" c=\"_Small\" p=\"" + I(NativeKB_COL_CAP) + ",0,320," + h + "\" a=\"true\" av=\"middle\" >" +
          attr(language.code == "en" || language.code == "en-gb"
              ? upper(NativeKB_INPUTS[r].label) : tr(language, NativeKB_INPUTS[r].label, KB_ES[r][1])) + "</_t>");
        a("<_t name=\"kbk_" + I(r) + "_0\" c=\"_Medium\" p=\"" + I(NativeKB_COL_K0) + ",0,185," + h + "\" a=\"true\" av=\"middle\" />");
        a("<_t name=\"kbk_" + I(r) + "_1\" c=\"_Medium\" p=\"" + I(NativeKB_COL_K1) + ",0,185," + h + "\" a=\"true\" av=\"middle\" />");
        a("<_i: name=\"!\" g=\"" + I(g) + "\" />");
        y += row_height;
    }
    a("<_i name=\"kbResetDefaults\" c=\"_Medium\" p=\"," + I(y) + ",," + I(NativeKB_ROW_H) + "\" g=\"" + I(2 + KB_INPUT_COUNT) + "\" h=\"static://script.keyboardscript.ResetDefaults()\" t=\"" +
      tr(language, "RESTORE DEFAULT BINDINGS", "RESTABLECER ASIGNACIONES") + "\" />");
    a("<_i: name=\"!\" g=\"" + I(2 + KB_INPUT_COUNT) + "\" />");
    a("<_l: name=\"!\" g=\"1\" />");
    a("<_t name=\"kbHint\" c=\"_Small\" p=\"14," + I(NativeKB_LIST_Y + NativeKB_LIST_H + 4) + ",928,29\" ah=\"left\" av=\"middle\" l=\"#FFFFFFC0\" />");
    a(std::string("<_t name=\"kbShortcuts\" c=\"_Small\" p=\"14,384,928,25\" ah=\"left\" av=\"middle\" l=\"#FFFFFFC0\" >") +
      tr(language, "Ctrl + Enter: restore this slot. Shift + Enter: clear it.",
             "Ctrl + Intro: restaurar esta casilla. Mayús + Intro: borrarla.") + "</_t>");
    a("<_p: name=\"!\" g=\"0\" />");
    /* CDATA as in the game's own script blocks: the captions hold "<br>", which a plain <_s> body would end at
     * (kbpage.py wrote the body plain; a test run showed a black page because no script ran) */
    a("<_s name=\"keyboardscript\" ><![CDATA[\r\n" + kb_script(language) + "]]></_s>");
    std::string o;
    for (size_t i = 0; i < t.size(); i++) { if (i) o += " "; o += t[i]; }
    return o;
}

inline std::string input_hub_body(MenuLanguage language)
{
    return std::string("<_p name=\"inputPanel\" c=\"_Normal\" p=\"196,196,956,145\" a=\"default\" g=\"0\" m=\"true\" /> "
        "<_l name=\"inputList\" c=\"TransparentList\" p=\"14,14,928,94\" a=\"true\" bn=\"DOWN_BUTTON\" bp=\"UP_BUTTON\" g=\"1\" m=\"true\" sh=\"false\" /> "
        "<_i name=\"inputMouse\" c=\"_Medium\" p=\",0,928,36\" g=\"2\" h=\"static://script.inputscript.ShowPanel(2, 0)\" t=\"") +
        tr(language, "MOUSE SETTINGS", "AJUSTES DEL RATÓN") + "\" /> <_i: name=\"!\" g=\"2\" /> "
        "<_i name=\"inputBindings\" c=\"_Medium\" p=\",36,928,36\" g=\"3\" h=\"static://script.inputscript.ShowPanel(3, 0)\" t=\"" +
        tr(language, "ASSIGN KEYS AND BUTTONS", "ASIGNAR TECLAS Y BOTONES") + "\" /> <_i: name=\"!\" g=\"3\" /> "
        "<_l: name=\"!\" g=\"1\" /> <_p: name=\"!\" g=\"0\" /> ";
}

inline std::string input_panel_script(MenuLanguage language, const char* native_script, bool mouse)
{
    return std::string("<_t name=\"inputPageTitle\" c=\"_Large\" p=\"210,94,600,36\" a=\"true\" l=\"#000000FF\" /> "
        "<_s name=\"inputscript\" ><![CDATA[\n"
        "global gInputTitle = { ") +
        lua(tr(language, "Keyboard and mouse", "Teclado y ratón")) + ", " +
        (mouse ? lua(tr(language, "Mouse settings", "Ajustes del ratón")) : lua("")) + ", " +
        lua(tr(language, "Assign keys and buttons", "Asignar teclas y botones")) + " }\n"
        "global gInputNativeScript = " + lua(native_script) + "\nglobal gInputMouse = " + (mouse ? "true" : "false") + "\n" + R"lua(
global gInputPanels = { "inputPanel", "panelMouse", "panelKeyboard" }
global gInputLists = { "inputList", "listMouse", "listKeyboard" }
global gInputLevel = 0
global gInputLegend = {}
global gInputLegendKeys = { "ok", "cancel", "updown", "leftright" }

function OnEnterPage()
    for i = 1, getn(gInputPanels) do
        if gInputMouse or i == 3 then gBrowser:GetTagByName(gInputPanels[i]):SetVisible(false) end
    end
    gBrowser:GetTagByName("inputPageTitle"):SetVisible(false)
end

function ShowPanel(level, row)
    -- The static link dispatcher passes its arguments as strings.
    level = level + 0
    row = row + 0
    if gInputLevel > 0 then
        gBrowser:GetTagByName(gInputLists[gInputLevel]):SetSelected(false)
        gBrowser:GetTagByName(gInputPanels[gInputLevel]):SetVisible(false)
    else
        for i = 1, getn(gInputLegendKeys) do
            gInputLegend[i] = gBrowserContext:GetPageValue("buttonlegend." .. gInputLegendKeys[i])
        end
    end
    gInputLevel = level
    local active = level > 0
    gBrowser:GetTagByName("pageTitle"):SetVisible(not active)
    gBrowser:GetTagByName("pageSubTitle"):SetVisible(not active)
    gBrowser:GetTagByName("pageSubTitleRight"):SetVisible(not active)
    local title = gBrowser:GetTagByName("inputPageTitle")
    title:SetVisible(active)
    if not active then
        for i = 1, getn(gInputLegendKeys) do
            gBrowserContext:SetPageValue("buttonlegend." .. gInputLegendKeys[i], gInputLegend[i] or "")
        end
        gBrowser:CallFunction(gInputNativeScript, "RestoreInputOptions()")
        return
    end
    title:SetValue(gInputTitle[level])
    gBrowser:GetTagByName(gInputPanels[level]):SetVisible(true)
    local list = gBrowser:GetTagByName(gInputLists[level])
    list:SetSelected(true)
    if level == 1 then
        list:SetSelectedIndex(row)
    elseif level == 2 then
        gBrowser:CallFunction("mousescript", "OpenPanel()")
    else
        gBrowser:CallFunction("keyboardscript", "OpenPanel()")
    end
end

function ReturnFromBindings()
    if gInputMouse then ShowPanel(1, 1) else ShowPanel(0, 0) end
end

function Back()
    gPlayerProfile:SetTimeZone("kb:leaving")
    if gInputLevel == 3 then
        gBrowser:CallFunction("keyboardscript", "ClosePanel()")
    elseif gInputLevel == 2 then
        gBrowser:CallFunction("mousescript", "ClosePanel()")
        ShowPanel(1, 0)
    else
        ShowPanel(0, 0)
    end
end
]]></_s> )lua";
}

/* The Options page already owns its group IDs. Offset each inserted panel and
 * its closing tags so that each pair remains local to the same panel. */
inline std::string offset_input_groups(std::string body, long offset)
{
    auto groups = find_all(body, " g=\"");
    for (auto p = groups.rbegin(); p != groups.rend(); ++p) {
        const size_t start = *p + 4;
        long value;
        size_t end;
        if (!digits(body, start, &value, &end) || !at(body, end, "\"")) throw Anchor("input panel group");
        body.replace(start, end - start, std::to_string(offset + value));
    }
    return body;
}

inline std::string options_row(MenuLanguage language)
{
    return std::string("{ title = \"") + tr(language, "KEYBOARD AND MOUSE", "TECLADO Y RATÓN") +
           "\", link = \"static://script.optionsmenuscript.GoToKeyboardPage()\", description = \"" +
           tr(language, "Change the keyboard and mouse controls", "Cambia los controles de teclado y ratón") + "\", links = {}}";
}

inline void replace_widget_class(std::string& text, const std::string& tag, const char* style)
{
    const size_t start = once(text, tag, tag.c_str()) + tag.size();
    const size_t end = text.find('>', start);
    const size_t value = text.find(" c=\"", start - 1);
    if (end == std::string::npos || value == std::string::npos || value >= end) throw Anchor(tag);
    const size_t class_start = value + strlen(" c=\"");
    const size_t class_end = text.find('"', class_start);
    if (class_end == std::string::npos || class_end >= end) throw Anchor(tag);
    text.replace(class_start, class_end - class_start, style);
}

inline void panel_without_scroll(std::string& text, const char* name, const char* dimensions = nullptr)
{
    const std::string tag = "<_p name=\"" + std::string(name) + "\" ";
    replace_widget_class(text, tag, "TransparentPanel");
    const size_t start = once(text, tag, name);
    for (const char* button : { " bn=\"DOWN_BUTTON\"", " bp=\"UP_BUTTON\"" }) {
        const size_t link = text.find(button, start);
        if (link != std::string::npos && link < text.find('>', start))
            text.erase(link, strlen(button));
    }
    if (dimensions) {
        const size_t end = text.find('>', start);
        text.insert(end + 1, " <_u name=\"" + std::string(name) +
            "Background\" c=\"_PanelNormalBackground\" p=\",," + dimensions + "\" />");
    }
}

inline void disable_vertical_scroll(std::string& text, const char* name)
{
    const std::string tag = "<_l name=\"" + std::string(name) + "\" ";
    replace_widget_class(text, tag, "TransparentList");
    const size_t start = once(text, tag, name);
    const size_t end = text.find('>', start);
    if (end == std::string::npos) throw Anchor(name);
    const size_t value = text.find(" sv=\"", start);
    if (value != std::string::npos && value < end) {
        const size_t value_start = value + strlen(" sv=\"");
        const size_t value_end = text.find('"', value_start);
        if (value_end == std::string::npos || value_end >= end) throw Anchor(name);
        text.replace(value_start, value_end - value_start, "false");
    } else {
        const size_t insert = text[end - 1] == '/' ? end - 1 : end;
        text.insert(insert, " sv=\"false\"");
    }
}

inline std::string patch_native_input_options(const std::string& text, MenuLanguage language, const char* kind,
                                 const std::string& mouse_body = {})
{
    const bool main_menu = !strcmp(kind, "main");
    const bool mouse = !mouse_body.empty();
    std::string t = text;
    if (t.find("GoToKeyboardPage") != std::string::npos) throw Anchor("page already has the KEYBOARD row");
    const std::string nl = t.find("\r\n") != std::string::npos ? "\r\n" : "\n";
    const std::string list = "\", sub_menu_list=\"listControlSettings\", description = \"";
    std::vector<size_t> ends;
    for (size_t p : find_all(t, list)) {
        const size_t start = t.rfind("{ title = \"", p);
        if (start == std::string::npos || t.find(".ShowOptionsSubMenu(3)", start) >= p) continue;
        const size_t end = t.find('"', p + list.size());
        if (end != std::string::npos && at(t, end, "\", links = {}},")) ends.push_back(end + strlen("\", links = {}},"));
    }
    if (ends.size() != 1) throw Anchor("listControlSettings entry: " + std::to_string(ends.size()) + " matches (need exactly 1)");
    std::string rows = nl + options_row(language) + ",";
    t.insert(ends[0], rows);
    const char* native_script = main_menu ? "mainmenuscript" : "ingameoptionsscript";
    const std::string panel = main_menu ? "gSubPanel" : "gPanel";
    std::string go = std::string("function GoToKeyboardPage()") + nl +
        "CopyOptionSettings()" + nl +
        "gBrowser:CallFunction(\"" + native_script + "\", \"OpenInputOptions()\")" + nl + "end" + nl;
    t.insert(once(t, "function GoToGammaCorrection()", "GoToGammaCorrection"), go);

    const std::string native_back = "function GoBack()" + nl;
    const std::string routing = std::string("global gInputOptionsOpen = false") + nl +
        "function OpenInputOptions()" + nl +
        "gInputOptionsOpen = true" + nl +
        "gListSubPanelOptions:SetSelected(false)" + nl +
        panel + ":SetVisible(false)" + nl +
        "gBrowser:GetTagByName(\"panelMenu\"):SetVisible(false)" + nl +
        "gBrowser:CallFunction(\"inputscript\", \"ShowPanel(" + (mouse ? "1" : "3") + ", 0)\")" + nl +
        "end" + nl +
        "function RestoreInputOptions()" + nl +
        "gInputOptionsOpen = false" + nl +
        "gBrowser:GetTagByName(\"panelMenu\"):SetVisible(true)" + nl +
        panel + ":SetVisible(true)" + nl +
        "HideAllSettingOptions()" + nl +
        "gListSubPanelOptions:SetVisible(true)" + nl +
        "SetFocusSubMenu(gList)" + nl +
        "gListSubPanelOptions:SetSelectedIndex(3)" + nl +
        "end" + nl +
        native_back +
        "if gInputOptionsOpen then" + nl +
        "gBrowser:CallFunction(\"inputscript\", \"Back()\")" + nl +
        "return" + nl + "end" + nl;
    t.replace(once(t, native_back, "GoBack"), native_back.size(), routing);
    const size_t insertion = once(t, "<_g name=\"ButtonLegend\"", "ButtonLegend");
    long first_group = 0;
    each_tag_g(t, 0, insertion, 0, [&](size_t, size_t, long group) { first_group = group + 1; });
    const auto panels = (mouse ? offset_input_groups(input_hub_body(language), first_group) : "") +
        offset_input_groups(mouse_body, first_group + 4) +
        offset_input_groups(kb_body(language), first_group + (mouse ? 10 : 0));
    long panel_groups = 0;
    each_tag_g(panels, 0, panels.size(), 0, [&](size_t, size_t, long group) {
        panel_groups = group - first_group + 1;
    });
    t = t.substr(0, insertion) + panels + input_panel_script(language, native_script, mouse) +
        renumber(t.substr(insertion), first_group, panel_groups);
    // The native panel and list classes each own a scrollbar. Keep the
    // normal background as a texture inside the equivalent bar-free panel.
    panel_without_scroll(t, "panelMenu", "316,250");
    panel_without_scroll(t, main_menu ? "mainmenuSubpanel" : "optionsSubpanel", "638,400");
    panel_without_scroll(t, "panelControllerSettings");
    if (mouse) {
        panel_without_scroll(t, "inputPanel", "956,145");
        panel_without_scroll(t, "panelMouse", "956,235");
        disable_vertical_scroll(t, "inputList");
        disable_vertical_scroll(t, "listMouse");
    }

    // With a background child, refer to the options list by name.
    const std::string old_list = panel + ":GetItem(0)";
    const char* options_list = main_menu ? "listMainmenuSubPanelOptions" : "listSubPanelOptions";
    const std::string named_list = std::string("gBrowser:GetTagByName(\"") + options_list + "\")";
    const auto old_refs = find_all(t, old_list);
    for (auto i = old_refs.rbegin(); i != old_refs.rend(); ++i)
        t.replace(*i, old_list.size(), named_list);
    for (const char* name : { main_menu ? "listMainMenu" : "listOptionsMenu",
                              main_menu ? "listMainmenuSubPanelOptions" : "listSubPanelOptions",
                              "listAudioSettings", "listDisplaySettings", "listControlSettings" })
        disable_vertical_scroll(t, name);
    return t;
}

}  // namespace kz2mt
