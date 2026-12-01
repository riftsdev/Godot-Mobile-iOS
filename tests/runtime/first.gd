extends Node
var body_2d := RigidBody2D.new()
var body_3d := RigidBody3D.new()
var player := AnimationPlayer.new()
var audio := AudioStreamPlayer.new()
var ticks := 0

func _ready() -> void:
	add_child(body_2d)
	add_child(body_3d)
	add_child(player)
	var animation := Animation.new()
	animation.length = 10
	var library := AnimationLibrary.new()
	library.add_animation("clock", animation)
	player.add_animation_library("", library)
	player.play("clock")
	add_child(audio)
	var sample := AudioStreamWAV.new()
	sample.mix_rate = 22050
	sample.format = AudioStreamWAV.FORMAT_8_BITS
	sample.loop_mode = AudioStreamWAV.LOOP_FORWARD
	var pcm := PackedByteArray()
	pcm.resize(2205)
	for i in pcm.size():
		pcm[i] = int(16.0 * sin(TAU * 440.0 * i / sample.mix_rate)) & 255
	sample.data = pcm
	sample.loop_end = pcm.size()
	audio.stream = sample
	audio.play()

func _physics_process(_delta: float) -> void:
	ticks += 1
	if ticks == 15:
		if body_2d.position.y <= 0 or body_3d.position.y >= 0 or player.current_animation_position <= 0 or not audio.playing:
			print("EVOLUTION_TEST_FAILED")
			return
		Session.stage = 1
		print("EVOLUTION_WAIT_INPUT")

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed:
		print("EVOLUTION_TOUCH")
	if Session.stage == 1 and event.is_action_pressed("evolution_test"):
		Session.stage = 2
		get_tree().change_scene_to_file.call_deferred("res://second.tscn")

func _process(_delta: float) -> void:
	if OS.has_feature("web") and "--test-clock" in OS.get_cmdline_user_args():
		JavaScriptBridge.get_interface("window").evolutionTicks = ticks
