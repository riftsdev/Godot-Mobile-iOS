"""Embed the existing limited iOS preview in GameView; add touch shortcuts."""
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

header = "editor/run/game_view_plugin.h"
anchor = '\tLabel *state_label = nullptr;\n'
replace(header, anchor, anchor + """
#ifdef IOS_ENABLED
	Control *ios_preview = nullptr;
	int ios_previous_screen = -1;
	void _close_ios_preview();
	void _return_from_ios_preview();
#endif
""", "Control *ios_preview = nullptr")
anchor = '\tGameView(Ref<GameViewDebugger> p_debugger, EmbeddedProcessBase *p_embedded_process, WindowWrapper *p_wrapper);\n'
replace(header, anchor, """
#ifdef IOS_ENABLED
	static bool open_ios_preview(Node *p_scene);
	static void close_ios_preview();
#endif
""" + anchor, "static bool open_ios_preview")

game = "editor/run/game_view_plugin.cpp"
anchor = '#include "scene/gui/separator.h"\n'
replace(game, anchor, anchor + """
#ifdef IOS_ENABLED
#include "scene/gui/subviewport_container.h"
#include "scene/main/viewport.h"
#endif
""", '#include "scene/gui/subviewport_container.h"')
anchor = 'void GameView::_update_ui() {\n'
replace(game, anchor, anchor + """
#ifdef IOS_ENABLED
	if (ios_preview) {
		state_label->set_text("");
		return;
	}
#endif
""", "if (ios_preview)")
anchor = 'void GameView::_play_pressed() {\n'
replace(game, anchor, """
#ifdef IOS_ENABLED
// Godot Mobile iOS: render a scriptless scene in the existing Game workspace.
bool GameView::open_ios_preview(Node *p_scene) {
	GameView *view = singleton;
	if (!view || !p_scene || EditorRunBar::get_singleton()->is_playing()) {
		return false;
	}
	EditorMainScreen *screen = EditorNode::get_singleton()->get_editor_main_screen();
	if (screen->get_selected_index() != EditorMainScreen::EDITOR_GAME) {
		view->ios_previous_screen = screen->get_selected_index();
	}
	if (view->window_wrapper->get_window_enabled()) {
		view->window_wrapper->set_window_enabled(false);
	}
	screen->select(EditorMainScreen::EDITOR_GAME);
	if (screen->get_selected_index() != EditorMainScreen::EDITOR_GAME) {
		return false;
	}
	view->_close_ios_preview();
	view->embedded_process->hide();
	view->state_label->hide();
	VBoxContainer *layout = memnew(VBoxContainer);
	view->ios_preview = layout;
	view->panel->add_child(layout);
	layout->set_anchors_and_offsets_preset(Control::PRESET_FULL_RECT);
	HBoxContainer *bar = memnew(HBoxContainer);
	layout->add_child(bar);
	Label *label = memnew(Label);
	label->set_text("Previa local - sem scripts");
	label->set_h_size_flags(Control::SIZE_EXPAND_FILL);
	bar->add_child(label);
	Button *stop = memnew(Button);
	stop->set_text("Parar");
	stop->set_custom_minimum_size(Size2(80, 32) * EDSCALE);
	bar->add_child(stop);
	stop->connect(SceneStringName(pressed), callable_mp(view, &GameView::_return_from_ios_preview));
	SubViewportContainer *container = memnew(SubViewportContainer);
	container->set_stretch(true);
	container->set_v_size_flags(Control::SIZE_EXPAND_FILL);
	layout->add_child(container);
	SubViewport *viewport = memnew(SubViewport);
	viewport->set_use_own_world_3d(true);
	viewport->set_update_mode(SubViewport::UPDATE_WHEN_VISIBLE);
	viewport->set_disable_input(true);
	container->add_child(viewport);
	viewport->add_child(p_scene);
	return true;
}

void GameView::_close_ios_preview() {
	if (!ios_preview) {
		return;
	}
	Control *old = ios_preview;
	ios_preview = nullptr;
	old->hide();
	old->queue_free();
	embedded_process->show();
	state_label->show();
	_update_ui();
}

void GameView::close_ios_preview() {
	if (singleton) {
		singleton->_close_ios_preview();
	}
}

void GameView::_return_from_ios_preview() {
	_close_ios_preview();
	EditorMainScreen *screen = EditorNode::get_singleton()->get_editor_main_screen();
	int previous = ios_previous_screen;
	ios_previous_screen = -1;
	screen->select(previous >= 0 && previous != EditorMainScreen::EDITOR_GAME ? previous : EditorMainScreen::EDITOR_3D);
}
#endif

""" + anchor, "Godot Mobile iOS: render a scriptless scene")
anchor = 'void GameViewPluginBase::make_visible(bool p_visible) {\n'
replace(game, anchor, anchor + """
#ifdef IOS_ENABLED
	if (!p_visible) {
		GameView::close_ios_preview();
	}
#endif
""", "GameView::close_ios_preview();")
# Always show the integrated tab instead of offering a floating native window.
anchor = 'bool GameViewPluginBase::_is_window_wrapper_enabled() const {\n'
replace(game, anchor, anchor + """
#ifdef IOS_ENABLED
	return false;
#endif
""", "#ifdef IOS_ENABLED\n\treturn false;\n#endif")

node = "editor/editor_node.cpp"
anchor = '#include "core/input/input.h"\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
#include "core/input/input_event.h"
#endif
""", '#include "core/input/input_event.h"')
anchor = '\tleft_l_hsplit->set_v_size_flags(Control::SIZE_EXPAND_FILL);\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: touch keyboard shortcuts, without stealing text focus.
	HBoxContainer *mobile_keys = memnew(HBoxContainer);
	main_vbox->add_child(mobile_keys);
	mobile_keys->set_alignment(BoxContainer::ALIGNMENT_CENTER);
	struct MobileKey {
		const char *label;
		Key key;
		bool control;
		bool shift;
	};
	const MobileKey shortcuts[] = {
		{ "TAB", Key::TAB, false, false },
		{ "Esc", Key::ESCAPE, false, false },
		{ "Ctrl+A", Key::A, true, false },
		{ "Ctrl+C", Key::C, true, false },
		{ "Ctrl+V", Key::V, true, false },
		{ "Ctrl+X", Key::X, true, false },
		{ "Ctrl+Z", Key::Z, true, false },
		{ "Ctrl+Y", Key::Y, true, false },
		{ "Salvar", Key::S, true, false },
	};
	for (const MobileKey &shortcut : shortcuts) {
		Button *key_button = memnew(Button);
		key_button->set_text(shortcut.label);
		key_button->set_focus_mode(Control::FOCUS_NONE);
		key_button->set_custom_minimum_size(Size2(48, 32) * EDSCALE);
		key_button->set_h_size_flags(Control::SIZE_EXPAND_FILL);
		mobile_keys->add_child(key_button);
		// Bind primitive arguments to a normal callable (no lambda capture).
		key_button->connect(SceneStringName(pressed), callable_mp(this, &EditorNode::_ios_touch_shortcut).bind(shortcut.key, shortcut.control, shortcut.shift));
	}
#endif
""", "Godot Mobile iOS: touch keyboard shortcuts")
header = "editor/editor_node.h"
anchor = '\tvoid _menu_option_confirm(int p_option, bool p_confirmed);\n'
replace(header, anchor, anchor + """
#ifdef IOS_ENABLED
	void _ios_touch_shortcut(Key p_key, bool p_control, bool p_shift);
#endif
""", "void _ios_touch_shortcut")
anchor = 'void EditorNode::_menu_option(int p_option) {\n'
replace(node, anchor, """
#ifdef IOS_ENABLED
void EditorNode::_ios_touch_shortcut(Key p_key, bool p_control, bool p_shift) {
	for (int i = 0; i < 2; ++i) {
		Ref<InputEventKey> event;
		event.instantiate();
		event->set_keycode(p_key);
		event->set_ctrl_pressed(p_control);
		event->set_shift_pressed(p_shift);
		event->set_pressed(i == 0);
		Input::get_singleton()->parse_input_event(event);
	}
}
#endif

""" + anchor, "void EditorNode::_ios_touch_shortcut")
