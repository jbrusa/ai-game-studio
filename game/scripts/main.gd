extends Node
## Script de la scène principale de départ. À remplacer par le vrai point d'entrée du jeu.

func _ready() -> void:
	print("[studio] Scène principale prête : ", ProjectSettings.get_setting("application/config/name"))
