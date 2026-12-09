"""Анализ модели пользователя (Hunyuan3D, ночной кадр) для построения головы с нуля.
Лучи из центра головы во все стороны: r_first (поверхность головы/основа волос), r_last (кончики волос),
плюс сечения шеи и капюшона по высоте. Результат: assets/analysis/head_profile.json (в координатах бюста).
Usage: blender -b --python tools/analyze_head.py -- <bust.glb> <out.json>"""
import bpy, bmesh, math, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(e.calc_length() > 0.5 for e in f.edges)], context="FACES")
tree = BVHTree.FromBMesh(bm)
def hits(org, d, maxd=3.0):
    out, t = [], 0.0
    while True:
        loc, n, i, dist = tree.ray_cast(org + d * (t + 1e-4), d, maxd)
        if loc is None: return out
        t = (loc - org).length; out.append(t)
        if len(out) > 40: return out
# центр головы: середина между ушами на уровне глаз (по кадру x≈-0.016, z≈0.07); y — центр сечения
zc = 0.07
ys = [v.co.y for v in bm.verts if abs(v.co.z - zc) < 0.03 and abs(v.co.x + 0.016) < 0.05]
C = Vector((-0.016, (min(ys) + max(ys)) / 2, zc))
TH, PH = list(range(0, 181, 3)), list(range(0, 360, 4))
r_first, r_last = [], []
for th in TH:
    rf, rl = [], []
    for ph in PH:
        t, p = math.radians(th), math.radians(ph)
        d = Vector((math.sin(t) * math.sin(p), -math.sin(t) * math.cos(p), math.cos(t)))   # ph=0 — вперёд (−y)
        h = hits(C, d)
        rf.append(round(h[0], 4) if h else 0.0); rl.append(round(h[-1], 4) if h else 0.0)
    r_first.append(rf); r_last.append(rl)
# сечения шеи/капюшона: горизонтальные лучи от оси шеи
neck = []
for z in [round(zc - 0.30 - 0.05 * k, 3) for k in range(14)]:
    row = []
    for ph in range(0, 360, 10):
        p = math.radians(ph); d = Vector((math.sin(p), -math.cos(p), 0))
        h = hits(Vector((C.x, C.y, z)), d); row.append([round(x, 4) for x in h[:6]])
    neck.append({"z": z, "rays": row})
json.dump({"center": list(C), "theta_deg": TH, "phi_deg": PH, "r_first": r_first, "r_last": r_last, "neck": neck,
           "landmarks_bust": {"eye_L": [-0.253, 0.067], "eye_R": [0.221, 0.067], "brow_z": 0.218, "nose_z": -0.221,
                              "mouth": [0.011, -0.397], "chin_z": -0.591, "hairline_front_z": 0.376, "hair_top_z": 1.0,
                              "ear_x": [-0.541, 0.498], "ear_z": 0.04}}, open(a[1], "w"))
print("center", C, "front r at eye level", r_first[TH.index(90)][0])
