extends Node3D

var mesh: MeshInstance3D
var status: Label
var counter: Label
var touches := 0

func _ready() -> void:
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(3, 2.5, 5)
	camera.look_at(Vector3.ZERO)
	camera.current = true
	var light := DirectionalLight3D.new()
	add_child(light)
	light.rotation_degrees = Vector3(-45, -35, 0)
	mesh = MeshInstance3D.new()
	mesh.mesh = BoxMesh.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("5dacf5")
	mesh.material_override = material
	add_child(mesh)
	var layer := CanvasLayer.new()
	add_child(layer)
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 20)
	layer.add_child(margin)
	var ui := VBoxContainer.new()
	margin.add_child(ui)
	var title := Label.new()
	title.text = "Godot Mobile iOS | Diagnóstico nativo"
	ui.add_child(title)
	counter = Label.new()
	ui.add_child(counter)
	status = Label.new()
	status.text = "Toque na cena ou teste a gravação local."
	ui.add_child(status)
	var button := Button.new()
	button.text = "Testar gravação no sandbox"
	button.custom_minimum_size.y = 44
	button.pressed.connect(_test_storage)
	ui.add_child(button)

func _process(delta: float) -> void:
	mesh.rotate_y(delta * 0.7)
	counter.text = "%s | FPS: %d | Toques: %d" % [OS.get_name(), Engine.get_frames_per_second(), touches]

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed:
		touches += 1

func _test_storage() -> void:
	var path := "user://probe.txt"
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		status.text = "Falha de escrita: %s" % FileAccess.get_open_error()
		return
	f.store_string("godot-mobile-probe")
	f.close()
	var ok := FileAccess.get_file_as_string(path) == "godot-mobile-probe"
	status.text = "Gravação e leitura: OK" if ok else "Falha de leitura"
