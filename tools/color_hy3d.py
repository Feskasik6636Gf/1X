"""Раскраска бюста героя (модель пользователя, Hunyuan3D, без текстуры) в cel-стиле референса.
Usage: blender -b --python tools/color_hy3d.py -- <in.glb> <outdir> [debug]
- убирает лишнее: длинную «нить» от щеки и «плавник» у левого плеча;
- заглаживает трещины на капюшоне/плечах;
- зоны: волосы (розовые), андеркат, кожа (+ текстура лица), капюшон (красный), куртка (тёмно-синяя);
- toon-материалы как в scenes/char_hero.py + обводка Freestyle; рендер 4 ракурсов + крупный план;
- сохраняет .blend (toon) и .glb (базовые цвета + текстура лица) для других программ."""
import bpy, bmesh, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]; DEBUG = len(argv) > 2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACE_TEX = os.path.join(ROOT, "assets", "textures", "T_Char_Hero_Face_BC.png")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
o = [x for x in sc.objects if x.type == "MESH"][0]; o.name = "SM_Char_Hero_Bust"
o.data.transform(o.matrix_world); o.matrix_world.identity()

# ---------- геометрия лица (по рендеру модели): середина лица x, глаза/рот по z ----------
FX, EYE_Z, MOUTH_Z = 0.12, 0.20, -0.10
K = (EYE_Z - MOUTH_Z) / (1.623 - 1.546)            # масштаб текстуры лица (координаты char_hero) → модель
HAIR_Z = 0.405

bm = bmesh.new(); bm.from_mesh(o.data)
# 1) лишнее
bad = [f for f in bm.faces if any(e.calc_length() > 0.8 for e in f.edges)]           # нить
fin = [f for f in bm.faces if (lambda c: c.x < -0.70 and c.z > -0.64)(f.calc_center_median())]  # плавник
bmesh.ops.delete(bm, geom=list(set(bad + fin)), context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
# 2) трещины на ткани: сглаживание ниже головы
low = [v for v in bm.verts if v.co.z < -0.05 and not v.is_boundary]
for _ in range(14): bmesh.ops.smooth_vert(bm, verts=low, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
print("removed: sliver", len(bad), "fin", len(fin))

# 3) зоны
NY = 0.08                                            # ось шеи/головы по y (середина головы на уровне глаз)
def zone(c):
    r = math.hypot(c.x - FX, c.y - NY)
    if c.z > HAIR_Z + 0.02 * (c.y - NY) / 0.4: return "hair"
    if c.z > 0.30 and r > 0.33 and c.y > NY - 0.05: return "under"     # андеркат над ухом/затылок
    if c.z > -0.02: return "skin"
    if c.z > -0.27 and abs(c.x - FX) < 0.27 and c.y < NY + 0.10: return "skin"   # рот, подбородок, челюсть
    if c.z > -0.30 and r < 0.37 and c.y < NY + 0.12: return "skin"                       # бока челюсти
    if c.z > -0.46 and r < 0.20: return "skin"                       # шея внутри капюшона                         # шея внутри капюшона
    if c.y > NY + 0.10 and c.z < -0.30: return "jacket"              # спина: капюшон только у шеи
    if r < 0.47 and c.z > -0.66: return "hood"                       # красное кольцо вокруг шеи, как в референсе
    return "jacket"
lin = lambda c: tuple(x ** 2.2 for x in c)
KEY = Vector((-0.80, -0.52, 0.30)).normalized(); RIM = Vector((0.75, 0.55, 0.35)).normalized()
def toon(name, lit, shade, tex=None, rim=0.2):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission"); geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = KEY
    L.new(geo.outputs["Normal"], dot.inputs[0])
    mp = N.new("ShaderNodeMapRange"); mp.inputs["From Min"].default_value = -1.0; L.new(dot.outputs["Value"], mp.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    cr.elements[0].color = (*lin(shade), 1); cr.elements[1].position = 0.47; cr.elements[1].color = (*lin(lit), 1)
    L.new(mp.outputs["Result"], ramp.inputs["Fac"]); col = ramp.outputs["Color"]
    if tex:
        ti = N.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(tex); ti.extension = "EXTEND"
        uv = N.new("ShaderNodeUVMap"); L.new(uv.outputs["UV"], ti.inputs["Vector"])
        dv = N.new("ShaderNodeMix"); dv.data_type = "RGBA"; dv.blend_type = "DIVIDE"; dv.inputs["Factor"].default_value = 1
        L.new(col, dv.inputs[6]); dv.inputs[7].default_value = (*lin(lit), 1)
        mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1
        L.new(ti.outputs["Color"], mu.inputs[6]); L.new(dv.outputs[2], mu.inputs[7]); col = mu.outputs[2]
    if rim > 0:
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.62; L.new(lw.outputs["Facing"], st.inputs[0])
        rd = N.new("ShaderNodeVectorMath"); rd.operation = "DOT_PRODUCT"; rd.inputs[1].default_value = RIM; L.new(geo.outputs["Normal"], rd.inputs[0])
        rs = N.new("ShaderNodeMath"); rs.operation = "GREATER_THAN"; rs.inputs[1].default_value = 0.15; L.new(rd.outputs["Value"], rs.inputs[0])
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L.new(st.outputs[0], mm.inputs[0]); L.new(rs.outputs[0], mm.inputs[1])
        k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = rim; L.new(mm.outputs[0], k.inputs[0])
        ad = N.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "SCREEN"
        L.new(k.outputs[0], ad.inputs["Factor"]); L.new(col, ad.inputs[6]); ad.inputs[7].default_value = (*lin((1.0, 0.80, 0.62)), 1); col = ad.outputs[2]
    L.new(col, em.inputs["Color"]); L.new(em.outputs[0], out.inputs["Surface"])
    m["lit"] = lit; return m
PAL = {"hair":   ("MAT_Hair_Toon_Pink", (0.62, 0.46, 0.56), (0.42, 0.27, 0.36), None, 0.15),
       "under":  ("MAT_Hair_Toon_Undercut", (0.30, 0.18, 0.19), (0.20, 0.12, 0.13), None, 0),
       "skin":   ("MAT_Skin_Toon_Face", (0.955, 0.82, 0.72), (0.72, 0.54, 0.56), FACE_TEX, 0.15),
       "hood":   ("MAT_Fabric_Toon_Hood_Red", (0.80, 0.23, 0.25), (0.47, 0.15, 0.18), None, 0.25),
       "jacket": ("MAT_Fabric_Toon_Uniform_Navy", (0.27, 0.25, 0.36), (0.15, 0.14, 0.22), None, 0)}
DBG = {"hair": (1, 0.3, 0.8), "under": (0.1, 0.1, 0.1), "skin": (1, 0.85, 0.7), "hood": (1, 0, 0), "jacket": (0, 0, 1)}
order = list(PAL)
for z in order:
    me = PAL[z]
    o.data.materials.append(toon(me[0], *me[1:]) if not DEBUG else toon("D_" + z, DBG[z], DBG[z], None, 0))
uvl = bm.loops.layers.uv.new("UVMap")
cnt = {z: 0 for z in order}
for f in bm.faces:
    zn = zone(f.calc_center_median()); f.material_index = order.index(zn); cnt[zn] += 1
    f.smooth = zn in ("skin", "hood", "jacket")
    back = f.normal.y > 0.15                          # затылок: без черт лица (чистая кожа из угла текстуры)
    for lp in f.loops:
        if back: lp[uvl].uv = (0.03, 0.97); continue
        c = lp.vert.co; tx = (c.x - FX) / K; tz = 1.623 + (c.z - EYE_Z) / K
        lp[uvl].uv = ((tx + 0.09) / 0.18, (tz - 1.49) / 0.28)
print("zones", cnt, "neck y", round(NY, 3))
bm.to_mesh(o.data); bm.free()

# ткань (капюшон + куртка) — отдельный объект через voxel-remesh: закрывает дыры и трещины модели
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
for f in o.data.polygons: f.select = order[f.material_index] in ("hood", "jacket")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="SELECTED"); bpy.ops.object.mode_set(mode="OBJECT")
cloth = [x for x in sc.objects if x.type == "MESH" and x is not o][0]; cloth.name = "SM_Char_Hero_Bust_Cloth"
bpy.context.view_layer.objects.active = cloth
so = cloth.modifiers.new("THICK", "SOLIDIFY"); so.thickness = 0.04; so.offset = -1
rm = cloth.modifiers.new("REMESH", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.016
sm = cloth.modifiers.new("SMOOTH", "SMOOTH"); sm.factor = 0.8; sm.iterations = 6
for md in list(cloth.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
for f in cloth.data.polygons:
    zc = zone(f.center)
    if f.normal.y > 0.2 and f.center.z < -0.40: zc = "jacket"            # спина низом — только куртка
    f.material_index = order.index("hood" if zc in ("hood", "skin") else "jacket"); f.use_smooth = True

# ---------- проекция кадра конкурента (если задан REF_PROJ="картинка,s,px,pz") ----------
RP = os.environ.get("REF_PROJ")
if RP:
    img_path, S_, PX_, PZ_ = RP.split(","); S_, PX_, PZ_ = float(S_), float(PX_), float(PZ_)
    img = bpy.data.images.load(img_path); IW, IH = img.size
    pm = bpy.data.materials.new("MAT_Ref_Projection")
    if not pm.node_tree: pm.use_nodes = True
    N, L = pm.node_tree.nodes, pm.node_tree.links; N.clear()
    ti = N.new("ShaderNodeTexImage"); ti.image = img; ti.interpolation = "Cubic"
    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = "RefUV"; L.new(uvn.outputs["UV"], ti.inputs["Vector"])
    em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    L.new(ti.outputs["Color"], em.inputs["Color"]); L.new(em.outputs[0], out.inputs["Surface"]); pm["lit"] = (1, 1, 1)
    import numpy as np
    PIX = np.array(img.pixels[:], dtype=np.float32).reshape(IH, IW, 4)     # снизу вверх, linear? — sRGB-байты /255
    def is_bg(px_, py_):
        r, g, b = PIX[IH - 1 - int(py_), int(px_), :3]
        return min(r, g, b) > 0.50 and (r - b) < 0.12                   # светлый серо-голубой фон/стена
    dg = bpy.context.evaluated_depsgraph_get()
    def img_px(c): return PX_ + (c.x - FX) / S_, PZ_ - (c.z - EYE_Z) / S_
    for ob in (o, cloth):
        ob.data.materials.append(pm); pi = len(ob.data.materials) - 1
        bm2 = bmesh.new(); bm2.from_mesh(ob.data); bm2.normal_update()
        ruv = bm2.loops.layers.uv.new("RefUV")
        for f in bm2.faces:
            for lp in f.loops:
                px_, py_ = img_px(lp.vert.co); lp[ruv].uv = (px_ / IW, 1 - py_ / IH)
            c = f.calc_center_median(); px_, py_ = img_px(c)
            if f.normal.y > -0.20: continue                                   # к камере боком/спиной
            if not (2 < px_ < IW - 2 and 2 < py_ < IH - 2): continue          # вне кадра
            if px_ < 300 and py_ > 370: continue                              # там в кадре размытая рука
            if f.material_index != order.index("skin") and (is_bg(px_, py_) or any(is_bg(*img_px(v.co)) for v in f.verts)): continue  # фон по краю силуэта (белки глаз не трогаем)
            hit, loc, *_ = sc.ray_cast(dg, Vector((c.x, -5, c.z)), Vector((0, 1, 0)))
            if hit and (loc - c).length < 0.02: f.material_index = pi
        bm2.to_mesh(ob.data); bm2.free()
        ob.data.uv_layers.active = ob.data.uv_layers["UVMap"] if "UVMap" in ob.data.uv_layers else ob.data.uv_layers[0]
    print("projected", sum(1 for f in o.data.polygons if f.material_index == len(o.data.materials) - 1),
          sum(1 for f in cloth.data.polygons if f.material_index == len(cloth.data.materials) - 1))

# ---------- обводка ----------
sc.render.use_freestyle = True; sc.render.line_thickness_mode = "RELATIVE"
vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings; fs.crease_angle = math.radians(120)
for ls in list(fs.linesets): fs.linesets.remove(ls)
ls = fs.linesets.new("Outer"); ls.select_by_visibility = True
for k in ("select_silhouette", "select_border", "select_external_contour"): setattr(ls, k, True)
for k in ("select_crease", "select_contour", "select_material_boundary"): setattr(ls, k, False)
st = bpy.data.linestyles.new("LS_Outer"); ls.linestyle = st; st.color = lin((0.165, 0.10, 0.10)); st.thickness = 4.0; st.caps = "ROUND"
tm = st.thickness_modifiers.new("taper", "ALONG_STROKE"); tm.mapping = "CURVE"; tm.value_min = 0.5; tm.value_max = 1.0
p = tm.curve.curves[0].points; p[0].location = (0, 0); p[1].location = (1, 0); p.new(0.5, 1.0); tm.curve.update()

# ---------- камеры / рендер ----------
w = bpy.data.worlds.new("World"); sc.world = w
if not w.node_tree: w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.60, 0.66, 1)
sc.view_settings.view_transform = "Standard"
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.max_bounces = 0; sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
tgt = bpy.data.objects.new("EMP_Target", None); tgt.location = (0.08, 0.05, 0.0); sc.collection.objects.link(tgt)
ftg = bpy.data.objects.new("EMP_Face", None); ftg.location = (0.10, 0, 0.12); sc.collection.objects.link(ftg)
views = [("front", (0.08, -5, 0.05), tgt, 85, 2.3), ("q34", (3.4, -3.8, 0.5), tgt, 85, 2.3), ("side", (5, 0.05, 0.05), tgt, 85, 2.3),
         ("back", (0.08, 5, 0.05), tgt, 85, 2.3), ("face", (0.9, -3.0, 0.25), ftg, 85, 1.05)]
for nm, loc, t, lens, osc in views:
    cd = bpy.data.cameras.new("CAM_" + nm); cd.type = "ORTHO"; cd.ortho_scale = osc
    cam = bpy.data.objects.new(cd.name, cd); cam.location = loc; sc.collection.objects.link(cam)
    cam.constraints.new("TRACK_TO").target = t; sc.camera = cam
    sc.render.filepath = os.path.join(OUT, f"{'dbg_' if DEBUG else ''}{nm}.png"); bpy.ops.render.render(write_still=True)
    if DEBUG and nm == "side": break
if not DEBUG:
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hero_bust_toon.blend"))
    for m in o.data.materials:  # (материалы общие у головы и ткани)                     # GLB: простой Principled с цветом/текстурой
        lit = tuple(m["lit"]); N, L = m.node_tree.nodes, m.node_tree.links
        ti = next((n for n in N if n.type == "TEX_IMAGE"), None)
        for n in list(N):
            if n is not ti and n.type != "UVMAP": N.remove(n)
        ti = next((n for n in N if n.type == "TEX_IMAGE"), None)   # ссылки на узлы устаревают после удаления
        out = N.new("ShaderNodeOutputMaterial"); pb = N.new("ShaderNodeBsdfPrincipled")
        pb.inputs["Base Color"].default_value = (*lin(lit), 1); pb.inputs["Roughness"].default_value = 0.8
        if ti: L.new(ti.outputs["Color"], pb.inputs["Base Color"])
        L.new(pb.outputs[0], out.inputs["Surface"])
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hero_bust_colored.glb"), export_format="GLB")
