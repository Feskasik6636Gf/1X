"""Достаёт из бандла Blender Studio «Human Base Meshes» (CC0) одно тело GEO-body_male_stylized
и сохраняет его в assets/base/base_body_male_stylized.blend. Usage: blender -b --python tools/extract_base_body.py -- <bundle.blend>"""
import bpy, sys, os
src = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(src) as (fr, to):
    to.objects = ["GEO-body_male_stylized"]
o = to.objects[0]; bpy.context.scene.collection.objects.link(o)
o.data.transform(o.matrix_world); o.matrix_world.identity()   # запечь смещение в вершины
out = os.path.join(os.getcwd(), "assets", "base", "base_body_male_stylized.blend")
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("saved", out)
