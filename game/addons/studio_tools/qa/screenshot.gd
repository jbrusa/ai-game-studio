extends SceneTree
## Capture d'écran d'une scène, pour la QA (lancé par tools/godot/check_project.py --screenshot).
## godot --path game --script res://addons/studio_tools/qa/screenshot.gd -- --scene=res://... --out=C:/.../x.png --frames=30

func _initialize() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			var kv := a.substr(2).split("=", true, 1)
			args[kv[0]] = kv[1]
	var scene_path: String = args.get("scene", ProjectSettings.get_setting("application/run/main_scene"))
	var out: String = args.get("out", "user://screenshot.png")
	var frames := int(args.get("frames", "30"))

	var packed := load(scene_path) as PackedScene
	if packed == null:
		push_error("Scène introuvable : " + scene_path)
		quit(1)
		return
	var inst := packed.instantiate()
	root.add_child(inst)
	# Caméra d'aperçu (convention level-designer)
	var cam := inst.find_child("CameraApercu", true, false)
	if cam is Camera3D:
		(cam as Camera3D).current = true
	elif cam is Camera2D:
		(cam as Camera2D).enabled = true
		(cam as Camera2D).make_current()

	for i in frames:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	var err := img.save_png(out)
	if err == OK:
		print("SCREENSHOT: ", out)
	else:
		push_error("Échec de l'enregistrement de la capture : " + out)
	quit(0 if err == OK else 1)
