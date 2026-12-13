# Tests automatiques

- Un fichier par sujet : `test_<sujet>.gd`, qui commence par `extends "res://tests/test_base.gd"`.
- Chaque fonction `func test_xxx() -> void:` est un test ; assertions : `assert_true`, `assert_false`, `assert_eq`, `assert_almost`.
- Lancer : `python tools/godot/check_project.py --tests`
