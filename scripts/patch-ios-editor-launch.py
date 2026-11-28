"""Experimental one-shot editor launch on the next manual iOS app restart."""
from pathlib import Path
import sys

root = Path(sys.argv[1])

def replace_once(file, old, new, marker):
    p = root / file
    source = p.read_text(encoding="utf-8")
    if marker in source:
        print("Already patched:", file)
        return
    if source.count(old) != 1:
        raise SystemExit("Unexpected upstream source: " + file)
    p.write_text(source.replace(old, new, 1), encoding="utf-8")
    print("Patched:", file)

# The project manager normally spawns another editor process. On iOS,
# queue a single project for the next launch instead.
old = '\t\tprint_line("Editing project: " + path);\n'
new = old + """
#ifdef IOS_ENABLED
		// Godot Mobile iOS: one-shot editor launch request.
		const String request_path = OS::get_singleton()->get_user_data_dir().path_join(".godot-mobile-next-project");
		Ref<FileAccess> request = FileAccess::open(request_path, FileAccess::WRITE);
		if (request.is_null()) {
			loading_label->hide();
			_show_error("Could not save the iOS editor launch request.");
			return;
		}
		request->store_string(path);
		request->flush();
		request.unref();
		loading_label->hide();
		error_dialog->set_title("Godot Mobile");
		error_dialog->set_text("Projeto selecionado. Feche completamente o aplicativo pelo seletor de apps do iOS e abra novamente para iniciar o editor. O projeto sera aberto uma vez; na proxima abertura volta ao gerenciador.");
		error_dialog->popup_centered();
		return;
#endif
"""
replace_once("editor/project_manager/project_manager.cpp", old, new,
             "Godot Mobile iOS: one-shot editor launch request.")

# Use the actual native Documents directory, not a hard-coded sandbox UUID.
# Validate and consume the request before setup, so a failed editor startup
# does not trap the user in a crash loop.
old = '\tp_argc = add_cmdline(p_argc, r_args);\n\treturn p_argc;'
new = """
	p_argc = add_cmdline(p_argc, r_args);
#if defined(IOS_ENABLED) && defined(TOOLS_ENABLED)
	// Godot Mobile iOS: consume the one-shot launch request.
	NSArray<NSString *> *dirs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES);
	NSString *documents = dirs.firstObject;
	if (documents) {
		NSFileManager *fm = [NSFileManager defaultManager];
		NSString *request = [documents stringByAppendingPathComponent:@".godot-mobile-next-project"];
		NSString *selected = [NSString stringWithContentsOfFile:request encoding:NSUTF8StringEncoding error:nil];
		if (selected.length > 0 && [fm removeItemAtPath:request error:nil]) {
			NSString *base = [[documents stringByStandardizingPath] stringByResolvingSymlinksInPath];
			NSString *path = [[selected stringByStandardizingPath] stringByResolvingSymlinksInPath];
			NSString *prefix = [base stringByAppendingString:@"/"];
			NSString *conf = [path stringByAppendingPathComponent:@"project.godot"];
			if ([path hasPrefix:prefix] && [fm fileExistsAtPath:conf] && p_argc <= 60) {
				char *project_path = strdup(path.UTF8String);
				if (project_path) {
					int out = 0;
					for (int i = 0; i < p_argc; ++i) {
						if (strcmp(r_args[i], "--project-manager") != 0) {
							r_args[out++] = r_args[i];
						}
					}
					r_args[out++] = (char *)"--path";
					r_args[out++] = project_path;
					r_args[out++] = (char *)"--editor";
					r_args[out] = nullptr;
					p_argc = out;
					fprintf(stderr, "Godot Mobile: starting selected project in editor.\\n");
				}
			}
		}
	}
#endif
	return p_argc;"""
# Objective-C++ NSError** must use nullptr rather than nil.
new = new.replace("error:nil", "error:nullptr")
replace_once("drivers/apple_embedded/main_utilities.mm", old, new,
             "Godot Mobile iOS: consume the one-shot launch request.")
