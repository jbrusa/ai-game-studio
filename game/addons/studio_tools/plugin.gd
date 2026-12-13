@tool
extends EditorPlugin
## Plugin du studio. L'agent ingenieur-outils y ajoute les outils d'éditeur du projet.

const DASHBOARD_URL := "http://localhost:8765"


func _enter_tree() -> void:
	add_tool_menu_item("Studio : ouvrir le tableau de bord", _open_dashboard)


func _exit_tree() -> void:
	remove_tool_menu_item("Studio : ouvrir le tableau de bord")


func _open_dashboard() -> void:
	OS.shell_open(DASHBOARD_URL)
