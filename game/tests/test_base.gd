extends RefCounted
## Base des tests du studio. Un fichier de test : `extends "res://tests/test_base.gd"`,
## des fonctions `func test_xxx() -> void:` et les assertions ci-dessous.

var failures: Array[String] = []


func assert_true(cond: bool, msg: String = "") -> void:
	if not cond:
		failures.append(msg if msg != "" else "assert_true a échoué")


func assert_false(cond: bool, msg: String = "") -> void:
	assert_true(not cond, msg if msg != "" else "assert_false a échoué")


func assert_eq(actual: Variant, expected: Variant, msg: String = "") -> void:
	if typeof(actual) != typeof(expected) or actual != expected:
		failures.append("%s attendu <%s>, obtenu <%s>" % [msg, str(expected), str(actual)])


func assert_almost(actual: float, expected: float, tolerance: float = 0.001, msg: String = "") -> void:
	if absf(actual - expected) > tolerance:
		failures.append("%s attendu ~%f, obtenu %f" % [msg, expected, actual])
