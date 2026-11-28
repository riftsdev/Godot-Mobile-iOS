"""Default iOS editor projects to its writable Documents/Projects folder."""
import sys
from pathlib import Path
root = Path(sys.argv[1])

def replace_once(path, before, after, marker):
    source = path.read_text(encoding="utf-8")
    if marker in source:
        print("Already patched:", path.name)
        return
    if source.count(before) != 1:
        raise SystemExit("Unexpected upstream source: " + str(path))
    path.write_text(source.replace(before, after, 1), encoding="utf-8")
    print("Patched:", path.name)

# The AppleEmbedded implementation of get_user_data_dir returns NSDocumentDirectory.
settings = root / "editor/settings/editor_settings.cpp"
before = '\tconst String fs_dir_default_project_path = OS::get_singleton()->has_environment("HOME") ? OS::get_singleton()->get_environment("HOME") : OS::get_singleton()->get_system_dir(OS::SYSTEM_DIR_DOCUMENTS);'
after = """#ifdef IOS_ENABLED
	// Godot Mobile iOS: writable default project directory.
	const String fs_dir_default_project_path = OS::get_singleton()->get_user_data_dir().path_join("Projects");
#else
""" + before + """
#endif"""
replace_once(settings, before, after, "Godot Mobile iOS: writable default project directory.")

# Existing installs can retain their previous default path. In the new/import
# dialog, recover from an old path outside Documents without resetting other settings.
dialog = root / "editor/project_manager/project_dialog.cpp"
before = '\t\t\tfav_dir = fav_dir.simplify_path();'
after = before + """
#ifdef IOS_ENABLED
			// Godot Mobile iOS: migrate legacy home-directory default.
			const String documents = OS::get_singleton()->get_user_data_dir().simplify_path();
			if (!documents.is_empty() && (fav_dir == documents || !fav_dir.begins_with(documents + "/") || !DirAccess::dir_exists_absolute(fav_dir))) {
				const String projects = documents.path_join("Projects");
				Ref<DirAccess> writable = DirAccess::create(DirAccess::ACCESS_FILESYSTEM);
				const Error mkdir_error = writable->make_dir_recursive(projects);
				if (mkdir_error == OK || writable->dir_exists(projects)) {
					fav_dir = projects;
				} else {
					fav_dir = documents;
				}
			}
#endif"""
replace_once(dialog, before, after, "Godot Mobile iOS: migrate legacy home-directory default.")
