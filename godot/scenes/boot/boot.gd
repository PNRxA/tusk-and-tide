extends Control
## First scene: hands over to the title (or whatever `-- --screen=NAME` asks for).

func _ready() -> void:
	var to := "title"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--screen="):
			to = a.trim_prefix("--screen=")
	Router.go.call_deferred(to)
