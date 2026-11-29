"""Optional, same-process, scriptless scene preview; keep the real Play fallback."""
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

node = "editor/editor_node.cpp"
header = "editor/editor_node.h"
anchor = '\t\tPROJECT_IOS_IMPORT_ASSETS,\n'
replace(header, anchor, anchor + '\t\tPROJECT_IOS_INSTANT_PREVIEW,\n', "PROJECT_IOS_INSTANT_PREVIEW")
anchor = '#include "scene/gui/color_picker.h"\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
#include "scene/gui/box_container.h"
#include "scene/gui/button.h"
#include "scene/gui/label.h"
#include "scene/gui/subviewport_container.h"
#include "scene/main/canvas_layer.h"
#include "scene/main/viewport.h"
#endif
""", '#include "scene/gui/subviewport_container.h"')
anchor = '\tproject_menu->add_item("Importar arquivos do iOS...", PROJECT_IOS_IMPORT_ASSETS);\n'
replace(node, anchor, anchor + '\tproject_menu->add_item("Previa instantanea (experimental)...", PROJECT_IOS_INSTANT_PREVIEW);\n', "Previa instantanea (experimental)...")
anchor = 'void EditorNode::_menu_option_confirm(int p_option, bool p_confirmed) {\n'
replacement = anchor + """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: optional isolated viewport preview, not the full runtime.
	if (p_option == PROJECT_IOS_INSTANT_PREVIEW) {
		if (get_node_or_null(NodePath("GodotMobileInstantPreview"))) {
			return;
		}
		if (Engine::get_singleton()->is_recovery_mode_hint()) {
			show_accept("Previa indisponivel no modo de recuperacao.", "Godot Mobile");
			return;
		}
		Node *edited = get_tree()->get_edited_scene_root();
		if (!edited || edited->get_scene_file_path().is_empty() || _is_scene_unsaved(editor_data.get_edited_scene())) {
			show_accept("Salve a cena atual antes de abrir a previa.", "Godot Mobile");
			return;
		}
		Ref<PackedScene> packed = ResourceLoader::load(edited->get_scene_file_path(), "PackedScene", ResourceFormatLoader::CACHE_MODE_IGNORE_DEEP);
		if (packed.is_null() || !packed->can_instantiate()) {
			show_accept("Nao foi possivel carregar a cena salva.", "Godot Mobile");
			return;
		}

		// Do not turn editor_hint off or enable global scripting. Reject attached
		// scripts, unresolved scene placeholders and oversized/recursive scenes.
		int nodes_checked = 0;
		auto is_simple_scene = [&](auto &&self, const Ref<SceneState> &state, int depth) -> bool {
			if (state.is_null() || depth > 32) {
				return false;
			}
			Ref<SceneState> base = state->get_base_scene_state();
			if (base.is_valid() && !self(self, base, depth + 1)) {
				return false;
			}
			for (int i = 0; i < state->get_node_count(); i++) {
				if (++nodes_checked > 2000 || state->is_node_instance_placeholder(i)) {
					return false;
				}
				for (int j = 0; j < state->get_node_property_count(i); j++) {
					if (state->get_node_property_name(i, j) == SNAME("script") &&
							state->get_node_property_value(i, j).get_type() != Variant::NIL) {
						return false;
					}
				}
				Ref<PackedScene> child = state->get_node_instance(i);
				if (child.is_valid() && !self(self, child->get_state(), depth + 1)) {
					return false;
				}
			}
			return true;
		};
		if (!is_simple_scene(is_simple_scene, packed->get_state(), 0)) {
			show_accept("Esta previa experimental aceita apenas cenas simples sem scripts. Para testar o jogo completo, utilize o Play normal.", "Godot Mobile");
			return;
		}
		Node *instance = packed->instantiate();
		if (!instance) {
			show_accept("Nao foi possivel instanciar a cena.", "Godot Mobile");
			return;
		}
		auto has_script = [&](auto &&self, Node *n) -> bool {
			if (n->get_script().get_type() != Variant::NIL) {
				return true;
			}
			for (int i = 0; i < n->get_child_count(); ++i) {
				if (self(self, n->get_child(i))) {
					return true;
				}
			}
			return false;
		};
		if (has_script(has_script, instance)) {
			memdelete(instance);
			show_accept("Cena com scripts detectada. Use o Play normal.", "Godot Mobile");
			return;
		}
		CanvasLayer *overlay = memnew(CanvasLayer);
		overlay->set_name("GodotMobileInstantPreview");
		overlay->set_layer(100);
		Panel *panel = memnew(Panel);
		overlay->add_child(panel);
		panel->set_mouse_filter(Control::MOUSE_FILTER_STOP);
		VBoxContainer *layout = memnew(VBoxContainer);
		panel->add_child(layout);
		HBoxContainer *bar = memnew(HBoxContainer);
		layout->add_child(bar);
		Label *label = memnew(Label);
		label->set_text("PREVIA EXPERIMENTAL");
		label->set_h_size_flags(Control::SIZE_EXPAND_FILL);
		bar->add_child(label);
		Button *stop = memnew(Button);
		stop->set_text("Voltar ao editor");
		stop->set_custom_minimum_size(Size2(140, 42) * EDSCALE);
		bar->add_child(stop);
		stop->connect(SceneStringName(pressed), callable_mp(static_cast<Node *>(overlay), &Node::queue_free));
		SubViewportContainer *container = memnew(SubViewportContainer);
		container->set_stretch(true);
		container->set_v_size_flags(Control::SIZE_EXPAND_FILL);
		layout->add_child(container);
		SubViewport *viewport = memnew(SubViewport);
		viewport->set_use_own_world_3d(true);
		viewport->set_update_mode(SubViewport::UPDATE_ALWAYS);
		// Do not forward play inputs to this restricted preview.
		viewport->set_disable_input(true);
		container->add_child(viewport);
		viewport->add_child(instance);
		add_child(overlay);
		panel->set_anchors_and_offsets_preset(Control::PRESET_FULL_RECT);
		layout->set_anchors_and_offsets_preset(Control::PRESET_FULL_RECT, Control::PRESET_MODE_MINSIZE, 8);
		stop->grab_focus();
		return;
	}
#endif
"""
replace(node, anchor, replacement, "Godot Mobile iOS: optional isolated viewport preview")
