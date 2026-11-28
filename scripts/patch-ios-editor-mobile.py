"""iOS editor-only UI and rendering improvements for Godot Mobile 0.2."""
from pathlib import Path
import sys
root = Path(sys.argv[1])

def replace(file, anchor, result, marker):
    p = root / file
    src = p.read_text(encoding="utf-8")
    if marker in src:
        print("Already patched:", marker)
        return
    if src.count(anchor) != 1:
        raise SystemExit("Unexpected upstream source: " + file + " / " + marker)
    p.write_text(src.replace(anchor, result, 1), encoding="utf-8")
    print("Patched:", file, marker)

settings = "editor/settings/editor_settings.cpp"
anchor = 'float EditorSettings::get_auto_display_scale() {\n'
replace(settings, anchor, anchor + """#ifdef IOS_ENABLED
	// Godot Mobile iOS: readable automatic scale without forcing manual settings.
	return 1.5f;
#endif
""", "Godot Mobile iOS: readable automatic scale")

anchor = '\tEDITOR_SETTING_BASIC(Variant::INT, PROPERTY_HINT_ENUM, "interface/touchscreen/touch_actions_panel", 1, touch_actions_panel_hints)\n'
replace(settings, anchor, anchor + """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: editor-only preview quality.
	EDITOR_SETTING_USAGE(Variant::INT, PROPERTY_HINT_ENUM, "editors/3d/mobile_preview_quality", 1, "Performance (65%),Balanced (80%),Project Settings", PROPERTY_USAGE_DEFAULT | PROPERTY_USAGE_RESTART_IF_CHANGED | PROPERTY_USAGE_EDITOR_BASIC_SETTING)
#endif
""", "Godot Mobile iOS: editor-only preview quality")

viewport = "editor/scene/3d/node_3d_editor_plugin.cpp"
anchor = '\tviewport->set_anisotropic_filtering_level(anisotropic_filtering_level);\n'
replace(viewport, anchor, anchor + """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: reduce only the editor's 3D preview GPU workload.
	const int mobile_quality = EDITOR_GET("editors/3d/mobile_preview_quality");
	if (mobile_quality == 0 || mobile_quality == 1) {
		viewport->set_msaa_3d(Viewport::MSAA_DISABLED);
		viewport->set_screen_space_aa(Viewport::SCREEN_SPACE_AA_DISABLED);
		viewport->set_use_taa(false);
		if (OS::get_singleton()->get_current_rendering_method() != "gl_compatibility") {
			viewport->set_scaling_3d_mode(Viewport::SCALING_3D_MODE_BILINEAR);
			const float preview_scale = mobile_quality == 0 ? 0.65f : 0.8f;
			viewport->set_scaling_3d_scale(MIN(scaling_3d_scale, preview_scale));
		}
	}
#endif
""", "Godot Mobile iOS: reduce only the editor")
anchor = '\t\t\tProjectSettings::get_singleton()->connect("settings_changed", callable_mp(this, &Node3DEditorViewport::_project_settings_changed));\n'
replace(viewport, anchor, anchor + """#ifdef IOS_ENABLED
			// Godot Mobile iOS: initialize the preview settings after construction.
			callable_mp(this, &Node3DEditorViewport::_project_settings_changed).call_deferred();
#endif
""", "Godot Mobile iOS: initialize the preview settings")

node = "editor/editor_node.cpp"
anchor = '\tdistraction_free->set_tooltip_text(TTRC("Toggle distraction-free mode."));\n'
replace(node, anchor, anchor + """#ifdef IOS_ENABLED
	// Godot Mobile iOS: make the existing dock visibility button easier to tap.
	distraction_free->set_text("Painéis");
	distraction_free->set_tooltip_text("Mostrar ou ocultar os paineis laterais");
	distraction_free->set_custom_minimum_size(Size2(80, 32) * EDSCALE);
#endif
""", "Godot Mobile iOS: make the existing dock")
