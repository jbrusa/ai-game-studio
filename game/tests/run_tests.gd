extends SceneTree
## Lance tous les tests res://tests/test_*.gd (sauf test_base.gd).
## godot --headless --path game --script res://tests/run_tests.gd

func _initialize() -> void:
	var dir := DirAccess.open("res://tests")
	var total := 0
	var failed := 0
	for f in dir.get_files():
		if not f.begins_with("test_") or not f.ends_with(".gd") or f == "test_base.gd":
			continue
		var script := load("res://tests/" + f) as GDScript
		if script == null:
			print("  ÉCHEC chargement de ", f)
			failed += 1
			continue
		for m in script.get_script_method_list():
			var method: String = m["name"]
			if not method.begins_with("test_"):
				continue
			total += 1
			var inst = script.new()
			inst.call(method)
			if inst.failures.is_empty():
				print("  ok    ", f, " :: ", method)
			else:
				failed += 1
				print("  ÉCHEC ", f, " :: ", method, " -> ", "; ".join(inst.failures))
	print("TESTS: %d, ECHECS: %d" % [total, failed])
	quit(1 if failed > 0 else 0)
