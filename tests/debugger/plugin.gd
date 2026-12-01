@tool
extends EditorPlugin

class Harness extends EditorDebuggerPlugin:
	func _setup_session(id: int) -> void:
		var session := get_session(id)
		session.started.connect(func(): print("EVOLUTION_DEBUG_CONNECTED"))
		session.stopped.connect(func(): print("EVOLUTION_DEBUG_DISCONNECTED"))

var harness := Harness.new()

func _enter_tree() -> void:
	add_debugger_plugin(harness)
	set_process(true)

func _process(_delta: float) -> void:
	var cmd := "user://control.txt"
	if not FileAccess.file_exists(cmd):
		return
	var paused := FileAccess.get_file_as_string(cmd).strip_edges() == "pause"
	DirAccess.remove_absolute(ProjectSettings.globalize_path(cmd))
	for session in harness.get_sessions():
		if session.is_active():
			session.send_message("scene:suspend_changed", [paused])
			print("EVOLUTION_DEBUG_SUSPEND=", paused)

func _exit_tree() -> void:
	remove_debugger_plugin(harness)
