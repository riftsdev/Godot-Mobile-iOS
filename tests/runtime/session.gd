extends Node
var stage := 0

func _ready() -> void:
	assert(not Engine.is_editor_hint())
	var key := InputEventKey.new()
	key.physical_keycode = KEY_SPACE
	InputMap.add_action("evolution_test")
	InputMap.action_add_event("evolution_test", key)
