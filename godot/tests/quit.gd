extends SceneTree
## Quits while playing online and the Lilypad server ($PAD_PID, which is stopped for this) does not answer: that must not crash the game.
##   godot --headless --path godot -s tests/quit.gd -- --profile=QUIT      The exit code says how it went.

var host: TtClient

func _initialize() -> void:
	create_timer(40.0).timeout.connect(func() -> void: quit(1))
	host = TtClient.new()
	root.add_child(host)
	_run.call_deferred()

func _run() -> void:
	TtClient.forget_local_save()
	host.start_local()
	host.create_room("Dino")
	while host.room_code() == "":
		await process_frame
	host.host_online()
	while host.online_host().status != "online":
		await process_frame
	OS.execute("kill", ["-STOP", OS.get_environment("PAD_PID")])
	quit(0)
