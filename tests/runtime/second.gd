extends Node

func _ready() -> void:
	if Session.stage == 2:
		print("EVOLUTION_RUNTIME_PASS")
	else:
		print("EVOLUTION_ALTERNATE_SCENE")
