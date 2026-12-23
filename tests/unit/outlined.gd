extends SceneTree
## The line people and beasts are drawn round with: there on the better levels, gone on the lightest, and never on who is drawn in dots.
## tools/godot.sh --headless --path game -s ../tests/unit/outlined.gd

var checks := 0
var failures := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print(" ok   " if ok else " FAIL ", what)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var hero := Avatar.create("ranger", false)
	var beast := Avatar.create("sentinel", false)
	beast.wear(Creatures.hide_of())
	root.add_child(hero)
	root.add_child(beast)
	var coat := _paint(hero)
	var hide := _paint(beast)
	check(coat.next_pass is ShaderMaterial, "a person is drawn round with a line")
	check(hide.next_pass is ShaderMaterial, "and so is a Still One")
	var skin: Texture2D = coat.get_shader_parameter("painted")
	check(skin != null and (coat.next_pass as ShaderMaterial).get_shader_parameter("painted") == skin, "a person's line has the colours of what they wear")
	check(Creatures.thinned(coat).next_pass == null, "who is thinned to dots has none, for it would fill them")
	Avatar.outline(false)
	check(coat.next_pass == null and hide.next_pass == null, "the lightest levels leave it out")
	var late := Avatar.create("scout", false)
	root.add_child(late)
	check(_paint(late).next_pass == null, "also for somebody who comes in later")
	Avatar.outline(true)
	check(coat.next_pass is ShaderMaterial and hide.next_pass is ShaderMaterial and _paint(late).next_pass is ShaderMaterial, "and it comes back for all of them")
	check((_paint(late).next_pass as ShaderMaterial).get_shader_parameter("painted") == _paint(late).get_shader_parameter("painted"), "each in their own colours")
	print("%d checks, %d failed" % [checks, failures])
	quit(1 if failures else 0)


func _paint(who: Avatar) -> ShaderMaterial:
	return (who.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).material_override
