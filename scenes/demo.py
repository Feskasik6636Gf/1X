"""Демо-сцена для проверки пайплайна: турнтейбл ассета.
Сделана по правилам blender-skills: naming-conventions (SM_/MAT_/LGT_/CAM_/COL_),
lighting (three-point), rendering (турнтейбл через пустышку-родителя, CAM 85mm)."""
import bpy, math

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, 48

def col(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
def link(obj, c):
    for uc in obj.users_collection: uc.objects.unlink(obj)
    c.objects.link(obj)
def mat(name, color, metal=0.0, rough=0.4):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

c_env, c_prop, c_lgt, c_cam = col("COL_Environment"), col("COL_Props_Hero"), col("COL_Lights"), col("COL_Cameras")

bpy.ops.mesh.primitive_plane_add(size=20)
floor = bpy.context.object; floor.name = "SM_Env_Floor"
floor.data.materials.append(mat("MAT_Concrete_Smooth_Grey", (0.18, 0.18, 0.2), rough=0.6)); link(floor, c_env)

bpy.ops.object.empty_add(location=(0, 0, 0)); pivot = bpy.context.object; pivot.name = "EMP_Turntable"; link(pivot, c_prop)
bpy.ops.mesh.primitive_torus_add(location=(0, 0, 1.12), major_radius=0.8, minor_radius=0.28, rotation=(math.radians(70), 0, 0))
hero = bpy.context.object; hero.name = "SM_Prop_Torus_Hero_A"
bpy.ops.object.shade_smooth()
hero.data.materials.append(mat("MAT_Metal_Polished_Gold", (1.0, 0.72, 0.3), metal=1.0, rough=0.2))
hero.parent = pivot; link(hero, c_prop)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(1.4, 0.6, 0.35)); s = bpy.context.object
s.name = "SM_Prop_Sphere_Accent_A"; bpy.ops.object.shade_smooth()
s.data.materials.append(mat("MAT_Plastic_Glossy_Teal", (0.05, 0.5, 0.55), rough=0.15)); s.parent = pivot; link(s, c_prop)

pivot.rotation_euler = (0, 0, 0); pivot.keyframe_insert("rotation_euler", frame=1)
pivot.rotation_euler = (0, 0, math.radians(360)); pivot.keyframe_insert("rotation_euler", frame=49)
def _fcurves(act):
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []  # Blender 5: слоистые экшены
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out
for fc in _fcurves(pivot.animation_data.action):
    for k in fc.keyframe_points: k.interpolation = "LINEAR"

def light(name, kind, loc, energy, size, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == "AREA": d.size = size
    o = bpy.data.objects.new(name, d); o.location = loc; c_lgt.objects.link(o)
    tc = o.constraints.new("TRACK_TO"); tc.target = hero; return o
light("LGT_Key_Main", "AREA", (4, -4, 5), 900, 3, (1.0, 0.95, 0.88))
light("LGT_Fill_Soft", "AREA", (-5, -3, 2.5), 250, 4, (0.85, 0.9, 1.0))
light("LGT_Rim_Back", "AREA", (0, 5, 4), 700, 2)

w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.03, 1)

cd = bpy.data.cameras.new("CAM_Hero_Shot_01"); cd.lens = 85
cam = bpy.data.objects.new("CAM_Hero_Shot_01", cd); cam.location = (0, -9, 3.2); c_cam.objects.link(cam)
cam.constraints.new("TRACK_TO").target = hero; sc.camera = cam
cd.dof.use_dof = True; cd.dof.focus_object = hero; cd.dof.aperture_fstop = 4.0
sc.view_settings.view_transform = "AgX"
print("[demo] scene built:", [o.name for o in sc.objects])
