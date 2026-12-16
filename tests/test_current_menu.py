"""Regression cases from the stable and development OptiScaler user interfaces."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from loclib import find_candidates, key_for_source, printf_tokens, iter_source_files
from localize_source import instrument_file, patch_dynamic_helpers


class CurrentMenuTests(unittest.TestCase):
    rules = json.loads((ROOT/'Localization/scanner-rules.json').read_text())
    menu = 'OptiScaler/menu/menu_common.cpp'

    def transform(self, source, rel=menu):
        found = find_candidates(source, rel, self.rules)
        for a,b in zip(found,found[1:]):
            if a.rewrite and b.rewrite:
                self.assertLessEqual(a.end, b.start, (a,b))
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/'source.cpp'
            p.write_text(source)
            instrument_file(p, rel, self.rules, {c.source:key_for_source(c.source) for c in found})
            if rel==self.menu:
                patch_dynamic_helpers(p)
            return {c.source for c in found}, p.read_text()

    def test_helpers_values_and_nested_format(self):
        found, generated = self.transform('''
auto num = 1'000;
RenderRRUpscalerCombo(api, nullptr, "Ray Reconstruction##RROfferCombo");
RenderFGModeSlider(ctx, "Frame Gen###xefgMode", 3, nullptr, "Upper limit");
ShowTooltip(nvngxInput ? "Apply to all" : "Apply now");
ImGui::Button(custom ? "Reset Rows & Spacing" : "Reset Spacing");
ImGui::SliderFloat("Size", &size, 0, 1, enabled ? "%.1f%% of screen" : "Default");
ImGui::TextColored(StatusWarn(), ok ? "Success" : "Failure");
const auto closeLabel = "Close";
option.tooltip = disabled ? "Requires a GPU" : "";
opts[i].set_disabled(true, std::format("Unsupported version {}.{}", a, b));
tip += std::format("Copy: {} images", count);
ImGui::PushID("Do not translate this");
''')
        self.assertEqual(found, {"Ray Reconstruction##RROfferCombo","Frame Gen###xefgMode","Upper limit",
            "Apply to all","Apply now","Reset Rows & Spacing","Reset Spacing","Size","%.1f%% of screen",
            "Default","Success","Failure","Close","Requires a GPU","Unsupported version {}.{}","Copy: {} images"})
        self.assertEqual(generated.count("OptiScalerCN::Loc::F("), 2)
        self.assertNotIn("std::format(OptiScalerCN", generated)
        self.assertIn('ImGui::PushID("Do not translate this")', generated)

    def test_runtime_tables_and_composed_tooltips(self):
        found, generated = self.transform('''
static constexpr std::pair<const char*, ImVec4> presets[] = { { "Blue", {1,2,3,4} } };
ShowTooltip(name);
constexpr auto fsr3DebugViewTooltip = "Top left: " "Motion";
ShowTooltip(fsr3DebugViewTooltip);
const char* label = pluginTab ? pluginTabs[i - builtinTabCount].name.c_str()
                    : tabs[i].displayLabel != nullptr ? tabs[i].displayLabel(ctx)
                    : tabs[i].label;
drawList->AddText(pos, ImGui::GetColorU32(ImGuiCol_Text), label);
if (strcmp(tabs[i].label, requestedMenuTab) == 0) selectedMenuTab = i;
opt.set_disabled(true, opt.tooltip + "\\n\\n" + disabledReason);
std::string ratioOverride = "Off";
pair("Ratio override", ratioOverride, ratioOverride == "Off");
''')
        self.assertTrue({"Top left: Motion","Blue","Ratio override"} <= found)
        self.assertIn('constexpr auto fsr3DebugViewTooltip = "Top left: "',generated)
        self.assertIn('ShowTooltip(OptiScalerCN::Loc::TL(fsr3DebugViewTooltip).c_str())',generated)
        self.assertIn('ShowTooltip(OptiScalerCN::Loc::TL(name).c_str())',generated)
        self.assertIn('OptiScalerCN::Loc::TL(label).c_str()',generated)
        self.assertIn('OptiScalerCN::Loc::TL(opt.tooltip) +',generated)
        self.assertIn('OptiScalerCN::Loc::TL(ratioOverride)',generated)
        self.assertIn('ratioOverride == "Off"',generated)
        self.assertIn('strcmp(tabs[i].label, requestedMenuTab)',generated)

    def test_immutable_vulkan_modes_and_delayed_reasons(self):
        source='static constexpr PresentModeEntry PresentModes[] = { { VK_PRESENT_MODE_FIFO_KHR, "FIFO (V-Sync On)" } };'
        found, generated=self.transform(source,'OptiScaler/hooks/Vulkan_Hooks.h')
        self.assertEqual(found, {"FIFO (V-Sync On)"})
        self.assertEqual(source,generated)
        source='const char* InputCommon::output_unavailable(Mode m) { return m ? "Missing feature" : nullptr; }'
        found, generated=self.transform(source,'OptiScaler/low_latency/input/input_common.cpp')
        self.assertEqual(found, {"Missing feature"})
        self.assertEqual(source, generated)

    def test_nonformat_percent_in_tooltip(self):
        self.assertEqual(printf_tokens("Close to 100% is what you want"), [])
        self.assertEqual(printf_tokens("Progress: %.1f%% (x %d)"), ["%.1f","%%","%d"])

    def test_native_dialog_preserves_wide_string_api_and_only_translates_caption_and_body(self):
        source = r'''MessageBoxW(NULL,
                           L"No support\n" "Please restart", L"No DLSSG Support", MB_ICONWARNING | MB_OK);
LOG_WARN(L"Keep diagnostics in English");'''
        found, output = self.transform(source, 'OptiScaler/proxies/Streamline_Proxy.h')
        self.assertEqual(found, {"No support\nPlease restart", "No DLSSG Support"})
        self.assertEqual(output.count('string_to_wstring(OptiScalerCN::Loc::T('), 2)
        self.assertIn(r'"No support\nPlease restart")).c_str()', output)
        self.assertIn('MB_ICONWARNING | MB_OK', output)
        self.assertIn('LOG_WARN(L"Keep diagnostics in English");', output)

    def test_only_the_four_fallback_titles_are_in_scope_in_imgui_notify(self):
        header = 'OptiScaler/include/imgui/ImGuiNotify.hpp'
        source = '''
inline const char* getDefaultTitle() {
    switch (type) {
        case Ok: return "Success";
        case Warn: return "Warning";
        case Failure: return "Error";
        case Note: return "Info";
    }
    return title;
}
void Demo() { ImGui::Text("Not an OptiScaler caption"); }
'''
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / header
            p.parent.mkdir(parents=True)
            p.write_text(source)
            (p.parent/'imgui_demo.cpp').write_text(source)
            self.assertEqual(list(iter_source_files(Path(temp),self.rules)),[p])
        found, output = self.transform(source, header)
        self.assertEqual(found, {"Success","Warning","Error","Info"})
        self.assertEqual(output.count("OptiScalerCN::Loc::T("),4)
        self.assertIn('ImGui::Text("Not an OptiScaler caption")', output)

    def test_selected_anisotropy_and_status_value_are_localized_not_compared_ids(self):
        found, generated = self.transform('''
auto selectedAF =
   config->AnisotropyOverride.has_value() ? std::to_string(config->AnisotropyOverride.value()) : "Auto";
pair("Mipmap bias", isActive ? StrFmt("%.3f", value) : "Off", !isActive);
pair("Anisotropy", enabled ? std::to_string(value) : "Auto", !enabled);
pair("Ratio override", ratioOverride, ratioOverride == "Off");
''')
        self.assertTrue({"Off","Auto","%.3f"} <= found)
        self.assertEqual(generated.count('", "Auto")'),2)
        self.assertEqual(generated.count('", "Off")'),1)
        self.assertIn('ratioOverride == "Off"', generated)

    def test_fsr_fg_provider_default_is_localized_in_both_preview_and_list(self):
        _, generated = self.transform('''
const auto provider = config->FSRFGProvider.value_or("");
if (ImGui::BeginCombo("FSR FG Provider", provider.empty() ? "Default" : provider.c_str()))
    ImGui::Selectable("Default", provider.empty());
if (provider == "Default") config->FSRFGProvider.reset();
''')
        translated = 'OptiScalerCN::Loc::T("' + key_for_source('Default') + '", "Default")'
        self.assertIn('provider.empty() ? ' + translated + ' : provider.c_str()', generated)
        self.assertIn('ImGui::Selectable(' + translated + ', provider.empty())', generated)
        self.assertIn('provider == "Default"', generated)
        self.assertIn('config->FSRFGProvider.value_or("")', generated)

    def test_invalid_low_latency_status_label_has_localized_fallback(self):
        found, generated = self.transform('''
template <typename T> std::string GetMenuOptionLabel(T targetValue) {
    if (targetValue) return "Auto";
    return "Unknown";
}
std::string InternalStatus() { return "Unknown"; }
''')
        self.assertEqual(found, {"Auto", "Unknown"})
        translated = 'OptiScalerCN::Loc::T("' + key_for_source('Unknown') + '", "Unknown")'
        self.assertIn('return ' + translated + ';', generated)
        self.assertIn('std::string InternalStatus() { return "Unknown"; }', generated)
