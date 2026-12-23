class_name SkyWhale
extends Node3D
## The cloud whales: scenery with a heartbeat. They swim slow rounds above the valley and the country behind it, at the same place for everybody
## because they follow the host's clock. The first is the one the story knows; the others are further off and more cloud than whale.

const MODEL := "res://assets/models/creatures/cloud_whale.glb"
const LONG := 91.0  # the model from nose to tail
## size, seconds for one lap (less than nothing: the other way round), middle of the round, its reach, where on it a session opens (radians),
## how far it rises and sinks, how fast it swims, how much of it is cloud, how much air is before it, and the quality at which it goes home.
const POD := [
	{"size": 2.6, "round": 560.0, "centre": Vector3(0, 285, -230), "reach": Vector2(620, 420), "from": -1.75, "bob": 34.0, "beat": 0.55, "cloud": 0.24, "haze": 0.02, "until": 99.0},
	{"size": 3.5, "round": 2400.0, "centre": Vector3(200, 450, -1000), "reach": Vector2(1150, 380), "from": -0.50, "bob": 26.0, "beat": 0.40, "cloud": 0.54, "haze": 0.10, "until": 99.0},  # the mother
	{"size": 1.25, "round": 2400.0, "centre": Vector3(200, 385, -1000), "reach": Vector2(1060, 300), "from": -0.60, "bob": 38.0, "beat": 0.72, "cloud": 0.50, "haze": 0.08, "until": 99.0},  # her calf
	{"size": 13.0, "round": -5400.0, "centre": Vector3(-1100, 640, -2600), "reach": Vector2(1100, 300), "from": -1.94, "bob": 30.0, "beat": 0.16, "cloud": 0.86, "haze": 0.32, "until": 99.0},  # as large as a mountain, behind the mountains
	{"size": 1.7, "round": -1500.0, "centre": Vector3(0, 165, -40), "reach": Vector2(900, 860), "from": -2.45, "bob": 14.0, "beat": 0.50, "cloud": 0.50, "haze": 0.14, "until": 3.0},  # low over the banks
	{"size": 1.5, "round": 1900.0, "centre": Vector3(0, 720, 0), "reach": Vector2(1500, 1500), "from": -0.18, "bob": 40.0, "beat": 0.46, "cloud": 0.70, "haze": 0.22, "until": 3.0},  # high and small
]

var bodies: Array[Node3D] = []  # as drawn, for the wisps that go with them (Vapour)
var thin := 0.0  # Quality's level
var fades: Array[float] = []  # how much of each there is to see, 0 to 1
var _anims: Array[AnimationPlayer] = []
var _meshes: Array[MeshInstance3D] = []
var _skin := ShaderMaterial.new()
var _frame := 0


func _ready() -> void:
	if not ResourceLoader.exists(MODEL):
		return
	_skin.shader = load("res://assets/materials/skywhale.gdshader")
	for whale: Dictionary in POD:
		var node: Node3D = (load(MODEL) as PackedScene).instantiate()
		node.scale = Vector3.ONE * whale.size
		add_child(node)
		var mesh: MeshInstance3D = node.find_children("*", "MeshInstance3D", true, false)[0]
		mesh.material_override = _skin
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if whale.size > 10.0:
			mesh.custom_aabb = AABB(Vector3.ONE * -120.0, Vector3.ONE * 240.0)  # it is beyond what the camera sees and drawn nearer (fold.gdshaderinc)
		mesh.set_instance_shader_parameter("cloud", whale.cloud)
		mesh.set_instance_shader_parameter("haze", whale.haze)
		var anim: AnimationPlayer = node.find_children("*", "AnimationPlayer", true, false)[0]
		anim.get_animation("swim").loop_mode = Animation.LOOP_LINEAR
		anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		anim.play("swim")
		bodies.append(node)
		fades.append(1.0)
		_meshes.append(mesh)
		_anims.append(anim)


## `mood` as Atmosphere has it now.
func update(seconds: float, mood: Dictionary) -> void:
	if bodies.is_empty():
		return
	_frame += 1
	var veil := hidden(mood)
	for i in POD.size():
		var whale: Dictionary = POD[i]
		var gone := 0.0 if i == 0 else maxf(veil, smoothstep(whale.until, whale.until + 1.0, thin))
		fades[i] = 1.0 - gone
		bodies[i].visible = gone < 1.0
		if gone >= 1.0:
			continue
		_meshes[i].set_instance_shader_parameter("gone", gone)
		var at := where(whale, seconds)
		var ahead := (where(whale, seconds + 4.0) - at).normalized()
		bodies[i].position = at
		bodies[i].rotation = Vector3(-asin(ahead.y), atan2(ahead.x, ahead.z), 0.16 * signf(whale.round))  # it leans into its round
		if i == 0 or (_frame + i) % 2 == 0:
			_anims[i].seek(fposmod(seconds * whale.beat + i * 1.37, _anims[i].current_animation_length), true)
	_meshes[0].set_instance_shader_parameter("haze", maxf(POD[0].haze, mood.fog_density * smoothstep(1400.0, 420.0, mood.fog_end)))
	var bright: Color = mood.cloud_lit.lerp(Color(1.0, 0.97, 0.93), 0.5 * (1.0 - mood.night))
	_skin.set_shader_parameter("lit", Vapour._rgb(bright))
	_skin.set_shader_parameter("shade", Vapour._rgb(mood.fog.lerp(mood.ambient, 0.6) * 0.86))
	for key: String in ["band", "band_sun", "body", "zenith"]:
		_skin.set_shader_parameter(key, Vapour._rgb(mood[key]))


## How much of the far country the weather hides: nothing on a clear day or night, all of it in a storm.
static func hidden(mood: Dictionary) -> float:
	return smoothstep(0.30, 0.60, clampf(1.0 - mood.fog_end / 1500.0, 0.0, 1.0) * mood.fog_density)


static func where(whale: Dictionary, seconds: float) -> Vector3:
	var a: float = seconds / whale.round * TAU + whale.from  # a session opens with the first passing in front of the great peak
	return whale.centre + Vector3(cos(a) * whale.reach.x, whale.bob * sin(a * 3.0), sin(a) * whale.reach.y)
