"""Раскраска модели пользователя (Hunyuan3D, без текстуры) цветами кадра конкурента.
Usage: blender -b --python tools/paint_from_ref.py -- <model.glb> <ref.jpg> <ref_mask.png> <s> <px> <pz> <outdir>
Совмещение (s — метров на пиксель, px/pz — пиксель точки модели x=0,z=0) считает tools/fit_ref_mask.py.
- чистит мусор (длинные «нити»), закрывает дыры;
- видимые спереди грани берут цвет прямо с кадра (проекция);
- невидимые (затылок, спина, бока) — цвет ближайшей видимой грани (медиана 9×9 пикселей) + cel-тень;
- обводка Freestyle; рендер 5 ракурсов; .blend (упакован) и .glb."""
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector, kdtree
a = sys.argv[sys.argv.index("--") + 1:]
MODEL, REF, MASK = a[0], a[1], a[2]; S, PX, PZ = map(float, a[3:6]); OUT = a[6]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=MODEL)
o = [x for x in sc.objects if x.type == "MESH"][0]; o.name = "SM_Char_Hero_Bust"
o.data.transform(o.matrix_world); o.matrix_world.identity()

img = bpy.data.images.load(REF); W, H = img.size
PIX = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[::-1, :, :3]            # строки сверху вниз
mimg = bpy.data.images.load(MASK); MK = np.array(mimg.pixels[:], np.float32).reshape(H, W, 4)[::-1, :, 0] > 0.5
def ipx(c): return PX + c.x / S, PZ - c.z / S
def in_mask(c, pad=0):
    u, v = ipx(c); u, v = int(round(u)), int(round(v))
    if not (pad <= u < W - pad and pad <= v < H - pad): return False
    return bool(MK[max(0, v - pad):v + pad + 1, max(0, u - pad):u + pad + 1].all())

bm = bmesh.new(); bm.from_mesh(o.data)
bad = [f for f in bm.faces if any(e.calc_length() > 0.5 for e in f.edges)]
bmesh.ops.delete(bm, geom=bad, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(o.data); bm.free(); print("removed slivers:", len(bad))
for p in o.data.polygons: p.use_smooth = True

# видимость спереди
dg = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
ruv = bm.loops.layers.uv.new("RefUV")
vis, good = [], []
for f in bm.faces:
    for lp in f.loops:
        u, v = ipx(lp.vert.co); lp[ruv].uv = (u / W, 1 - v / H)
    c = f.calc_center_median()
    ok = f.normal.y < -0.12 and in_mask(c, 1) and all(in_mask(v.co) for v in f.verts)
    if ok:
        hit, loc, *_ = sc.ray_cast(dg, Vector((c.x, -5, c.z)), Vector((0, 1, 0)))
        ok = hit and (loc - c).length < 0.015
    vis.append(ok)
    if ok and f.normal.y < -0.45 and in_mask(c, 5): good.append(f.index)
print("faces", len(bm.faces), "visible", sum(vis), "anchors", len(good))
bm.faces.ensure_lookup_table()
# палитра кадра: k-means по пикселям персонажа (без чёрных линий)
rng = np.random.default_rng(0)
P = PIX[MK]; P = P[(P @ np.array([0.3, 0.59, 0.11])) > 0.12]; P = P[rng.choice(len(P), min(20000, len(P)), replace=False)]
KC = 7; C = P[rng.choice(len(P), KC, replace=False)]
for _ in range(25):
    lab = np.argmin(((P[:, None, :] - C[None]) ** 2).sum(-1), 1)
    C = np.array([P[lab == k].mean(0) if (lab == k).any() else C[k] for k in range(KC)])
print("palette", np.round(C, 2).tolist())
def sample(c):
    u, v = ipx(c); u, v = int(round(u)), int(round(v))
    win = PIX[max(0, v - 3):v + 4, max(0, u - 3):u + 4].reshape(-1, 3)
    lum = win @ np.array([0.3, 0.59, 0.11]); win = win[lum >= np.percentile(lum, 40)]
    return np.median(win, axis=0)
# видимые грани → зона палитры
from collections import deque
cls = [-1] * len(bm.faces); cen = [f.calc_center_median() for f in bm.faces]
for f, ok in zip(bm.faces, vis):
    if ok: cls[f.index] = int(np.argmin(((C - sample(cen[f.index])) ** 2).sum(1)))
VI = [i for i, ok in enumerate(vis) if ok]
zmax = max(cen[i].z for i in VI)
top = [cls[i] for i in VI if cen[i].z > zmax - 0.25]
hair_k = [k for k in range(KC) if top.count(k) > 0.15 * len(top)]           # зоны волос: преобладают на макушке
hair_main = min(hair_k, key=lambda k: C[k] @ np.array([0.3, 0.59, 0.11]))   # затылок в тени — тёмный тон волос
hv = [i for i in VI if cls[i] in hair_k and cen[i].z > zmax - 0.9]
xs = sorted(cen[i].x for i in hv); xc = (xs[int(.05 * len(xs))] + xs[int(.95 * len(xs))]) / 2; hw = (xs[int(.95 * len(xs))] - xs[int(.05 * len(xs))]) / 2
side = sorted(cen[i].z for i in hv if abs(cen[i].x - xc) > 0.55 * hw)
HAIR_LINE = side[int(0.10 * len(side))] if side else zmax - 0.6                 # низ волос сбоку головы
print("hair clusters", hair_k, "hairline z %.3f" % HAIR_LINE)
nbr = [[e.index for ed in f.edges for e in ed.link_faces if e is not f] for f in bm.faces]
def is_head_hidden_hair(i): return cen[i].z > HAIR_LINE and abs(cen[i].x - xc) < hw * 1.25
for i, ok in enumerate(vis):
    if not ok and is_head_hidden_hair(i): cls[i] = hair_main
# ниже волос: по полосам высоты — что видно по бокам на этой высоте, то и сзади (шея, капюшон, куртка)
from collections import Counter
BAND = 0.04; zmin = min(c.z for c in cen)
bands = {}
for i, c in enumerate(cen): bands.setdefault(int((c.z - zmin) / BAND), []).append(i)
votes = {}
for b in bands:
    ids = bands[b]; xs = sorted(cen[i].x for i in ids); bc = (xs[0] + xs[-1]) / 2; bw = (xs[-1] - xs[0]) / 2 + 1e-6
    votes[b] = Counter(cls[i] for i in ids if vis[i] and cls[i] not in hair_k and abs(cen[i].x - bc) > 0.55 * bw)
last = None
for b in sorted(bands, reverse=True):
    tot = Counter()
    for d in range(-2, 3): tot.update(votes.get(b + d, {}))            # окно ±2 полосы: без «зебры»
    pick = tot.most_common(1)[0][0] if tot else last
    if pick is not None: last = pick
    for i in bands[b]:
        if cls[i] < 0 and pick is not None: cls[i] = pick
dq = deque(i for i in range(len(cls)) if cls[i] >= 0)                      # остатки — волной
while dq:
    i = dq.popleft()
    for j in nbr[i]:
        if cls[j] < 0: cls[j] = cls[i]; dq.append(j)
fcol = [tuple(C[max(0, cls[f.index])]) if not ok else (1, 1, 1) for f, ok in zip(bm.faces, vis)]
for f, ok in zip(bm.faces, vis): f.material_index = 0 if ok else 1
bm.to_mesh(o.data); bm.free()
ca = o.data.color_attributes.new("FillColor", "FLOAT_COLOR", "CORNER")
for p in o.data.polygons:
    for li in p.loop_indices: ca.data[li].color = (*fcol[p.index], 1)
o.data.uv_layers.active = o.data.uv_layers["RefUV"]

# материалы: 0 — проекция кадра; 1 — заливка + cel-тень
KEY = Vector((-0.55, -0.70, 0.45)).normalized()
def mat_proj():
    m = bpy.data.materials.new("MAT_Ref_Projection"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    ti = N.new("ShaderNodeTexImage"); ti.image = img; ti.interpolation = "Cubic"; ti.extension = "EXTEND"
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "RefUV"; L.new(uv.outputs[0], ti.inputs[0])
    em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    L.new(ti.outputs[0], em.inputs[0]); L.new(em.outputs[0], out.inputs[0]); return m
def mat_fill():
    m = bpy.data.materials.new("MAT_Ref_Fill_Toon"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    at = N.new("ShaderNodeVertexColor"); at.layer_name = "FillColor"
    geo = N.new("ShaderNodeNewGeometry"); dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = KEY
    L.new(geo.outputs["Normal"], dot.inputs[0])
    st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = -0.05; L.new(dot.outputs["Value"], st.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.70; L.new(st.outputs[0], mr.inputs["Value"])
    mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1
    L.new(at.outputs["Color"], mu.inputs[6]); L.new(mr.outputs[0], mu.inputs[7])
    em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    L.new(mu.outputs[2], em.inputs[0]); L.new(em.outputs[0], out.inputs[0]); return m
o.data.materials.append(mat_proj()); o.data.materials.append(mat_fill())

# обводка
sc.render.use_freestyle = True; sc.render.line_thickness_mode = "RELATIVE"
vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings
for ls in list(fs.linesets): fs.linesets.remove(ls)
ls = fs.linesets.new("Outer"); ls.select_by_visibility = True
for k in ("select_border", "select_external_contour"): setattr(ls, k, True)               # только внешний контур
for k in ("select_silhouette", "select_crease", "select_contour", "select_material_boundary"): setattr(ls, k, False)
st = bpy.data.linestyles.new("LS_Outer"); ls.linestyle = st; st.color = (0.03, 0.012, 0.012); st.thickness = 4.5; st.caps = "ROUND"

# рендер
w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.30, 0.33, 0.38, 1)
sc.view_settings.view_transform = "Standard"
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.max_bounces = 0; sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 1000, 1000
tg = bpy.data.objects.new("EMP_Target", None); sc.collection.objects.link(tg)
for nm, loc in [("front", (0, -6, 0)), ("q34", (4.2, -4.2, 0.6)), ("side", (6, 0, 0)), ("back", (0, 6, 0))]:
    cd = bpy.data.cameras.new("CAM_" + nm); cd.type = "ORTHO"; cd.ortho_scale = 2.25
    cam = bpy.data.objects.new(cd.name, cd); cam.location = loc; sc.collection.objects.link(cam)
    cam.constraints.new("TRACK_TO").target = tg; sc.camera = cam
    sc.render.filepath = os.path.join(OUT, nm + ".png"); bpy.ops.render.render(write_still=True)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hero_bust_painted.blend"))
for m in o.data.materials:                     # GLB: Principled (текстура / цвет вершин)
    N, L = m.node_tree.nodes, m.node_tree.links
    src = next((n for n in N if n.type in ("TEX_IMAGE", "VERTEX_COLOR")), None)
    for n in list(N):
        if n.type not in ("TEX_IMAGE", "VERTEX_COLOR", "UVMAP"): N.remove(n)
    src = next((n for n in N if n.type in ("TEX_IMAGE", "VERTEX_COLOR")), None)
    pb = N.new("ShaderNodeBsdfPrincipled"); out = N.new("ShaderNodeOutputMaterial"); pb.inputs["Roughness"].default_value = 0.9
    L.new(src.outputs[0], pb.inputs["Base Color"]); L.new(pb.outputs[0], out.inputs[0])
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hero_bust_painted.glb"), export_format="GLB")
