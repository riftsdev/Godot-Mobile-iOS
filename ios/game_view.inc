// Included in game_view_plugin.cpp on iOS editor builds only.
extern bool gdm_player_open(const String &p_url);
extern void gdm_player_close();
extern void gdm_player_layout(Rect2 p_rect, Size2 p_screen, bool p_visible);

Error GameView::open_ios_game(const String &p_scene, const Vector<String> &p_extra) {
	GameView *view = singleton;
	ERR_FAIL_NULL_V(view, ERR_UNAVAILABLE);
	view->_close_ios_preview();
	Ref<EditorExportPlatform> web;
	EditorExport *exports = EditorExport::get_singleton();
	for (int i = 0; i < exports->get_export_platform_count(); ++i) {
		if (exports->get_export_platform(i)->get_name() == "Web") {
			web = exports->get_export_platform(i);
			break;
		}
	}
	ERR_FAIL_COND_V(web.is_null(), ERR_UNAVAILABLE);
	Error temp_error = OK;
	Ref<DirAccess> files = DirAccess::create_temp("godot-mobile-play", false, &temp_error);
	ERR_FAIL_COND_V(files.is_null(), ERR_CANT_CREATE);
	String directory = files->get_current_dir();
	Ref<EditorExportPreset> preset = web->create_preset();
	preset->set("variant/thread_support", false);
	preset->set("vram_texture_compression/for_desktop", false);
	preset->set("vram_texture_compression/for_mobile", true);
	preset->set("html/export_icon", false);
	preset->set("html/custom_html_shell", OS::get_singleton()->get_executable_path().get_base_dir().path_join("player.html"));
	Error err = web->export_project(preset, true, directory.path_join("game.html"));
	ERR_FAIL_COND_V(err != OK, err);

	Ref<Crypto> crypto = Crypto::create();
	ERR_FAIL_COND_V(crypto.is_null(), ERR_UNAVAILABLE);
	PackedByteArray random = crypto->generate_random_bytes(18);
	ERR_FAIL_COND_V(random.size() != 18, ERR_CANT_CREATE);
	String prefix = "/" + String::hex_encode_buffer(random.ptr(), random.size()) + "/";
	Ref<EditorHTTPServer> server;
	server.instantiate();
	err = server->listen_ios_game(directory, prefix);
	ERR_FAIL_COND_V(err != OK, err);
	EditorDebuggerNode *debug = EditorDebuggerNode::get_singleton();
	err = debug->start("ws://127.0.0.1:" + itos(int(EDITOR_GET("network/debug/remote_port"))));
	if (err != OK) {
		debug->stop(true);
		return err;
	}
	Array args;
	args.push_back("--remote-debug");
	args.push_back(debug->get_server_uri());
	args.push_back("--rendering-method");
	args.push_back("gl_compatibility");
	args.push_back("--scene");
	args.push_back(ResourceUID::ensure_path(p_scene));
	for (const String &extra : p_extra) {
		args.push_back(extra);
	}
	const String url = "http://127.0.0.1:" + itos(server->ios_port()) + prefix + "game.html#" + Variant(args).to_json_string().uri_encode();
	EditorMainScreen *screen = EditorNode::get_singleton()->get_editor_main_screen();
	const int previous = screen->get_selected_index();
	screen->select(EditorMainScreen::EDITOR_GAME);
	if (screen->get_selected_index() != EditorMainScreen::EDITOR_GAME || !gdm_player_open(url)) {
		debug->stop(true);
		screen->select(previous);
		return ERR_CANT_OPEN;
	}
	view->ios_previous_screen = previous;
	view->ios_game_files = files;
	view->ios_game_server = server;
	view->set_process_internal(true);
	return OK;
}

void GameView::stop_ios_game() {
	GameView *view = singleton;
	if (!view || view->ios_game_server.is_null()) {
		return;
	}
	view->set_process_internal(false);
	gdm_player_close();
	view->ios_game_server.unref(); // Stop the server before removing its directory.
	view->ios_game_files.unref();
	EditorMainScreen *screen = EditorNode::get_singleton()->get_editor_main_screen();
	if (screen->get_selected_index() == EditorMainScreen::EDITOR_GAME && view->ios_previous_screen >= 0) {
		screen->select(view->ios_previous_screen);
	}
	view->ios_previous_screen = -1;
}
