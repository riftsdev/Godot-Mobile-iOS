"""Native iOS asset picker and safe manual editor restart."""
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

# Reuse the existing editor menu architecture.
node = "editor/editor_node.cpp"
header = "editor/editor_node.h"
anchor = '\t\tPROJECT_PACK_AS_ZIP,\n'
replace(header, anchor, anchor + '#ifdef IOS_ENABLED\n\t\tPROJECT_IOS_IMPORT_ASSETS,\n#endif\n', "PROJECT_IOS_IMPORT_ASSETS")
anchor = '#include "editor_node.h"\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
extern "C" void godot_mobile_ios_import_assets(const char *p_project);
#endif
""", "extern \"C\" void godot_mobile_ios_import_assets")
anchor = '\tproject_menu->add_item(TTRC("Pack Project as ZIP..."), PROJECT_PACK_AS_ZIP);\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
	project_menu->add_item("Importar arquivos do iOS...", PROJECT_IOS_IMPORT_ASSETS);
#endif
""", "Importar arquivos do iOS...")
anchor = 'void EditorNode::_menu_option_confirm(int p_option, bool p_confirmed) {\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
	if (p_option == PROJECT_IOS_IMPORT_ASSETS) {
		godot_mobile_ios_import_assets(ProjectSettings::get_singleton()->get_resource_path().utf8().get_data());
		return;
	}
#endif
""", "if (p_option == PROJECT_IOS_IMPORT_ASSETS)")
# Do not use OS::set_restart_on_exit on iOS. Existing confirmation/save
# flows call this method only after handling unsaved changes.
anchor = 'void EditorNode::_restart_editor(bool p_goto_project_manager) {\n'
replace(node, anchor, anchor + """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: manual reload without spawning a process.
	const String documents = OS::get_singleton()->get_user_data_dir();
	const String request_path = documents.path_join(".godot-mobile-next-project");
	const String game_path = documents.path_join(".godot-mobile-next-game");
	if (FileAccess::exists(game_path) && DirAccess::remove_absolute(game_path) != OK) {
		show_accept("Nao foi possivel cancelar o teste pendente.", "Godot Mobile");
		return;
	}
	if (p_goto_project_manager) {
		if (FileAccess::exists(request_path) && DirAccess::remove_absolute(request_path) != OK) {
			show_accept("Nao foi possivel cancelar a abertura pendente.", "Godot Mobile");
			return;
		}
	} else {
		Ref<FileAccess> request = FileAccess::open(request_path, FileAccess::WRITE);
		if (request.is_null()) {
			show_accept("Nao foi possivel preparar a reabertura do projeto.", "Godot Mobile");
			return;
		}
		request->store_string(ProjectSettings::get_singleton()->get_resource_path());
		request->flush();
		request.unref();
	}
	_save_editor_layout();
	EditorSettings::save();
	show_accept(p_goto_project_manager ? "Feche completamente o aplicativo e abra novamente para voltar aos projetos." : "Feche completamente o aplicativo e abra novamente para recarregar este projeto.", "Godot Mobile");
	return;
#endif
""", "Godot Mobile iOS: manual reload without spawning")

manager = "editor/project_manager/project_manager.cpp"
anchor = 'void ProjectManager::_restart_confirmed() {\n'
replace(manager, anchor, anchor + """
#ifdef IOS_ENABLED
	// Godot Mobile iOS: apply settings on next manual launch.
	EditorSettings::save();
	error_dialog->set_title("Godot Mobile");
	error_dialog->set_text("Configuracoes salvas. Feche completamente o aplicativo e abra novamente.");
	error_dialog->popup_centered();
	return;
#endif
""", "Godot Mobile iOS: apply settings on next manual launch")

# Native document picker: explicit selection, copy-only, no broad filesystem
# permissions. Each import gets a distinct folder to avoid overwriting assets.
native = "drivers/apple_embedded/main_utilities.mm"
anchor = '#import <UIKit/UIKit.h>\n'
replace(native, anchor, anchor + """
#if defined(IOS_ENABLED) && defined(TOOLS_ENABLED)
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#include "editor/file_system/editor_file_system.h"

// Godot Mobile iOS: native document picker bridge.
static UIViewController *gdt_mobile_presenter() {
	UIWindow *window = [UIApplication sharedApplication].delegate.window;
	UIViewController *vc = window.rootViewController;
	while (vc.presentedViewController && !vc.presentedViewController.isBeingDismissed) {
		vc = vc.presentedViewController;
	}
	return vc;
}

static void gdt_mobile_notice(NSString *message) {
	dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(0.5 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
		UIViewController *vc = gdt_mobile_presenter();
		if (!vc || vc.isBeingDismissed) {
			return;
		}
		UIAlertController *alert = [UIAlertController alertControllerWithTitle:@"Godot Mobile" message:message preferredStyle:UIAlertControllerStyleAlert];
		[alert addAction:[UIAlertAction actionWithTitle:@"OK" style:UIAlertActionStyleDefault handler:nil]];
		[vc presentViewController:alert animated:YES completion:nil];
	});
}

@interface GDTMobileAssetPicker : NSObject <UIDocumentPickerDelegate>
@property(nonatomic, copy) NSString *projectPath;
@property(nonatomic, assign) BOOL busy;
@end

@implementation GDTMobileAssetPicker
- (void)documentPickerWasCancelled:(UIDocumentPickerViewController *)controller {
	(void)controller;
	self.busy = NO;
}
- (void)documentPicker:(UIDocumentPickerViewController *)controller didPickDocumentsAtURLs:(NSArray<NSURL *> *)urls {
	(void)controller;
	NSString *project = self.projectPath;
	NSArray<NSURL *> *selected = [urls copy];
	dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
		@autoreleasepool {
			NSFileManager *fm = [NSFileManager defaultManager];
			NSSet *allowed = [NSSet setWithArray:@[@"glb", @"gltf", @"bin", @"obj", @"mtl", @"fbx", @"png", @"jpg", @"jpeg", @"webp", @"svg", @"tga", @"bmp", @"exr", @"hdr", @"wav", @"ogg", @"mp3", @"ttf", @"otf", @"csv", @"json", @"txt"]];
			NSString *folder = [[project stringByAppendingPathComponent:@"Imported"] stringByAppendingPathComponent:[[NSUUID UUID] UUIDString]];
			NSUInteger copied = 0;
			NSUInteger failed = 0;
			NSString *canonical = [[folder stringByStandardizingPath] stringByResolvingSymlinksInPath];
			BOOL safe = [canonical hasPrefix:[project stringByAppendingString:@"/"]];
			if (safe && [fm createDirectoryAtPath:folder withIntermediateDirectories:YES attributes:nil error:nullptr]) {
				for (NSURL *url in selected) {
					NSString *ext = url.pathExtension.lowercaseString;
					if (![allowed containsObject:ext]) {
						++failed;
						continue;
					}
					BOOL scoped = [url startAccessingSecurityScopedResource];
					NSNumber *regular = nil;
					BOOL ok = [url getResourceValue:&regular forKey:NSURLIsRegularFileKey error:nullptr] && regular.boolValue;
					NSString *name = url.lastPathComponent;
					if (ok && name.length > 0) {
						NSURL *destination = [NSURL fileURLWithPath:[folder stringByAppendingPathComponent:name]];
						ok = [fm copyItemAtURL:url toURL:destination error:nullptr];
					}
					if (scoped) {
						[url stopAccessingSecurityScopedResource];
					}
					if (ok) {
						++copied;
					} else {
						++failed;
					}
				}
				if (!copied) {
					[fm removeItemAtPath:folder error:nullptr];
				}
			} else {
				failed = selected.count;
			}
			NSString *message = [NSString stringWithFormat:@"%lu arquivo(s) importado(s) em res://Imported/. %lu ignorado(s) ou com erro. Selecione juntos os arquivos relacionados (GLTF, BIN, texturas).", (unsigned long)copied, (unsigned long)failed];
			dispatch_async(dispatch_get_main_queue(), ^{
				self.busy = NO;
				if (copied && EditorFileSystem::get_singleton()) {
					EditorFileSystem::get_singleton()->scan_changes();
				}
				gdt_mobile_notice(message);
			});
		}
	});
#if !__has_feature(objc_arc)
	[selected release];
#endif
}
@end

extern "C" void godot_mobile_ios_import_assets(const char *p_project) {
	NSString *input = [NSString stringWithUTF8String:p_project];
	if (!input) {
		return;
	}
	NSString *project = [[input stringByStandardizingPath] stringByResolvingSymlinksInPath];
	NSString *documents = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
	NSString *base = [[documents stringByStandardizingPath] stringByResolvingSymlinksInPath];
	if (!base.length || ![project hasPrefix:[base stringByAppendingString:@"/"]] || ![[NSFileManager defaultManager] fileExistsAtPath:[project stringByAppendingPathComponent:@"project.godot"]]) {
		gdt_mobile_notice(@"Projeto fora da pasta Documents ou invalido.");
		return;
	}
	dispatch_async(dispatch_get_main_queue(), ^{
		static GDTMobileAssetPicker *delegate = [[GDTMobileAssetPicker alloc] init];
		if (delegate.busy) {
			return;
		}
		UIViewController *vc = gdt_mobile_presenter();
		if (!vc) {
			return;
		}
		delegate.projectPath = project;
		delegate.busy = YES;
		UIDocumentPickerViewController *picker = [[UIDocumentPickerViewController alloc] initForOpeningContentTypes:@[UTTypeData] asCopy:YES];
		picker.allowsMultipleSelection = YES;
		picker.delegate = delegate;
		[vc presentViewController:picker animated:YES completion:nil];
#if !__has_feature(objc_arc)
		[picker release];
#endif
	});
}
#endif
""", "Godot Mobile iOS: native document picker bridge")
