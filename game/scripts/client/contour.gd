class_name Contour
extends MeshInstance3D
## The drawn line over the whole picture (contour.gdshader): one square before the camera, laid down before anything that is seen through.


func _init() -> void:
	mesh = QuadMesh.new()
	var paint := ShaderMaterial.new()
	paint.shader = load("res://assets/materials/contour.gdshader")
	paint.render_priority = Material.RENDER_PRIORITY_MIN
	material_override = paint
	cast_shadow = SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 16384.0
	ignore_occlusion_culling = true
