"""Writes game/assets/materials: shaders (sun direction filled in), ready materials, environment and light scene."""
import math
import os
import re
from wo import light

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "materials_src")

# Compatibility adds the shadowed sun in a second pass after sRGB encoding, so the sun looks far stronger than its
# number: these values are calibrated to lit snow ~#FBE9E8 and shaded snow ~#9CA4D4.
SUN_COLOUR = (1.0, 0.73, 0.32)
SUN_ENERGY = 0.13
AMBIENT = (0.650, 0.675, 0.875)
AMBIENT_ENERGY = 1.0
FOG = (0.800, 0.730, 0.870)

MATERIALS = {
    # name: (shader, uniforms)
    "paint": ("painterly", {}),
    "far": ("foliage", {"sheer": 1.0}),  # trees in the distance, leaves and all
    "snow_terrain": ("painterly", {"ramp_lo": 0.20, "ramp_hi": 0.37, "baked_sun": 1.0, "bounce": 0.10, "drift_tone": 0.55, "dab": 0.12}),
    "character": ("figure", {}),  # needs the rounded normals of soften.py
    "spruce": ("painterly", {"sway": 0.0012, "sway_speed": 0.9}),
    "birch": ("foliage", {"sway": 0.0020, "sway_speed": 1.0, "sheer": 1.0}),
    "grass": ("foliage", {"bounce": 0.3, "sway": 0.16, "sway_speed": 1.7, "flutter": 0.03, "sheer": 0.6, "ramp_lo": -0.6, "ramp_hi": 0.2}),
    "ice": ("ice", {}),
    "backdrop": ("backdrop", {}),
}


def _f(x):
    return repr(round(float(x), 5))


def build(out):
    os.makedirs(out, exist_ok=True)
    s = light.to_sun()
    vec = "vec3(%s, %s, %s)" % tuple(_f(x) for x in s)
    files = []
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith((".gdshader", ".gdshaderinc")):
            continue
        t = open(os.path.join(SRC, fn)).read()
        t = re.sub(r"(uniform vec3 to_sun = )vec3\([^)]*\);", lambda m: m.group(1) + vec + ";", t)
        open(os.path.join(out, fn), "w").write(t)
        files.append(fn)
        if fn == "painterly.gdshader":  # blades and leaves are single planes, and must be there from behind as well
            open(os.path.join(out, "foliage.gdshader"), "w").write(t.replace("render_mode specular_disabled;", "render_mode specular_disabled, cull_disabled;", 1))
            files.append("foliage.gdshader")
    for name, (sh, uni) in MATERIALS.items():
        t = '[gd_resource type="ShaderMaterial" load_steps=2 format=3]\n\n'
        t += '[ext_resource type="Shader" path="res://assets/materials/%s.gdshader" id="1"]\n\n[resource]\nshader = ExtResource("1")\n' % sh
        for k, v in uni.items():
            t += "shader_parameter/%s = %s\n" % (k, _f(v))
        open(os.path.join(out, name + ".tres"), "w").write(t)
        files.append(name + ".tres")
    c = lambda q: "Color(%s, %s, %s, 1)" % tuple(_f(x) for x in q)
    env = f'''[gd_resource type="Environment" load_steps=4 format=3]

[ext_resource type="Shader" path="res://assets/materials/sky.gdshader" id="1"]

[sub_resource type="ShaderMaterial" id="sky_mat"]
shader = ExtResource("1")

[sub_resource type="Sky" id="sky"]
sky_material = SubResource("sky_mat")
process_mode = 1
radiance_size = 0

[resource]
background_mode = 2
sky = SubResource("sky")
ambient_light_source = 2
ambient_light_color = {c(AMBIENT)}
ambient_light_energy = {_f(AMBIENT_ENERGY)}
reflected_light_source = 1
tonemap_mode = 0
fog_enabled = true
fog_mode = 1
fog_light_color = {c(FOG)}
fog_light_energy = 1.0
fog_sun_scatter = 0.0
fog_density = 0.80
fog_sky_affect = 0.0
fog_depth_curve = 0.5
fog_depth_begin = 35.0
fog_depth_end = 1500.0
'''
    open(os.path.join(out, "winter_environment.tres"), "w").write(env)
    # Directional light: local -Z must point along the light's travel direction (-to_sun)
    yaw = math.atan2(s[0], s[2])
    pitch = -math.asin(s[1])
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    b = [cy, sy * sp, sy * cp, 0.0, cp, -sp, -sy, cy * sp, cy * cp]
    tr = "Transform3D(%s, 0, 12, 0)" % ", ".join(_f(x) for x in b)
    lt = f'''[gd_scene load_steps=2 format=3]

[ext_resource type="Environment" path="res://assets/materials/winter_environment.tres" id="1"]

[node name="WinterLight" type="Node3D"]

[node name="WorldEnvironment" type="WorldEnvironment" parent="."]
environment = ExtResource("1")

[node name="Sun" type="DirectionalLight3D" parent="."]
transform = {tr}
light_color = {c(SUN_COLOUR)}
light_energy = {_f(SUN_ENERGY)}
light_specular = 0.0
shadow_enabled = true
shadow_bias = 0.06
shadow_normal_bias = 1.2
shadow_blur = 1.0
directional_shadow_mode = 0
directional_shadow_fade_start = 0.85
directional_shadow_max_distance = 70.0
'''
    open(os.path.join(out, "winter_light.tscn"), "w").write(lt)
    return files + ["winter_environment.tres", "winter_light.tscn"]
