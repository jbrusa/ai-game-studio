extends "res://tests/test_base.gd"
## Exemple de test. Le programmeur-gameplay ajoute ses tests dans des fichiers test_<sujet>.gd.


func test_addition() -> void:
	assert_eq(2 + 2, 4, "addition")


func test_projet_configure() -> void:
	assert_true(ProjectSettings.get_setting("application/config/name") != "", "le projet a un nom")
