"""Run a saved scene at the next manual iOS launch, without spawning a process."""
from pathlib import Path
import sys

root = Path(sys.argv[1])

def edit(file, anchor, replacement, marker):
    p = root / file
    src = p.read_text(encoding="utf-8")
    if marker in src:
        print("Already patched:", file)
        return
    if src.count(anchor) != 1:
        raise SystemExit("Unexpected upstream source: " + file)
    p.write_text(src.replace(anchor, replacement, 1), encoding="utf-8")
    print("Patched:", file)

# Called after scene selection, autosave and editor build validation, but before
# the desktop debugger and subprocess machinery. No simulated Play status.
path = "editor/run/editor_run_bar.cpp"
anchor = '#include "core/config/project_settings.h"\n'
edit(path, anchor, anchor + '#include "core/io/file_access.h"\n#include "core/os/os.h"\n', '#include "core/io/file_access.h"')
anchor = '\tEditorDebuggerNode::get_singleton()->start();\n\tError error = editor_run.run(run_filename, write_movie_file, p_run_args);'
replacement = """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: queue a standalone game launch.
	const String project_path = ProjectSettings::get_singleton()->get_resource_path();
	if (project_path.is_empty() || project_path.contains("\\n") || run_filename.contains("\\n") || run_filename.is_empty()) {
		EditorNode::get_singleton()->show_accept("Nao foi possivel preparar a cena. Salve o projeto e a cena.", "OK");
		return;
	}
	if (!write_movie_file.is_empty()) {
		EditorNode::get_singleton()->show_accept("Movie Maker nao disponivel neste modo de teste iOS.", "OK");
		return;
	}
	const String request_path = OS::get_singleton()->get_user_data_dir().path_join(".godot-mobile-next-game");
	Ref<FileAccess> request = FileAccess::open(request_path, FileAccess::WRITE);
	if (request.is_null()) {
		EditorNode::get_singleton()->show_accept("Nao foi possivel salvar a solicitacao de execucao.", "OK");
		return;
	}
	request->store_string(project_path + "\\n" + run_filename);
	request->flush();
	request.unref();
	EditorNode::get_singleton()->show_accept("Cena preparada. Feche completamente o app pelo seletor do iOS e abra novamente para jogar. Depois de jogar, feche e abra novamente para voltar ao editor. Depuracao remota e argumentos extras nao estao disponiveis neste teste.", "OK");
	return;
#endif
""" + anchor
edit(path, anchor, replacement, "Godot Mobile iOS: queue a standalone game launch.")

# The previously validated launch patch creates a native one-shot editor
# request. Handle game requests first, then let the existing editor logic
# run unchanged if there is no valid game request.
path = "drivers/apple_embedded/main_utilities.mm"
anchor = '\t\tNSString *request = [documents stringByAppendingPathComponent:@".godot-mobile-next-project"];'
replacement = """
		// Godot Mobile iOS: consume a standalone game launch request.
		NSString *gameRequest = [documents stringByAppendingPathComponent:@".godot-mobile-next-game"];
		NSString *gameContents = [NSString stringWithContentsOfFile:gameRequest encoding:NSUTF8StringEncoding error:nullptr];
		if (gameContents && [fm removeItemAtPath:gameRequest error:nullptr]) {
			NSArray<NSString *> *parts = [gameContents componentsSeparatedByString:@"\\n"];
			if (parts.count == 2 && p_argc <= 59) {
				NSString *base = [[documents stringByStandardizingPath] stringByResolvingSymlinksInPath];
				NSString *project = [[parts[0] stringByStandardizingPath] stringByResolvingSymlinksInPath];
				NSString *scene = parts[1];
				NSString *conf = [project stringByAppendingPathComponent:@"project.godot"];
				if ([project hasPrefix:[base stringByAppendingString:@"/"]] && [fm fileExistsAtPath:conf] && scene.length > 0) {
					char *projectArg = strdup(project.UTF8String);
					char *sceneArg = strdup(scene.UTF8String);
					if (projectArg && sceneArg) {
						NSString *returnRequest = [documents stringByAppendingPathComponent:@".godot-mobile-next-project"];
						// Restore the editor on the following cold launch.
						if ([project writeToFile:returnRequest atomically:YES encoding:NSUTF8StringEncoding error:nullptr]) {
							int out = 0;
							for (int i = 0; i < p_argc; ++i) {
								if (strcmp(r_args[i], "--project-manager") != 0 && strcmp(r_args[i], "--editor") != 0) {
									r_args[out++] = r_args[i];
								}
							}
							r_args[out++] = (char *)"--path";
							r_args[out++] = projectArg;
							r_args[out++] = (char *)"--scene";
							r_args[out++] = sceneArg;
							r_args[out] = nullptr;
							fprintf(stderr, "Godot Mobile: starting standalone game.\\n");
							return out;
						}
					}
					free(projectArg);
					free(sceneArg);
				}
			}
		}
""" + anchor
edit(path, anchor, replacement, "Godot Mobile iOS: consume a standalone game launch request.")
