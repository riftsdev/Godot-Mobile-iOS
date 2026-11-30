"""Touch-friendly file creation and local export entry points for iOS."""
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

dock = "editor/docks/filesystem_dock.cpp"
header = "editor/docks/filesystem_dock.h"
anchor = '\tvoid _file_option(int p_option, const Vector<String> &p_selected);\n'
replace(header, anchor, anchor + """
#ifdef IOS_ENABLED
	AcceptDialog *ios_create_dialog = nullptr;
	class Label *ios_create_path = nullptr;
	void _ios_open_create_dialog();
	void _ios_create_item(int p_option);
#endif
""", "AcceptDialog *ios_create_dialog")
anchor = '#include "editor/editor_node.h"\n'
replace(dock, anchor, anchor + """
#ifdef IOS_ENABLED
#include "scene/gui/dialogs.h"
#include "scene/gui/grid_container.h"
extern "C" void godot_mobile_ios_import_assets(const char *p_project);
#endif
""", "extern \"C\" void godot_mobile_ios_import_assets")
anchor = 'void FileSystemDock::_file_option(int p_option, const Vector<String> &p_selected) {\n'
replace(dock, anchor, """
#ifdef IOS_ENABLED
void FileSystemDock::_ios_open_create_dialog() {
	if (current_path == "Favorites" || !current_path.begins_with("res://")) {
		EditorNode::get_singleton()->show_accept("Selecione uma pasta do projeto em Arquivos.", "Criar arquivo");
		return;
	}
	String directory = current_path.ends_with("/") ? current_path : current_path.get_base_dir();
	ios_create_path->set_text("Destino: " + directory);
	ios_create_dialog->popup_centered(Size2i(400, 280) * EDSCALE);
}

void FileSystemDock::_ios_create_item(int p_option) {
	ios_create_dialog->hide();
	if (p_option == -1) {
		godot_mobile_ios_import_assets(ProjectSettings::get_singleton()->get_resource_path().utf8().get_data());
		return;
	}
	_file_option(p_option, Vector<String>());
}
#endif

""" + anchor, "void FileSystemDock::_ios_open_create_dialog()")
anchor = '\ttop_vbc->add_child(toolbar_hbc);\n'
replace(dock, anchor, anchor + """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: create resources with large touch targets.
	Button *create = memnew(Button);
	create->set_text("+ Criar / importar");
	create->set_custom_minimum_size(Size2(0, 32) * EDSCALE);
	top_vbc->add_child(create);
	create->connect(SceneStringName(pressed), callable_mp(this, &FileSystemDock::_ios_open_create_dialog));

	ios_create_dialog = memnew(AcceptDialog);
	ios_create_dialog->set_title("Novo arquivo");
	ios_create_dialog->set_ok_button_text("Fechar");
	add_child(ios_create_dialog);
	VBoxContainer *create_layout = memnew(VBoxContainer);
	ios_create_dialog->add_child(create_layout);
	ios_create_path = memnew(Label);
	ios_create_path->set_autowrap_mode(TextServer::AUTOWRAP_WORD_SMART);
	create_layout->add_child(ios_create_path);
	GridContainer *grid = memnew(GridContainer);
	grid->set_columns(2);
	create_layout->add_child(grid);
	const char *labels[] = { "Pasta", "Cena 2D / 3D", "Script GDScript", "Recurso", "Arquivo de texto", "Importar do iOS" };
	const int actions[] = { FILE_MENU_NEW_FOLDER, FILE_MENU_NEW_SCENE, FILE_MENU_NEW_SCRIPT, FILE_MENU_NEW_RESOURCE, FILE_MENU_NEW_TEXTFILE, -1 };
	for (int i = 0; i < 6; ++i) {
		Button *item = memnew(Button);
		item->set_text(labels[i]);
		item->set_custom_minimum_size(Size2(150, 46) * EDSCALE);
		item->set_h_size_flags(Control::SIZE_EXPAND_FILL);
		grid->add_child(item);
		item->connect(SceneStringName(pressed), callable_mp(this, &FileSystemDock::_ios_create_item).bind(actions[i]));
	}
#endif
""", "Godot Mobile iOS: create resources with large touch targets")

# Export centre uses the original Godot export and ZIP packer, not mock binaries.
node = "editor/editor_node.cpp"
header = "editor/editor_node.h"
anchor = '\t\tPROJECT_IOS_INSTANT_PREVIEW,\n'
replace(header, anchor, anchor + '\t\tPROJECT_IOS_EXPORT_CENTER,\n', "PROJECT_IOS_EXPORT_CENTER")
anchor = '\tvoid _ios_touch_shortcut(Key p_key, bool p_control, bool p_shift);\n'
replace(header, anchor, anchor + """
	AcceptDialog *ios_export_center = nullptr;
	void _ios_export_action(int p_option);
""", "AcceptDialog *ios_export_center")
anchor = '\tproject_menu->add_item("Previa instantanea (experimental)...", PROJECT_IOS_INSTANT_PREVIEW);\n'
replace(node, anchor, anchor + '\tproject_menu->add_item("Central de exportacao mobile...", PROJECT_IOS_EXPORT_CENTER);\n', "Central de exportacao mobile...")
anchor = 'void EditorNode::_menu_option_confirm(int p_option, bool p_confirmed) {\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
	if (p_option == PROJECT_IOS_EXPORT_CENTER) {
		if (!ios_export_center) {
			ios_export_center = memnew(AcceptDialog);
			ios_export_center->set_title("Exportar projeto");
			ios_export_center->set_ok_button_text("Fechar");
			gui_base->add_child(ios_export_center);
			VBoxContainer *content = memnew(VBoxContainer);
			ios_export_center->add_child(content);
			Label *hint = memnew(Label);
			hint->set_text("ZIP editavel: copie seu projeto para outro dispositivo.\\nPCK / ZIP de recursos: use um preset no exportador Godot.\\nAPK, EXE e IPA independentes dependem dos templates e ferramentas da plataforma; nao estao validados neste port.");
			hint->set_autowrap_mode(TextServer::AUTOWRAP_WORD_SMART);
			content->add_child(hint);
			Button *zip = memnew(Button);
			zip->set_text("ZIP editavel - projeto completo");
			zip->set_custom_minimum_size(Size2(0, 46) * EDSCALE);
			content->add_child(zip);
			zip->connect(SceneStringName(pressed), callable_mp(this, &EditorNode::_ios_export_action).bind(int(PROJECT_PACK_AS_ZIP)));
			Button *pack = memnew(Button);
			pack->set_text("PCK / ZIP - exportador Godot");
			pack->set_custom_minimum_size(Size2(0, 46) * EDSCALE);
			content->add_child(pack);
			pack->connect(SceneStringName(pressed), callable_mp(this, &EditorNode::_ios_export_action).bind(int(PROJECT_EXPORT)));
		}
		ios_export_center->popup_centered(Size2i(440, 260) * EDSCALE);
		return;
	}
#endif
""", "if (p_option == PROJECT_IOS_EXPORT_CENTER)")
anchor = 'void EditorNode::_menu_option(int p_option) {\n'
replace(node, anchor, """
#ifdef IOS_ENABLED
void EditorNode::_ios_export_action(int p_option) {
	ios_export_center->hide();
	for (int i = 0; i < editor_data.get_edited_scene_count(); ++i) {
		if (_is_scene_unsaved(i)) {
			show_accept("Salve todas as cenas antes de exportar.", "Exportar projeto");
			return;
		}
	}
	_menu_option(p_option);
}
#endif

""" + anchor, "void EditorNode::_ios_export_action")
# Keep the ZIP output outside the project tree to avoid archiving itself.
anchor = '\t\t\tfile_pack_zip->set_current_path(base_path);\n'
replace(node, anchor, """
#ifdef IOS_ENABLED
			const String export_path = OS::get_singleton()->get_user_data_dir().path_join("Exports");
			if (DirAccess::make_dir_recursive_absolute(export_path) == OK) {
				file_pack_zip->set_current_dir(export_path);
			} else {
				file_pack_zip->set_current_path(base_path);
			}
#else
""" + anchor + '#endif\n', 'const String export_path = OS::get_singleton()->get_user_data_dir().path_join("Exports")')

# Also prevent manually selecting an output inside the source folder.
anchor = '\t\t\tProjectZIPPacker::pack_project_zip(p_file);\n'
replace(node, anchor, """
#ifdef IOS_ENABLED
			const String project_root = ProjectSettings::get_singleton()->get_resource_path().simplify_path().trim_suffix("/");
			const String zip_path = ProjectSettings::get_singleton()->globalize_path(p_file).simplify_path();
			if (zip_path.begins_with(project_root + "/")) {
				show_accept("Escolha uma pasta fora do projeto, por exemplo Documents/Exports.", "Exportar projeto");
				return;
			}
#endif
""" + anchor, "Escolha uma pasta fora do projeto")
