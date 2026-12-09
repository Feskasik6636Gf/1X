"""Персонаж в аниме-стиле (фан-копия героя из референс-ролика): 3D + cel-shading + обводка.
Навыки blender-skills: blender-director → character-artist (пропорции) → anime-style (cel-ramp 2–3 тона,
inverted hull) → materials → lighting → rendering. Имена по references/naming-conventions.md.
Шейдинг — эмиссия с фиксированным «ключевым» светом: одинаково выглядит в Cycles и EEVEE.
Кадры 1–5 — разные ракурсы (маркеры камер): фронт, 3/4, профиль, спина, крупный план."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in dir() else os.getcwd()
FACE_TEX = os.path.join(ROOT, "assets", "textures", "T_Char_Hero_Face_BC.png")
if not os.path.exists(FACE_TEX):
    FACE_TEX = os.path.join(os.getcwd(), "assets", "textures", "T_Char_Hero_Face_BC.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1080, 1350
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, 5
sc.view_settings.view_transform = "Standard"
sc.render.film_transparent = False
random.seed(7)

def new_col(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
C_CHAR, C_CAM = new_col("COL_Char_Hero"), new_col("COL_Cameras")

def to_col(o, c=C_CHAR):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    c.objects.link(o)

# ---------- материалы ----------
KEY = Vector((-0.55, -0.75, 0.75)).normalized()  # направление на ключевой свет

def toon(name, lit, shade, tex=None, deep=None):
    """Cel-шейдер: N·L → ColorRamp(constant) → цвет → эмиссия. 2–3 тона (anime-style MUST)."""
    lin = lambda c: tuple(x ** 2.2 for x in c)
    lit, shade = lin(lit), lin(shade); deep = lin(deep) if deep else None
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = KEY
    Lk.new(geo.outputs["Normal"], dot.inputs[0])
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    deep = deep or tuple(c * 0.75 for c in shade)
    cr.elements[0].position = 0.0; cr.elements[0].color = (*deep, 1)
    cr.elements[1].position = 0.30; cr.elements[1].color = (*shade, 1)
    e = cr.elements.new(0.47); e.color = (*lit, 1)
    # dot ∈[-1,1] → [0,1]
    mp = N.new("ShaderNodeMapRange"); mp.inputs["From Min"].default_value = -1.0
    Lk.new(dot.outputs["Value"], mp.inputs["Value"]); Lk.new(mp.outputs["Result"], ramp.inputs["Fac"])
    # мягкий «живописный» градиент поверх ступеней (как в референсе)
    sm = N.new("ShaderNodeMapRange"); sm.interpolation_type = "SMOOTHSTEP"
    sm.inputs["From Min"].default_value = -0.4; sm.inputs["To Min"].default_value = 0.86; sm.inputs["To Max"].default_value = 1.06
    Lk.new(dot.outputs["Value"], sm.inputs["Value"])
    grad = N.new("ShaderNodeMix"); grad.data_type = "RGBA"; grad.blend_type = "MULTIPLY"; grad.inputs["Factor"].default_value = 1.0
    Lk.new(ramp.outputs["Color"], grad.inputs[6]); Lk.new(sm.outputs["Result"], grad.inputs[7])
    col = grad.outputs[2]
    if tex:
        ti = N.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(tex)
        ti.extension = "EXTEND"
        uv = N.new("ShaderNodeUVMap"); Lk.new(uv.outputs["UV"], ti.inputs["Vector"])
        # тон кожи берём из текстуры, свет/тень — множителем
        lum = N.new("ShaderNodeMix"); lum.data_type = "RGBA"; lum.blend_type = "DIVIDE"
        lum.inputs["Factor"].default_value = 1.0
        Lk.new(grad.outputs[2], lum.inputs[6]); lum.inputs[7].default_value = (*lit, 1)
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        Lk.new(ti.outputs["Color"], mul.inputs[6]); Lk.new(lum.outputs[2], mul.inputs[7])
        col = mul.outputs[2]
    Lk.new(col, em.inputs["Color"]); Lk.new(em.outputs[0], out.inputs["Surface"])
    return m

def outline_mat():
    m = bpy.data.materials.new("MAT_Outline_Ink"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.11, 0.06, 0.06, 1)
    tr = N.new("ShaderNodeBsdfTransparent")
    geo = N.new("ShaderNodeNewGeometry")
    mix = N.new("ShaderNodeMixShader")
    Lk.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    Lk.new(em.outputs[0], mix.inputs[1]); Lk.new(tr.outputs[0], mix.inputs[2])
    Lk.new(mix.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = True
    return m

M_SKIN = toon("MAT_Skin_Toon_Peach", (0.97, 0.85, 0.77), (0.76, 0.60, 0.66), deep=(0.58, 0.44, 0.54))
M_FACE = toon("MAT_Skin_Toon_Face", (0.97, 0.85, 0.77), (0.76, 0.60, 0.66), tex=FACE_TEX, deep=(0.62, 0.47, 0.56))
M_HAIR = toon("MAT_Hair_Toon_Pink", (0.76, 0.56, 0.69), (0.52, 0.36, 0.52), deep=(0.36, 0.23, 0.38))
M_UNDER = toon("MAT_Hair_Toon_Undercut", (0.24, 0.17, 0.19), (0.15, 0.10, 0.13))
M_UNI = toon("MAT_Fabric_Toon_Uniform_Navy", (0.21, 0.23, 0.42), (0.13, 0.14, 0.29), deep=(0.09, 0.09, 0.20))
M_PANTS = toon("MAT_Fabric_Toon_Pants_Navy", (0.14, 0.16, 0.30), (0.08, 0.09, 0.19), deep=(0.05, 0.05, 0.13))
M_HOOD = toon("MAT_Fabric_Toon_Hood_Red", (0.85, 0.20, 0.18), (0.58, 0.10, 0.16), deep=(0.40, 0.06, 0.12))
M_GOLD = toon("MAT_Metal_Toon_Button_Gold", (1.0, 0.80, 0.35), (0.72, 0.48, 0.18))
M_SHOE = toon("MAT_Leather_Toon_Shoe_Red", (0.82, 0.14, 0.14), (0.55, 0.06, 0.09))
M_SOLE = toon("MAT_Rubber_Toon_Sole_White", (0.96, 0.95, 0.93), (0.72, 0.72, 0.78))
M_BELT = toon("MAT_Leather_Toon_Belt_Black", (0.12, 0.11, 0.13), (0.06, 0.06, 0.08))
M_INK = outline_mat()

def add_outline(o, thick=0.0045):
    return o  # v2: все линии рисует Freestyle (hull перекрывал бы внутренние штрихи)
    """Inverted hull (anime-style): solidify наружу + флип нормалей, материал-обводка."""
    o.data.materials.append(M_INK)
    sol = o.modifiers.new("OUTLINE", "SOLIDIFY")
    sol.thickness = thick; sol.offset = 1.0; sol.use_flip_normals = True; sol.use_rim = False
    sol.material_offset = len(o.data.materials) - 1
    return o

def finish(o, mat, outline=True, smooth=True, thick=0.0045):
    if mat and not o.data.materials: o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if outline: add_outline(o, thick)
    to_col(o); return o

# ---------- тело (skin modifier по скелету точек) ----------
def skin_mesh(name, pts, edges, radii, subdiv=2):
    me = bpy.data.meshes.new(name); me.from_pydata(pts, edges, [])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    sk = o.modifiers.new("SKIN", "SKIN"); sk.use_smooth_shade = True; sk.branch_smoothing = 0.4
    for i, r in enumerate(radii):
        o.data.skin_vertices[0].data[i].radius = r
    o.data.skin_vertices[0].data[0].use_root = True
    sd = o.modifiers.new("SUBD", "SUBSURF"); sd.levels = sd.render_levels = subdiv
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="SKIN"); bpy.ops.object.modifier_apply(modifier="SUBD")
    o.select_set(False)
    return o

def arm_pts(s):
    sh, el, wr = Vector((0.205 * s, 0.0, 1.385)), Vector((0.315 * s, 0.015, 1.145)), Vector((0.395 * s, -0.005, 0.925))
    return sh, el, wr

# туловище + рукава + штанины одним мешем
P, E, R = [], [], []
def v(p, r):
    P.append(tuple(p)); R.append(r); return len(P) - 1
pel = v((0, 0, 0.90), (0.155, 0.105))
wai = v((0, 0, 1.04), (0.150, 0.100)); E.append((pel, wai))
che = v((0, 0, 1.22), (0.180, 0.112)); E.append((wai, che))
upc = v((0, 0, 1.345), (0.182, 0.100)); E.append((che, upc))
nb = v((0, 0.005, 1.425), (0.075, 0.07)); E.append((upc, nb))
for s in (1, -1):
    sh, el, wr = arm_pts(s)
    a = v(sh, (0.078, 0.078)); E.append((upc, a))
    b = v(el, (0.064, 0.064)); E.append((a, b))
    c = v(wr, (0.058, 0.058)); E.append((b, c))
    h = v((0.085 * s, 0, 0.84), (0.092, 0.092)); E.append((pel, h))
    k = v((0.10 * s, -0.005, 0.48), (0.080, 0.080)); E.append((h, k))
    an = v((0.11 * s, 0.0, 0.12), (0.074, 0.074)); E.append((k, an))
body = skin_mesh("SM_Char_Hero_Body", P, E, R)
body.data.materials.append(M_UNI); body.data.materials.append(M_PANTS)
for p in body.data.polygons:
    if p.center.z < 0.83 and abs(p.center.x) < 0.25: p.material_index = 1
finish(body, None)

# кисти рук (варежка + большой палец)
for s in (1, -1):
    sh, el, wr = arm_pts(s)
    d = (wr - el).normalized()
    side = Vector((0, -1, 0))
    w0 = wr + d * 0.015; palm = wr + d * 0.085; tip = wr + d * 0.17
    th = wr + d * 0.05 + side * 0.035 + Vector((-0.012 * s, 0, 0)); tht = th + d * 0.04 + side * 0.01
    hand = skin_mesh("SM_Char_Hero_Hand_" + ("L" if s > 0 else "R"),
                     [w0, palm, tip, th, tht], [(0, 1), (1, 2), (0, 3), (3, 4)],
                     [(0.034, 0.034), (0.026, 0.050), (0.019, 0.044), (0.016, 0.016), (0.013, 0.013)], subdiv=2)
    finish(hand, M_SKIN, thick=0.003)

# обувь: красные кроссовки + белая подошва
for s in (1, -1):
    shoe = skin_mesh("SM_Char_Hero_Shoe_" + ("L" if s > 0 else "R"),
                     [(0.11 * s, 0.04, 0.075), (0.11 * s, -0.04, 0.065), (0.115 * s, -0.14, 0.05)], [(0, 1), (1, 2)],
                     [(0.062, 0.058), (0.064, 0.052), (0.055, 0.040)], subdiv=2)
    finish(shoe, M_SHOE, thick=0.0035)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.112 * s, -0.045, 0.015))
    sole = bpy.context.object; sole.name = "SM_Char_Hero_Sole_" + ("L" if s > 0 else "R")
    sole.scale = (0.112, 0.27, 0.032)
    bv = sole.modifiers.new("BEVEL", "BEVEL"); bv.width = 0.008; bv.segments = 3
    finish(sole, M_SOLE, smooth=False, thick=0.003)

# ремень
bpy.ops.mesh.primitive_torus_add(location=(0, 0.0, 0.875), major_radius=1, minor_radius=0.12)
belt = bpy.context.object; belt.name = "SM_Char_Hero_Belt"; belt.scale = (0.158, 0.110, 0.14)
finish(belt, M_BELT, thick=0.003)

# ---------- шея и голова ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.042, depth=0.12, location=(0, 0.008, 1.50))
neck = bpy.context.object; neck.name = "SM_Char_Hero_Neck"; finish(neck, M_SKIN, thick=0.003)

HEAD_C = Vector((0, -0.008, 1.632)); HEAD_S = Vector((0.090, 0.102, 0.126))
def head_shape(p):
    """единичная сфера → аниме-голова: сужение челюсти к подбородку, плоские виски."""
    x, y, z = p
    if z < 0:
        z *= 0.90  # короче челюсть
        t = -z / 0.90
        x *= 1 - 0.30 * t ** 2.0
        y *= 1 - 0.22 * t ** 1.4
        y -= 0.12 * t ** 2  # подбородок чуть вперёд
    else:
        x *= 1 - 0.06 * z
    return Vector((x * HEAD_S.x, y * HEAD_S.y, z * HEAD_S.z)) + HEAD_C

bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.0)
for vtx in bm.verts: vtx.co = head_shape(vtx.co)
uvl = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for lp in f.loops:
        co = lp.vert.co
        lp[uvl].uv = ((co.x + 0.09) / 0.18, (co.z - 1.49) / 0.28)
me = bpy.data.meshes.new("SM_Char_Hero_Head"); bm.to_mesh(me); bm.free()
head = bpy.data.objects.new("SM_Char_Hero_Head", me); sc.collection.objects.link(head)
finish(head, M_FACE, thick=0.0035)

for s in (1, -1):  # уши
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=(0.085 * s, 0.012, 1.618))
    ear = bpy.context.object; ear.name = "SM_Char_Hero_Ear_" + ("L" if s > 0 else "R"); ear.scale = (0.010, 0.020, 0.028)
    ear.rotation_euler = (0, 0, math.radians(-12 * s)); finish(ear, M_SKIN, thick=0.0025)

# ---------- волосы: шапка (андеркат) + колючие пряди ----------
def hair_dir_ok(n):
    return n.z > 0.32 - 0.25 * max(0.0, n.y)  # спереди линия волос выше, сзади ниже

def hairline(phi):  # phi=0 — спереди; гладкая линия волос
    c, b = max(0.0, math.cos(phi)), max(0.0, -math.cos(phi))
    saw = abs(((phi / (2 * math.pi) * 34) % 1.0) - 0.5) * 2  # зубцы чёлки
    return -0.10 + 0.56 * c ** 1.5 - 0.65 * b - 0.13 * c ** 2 * (1 - saw) ** 1.5
def cap_off(z):
    return 0.006 + 0.030 * max(0.0, z) ** 1.6
NU, NV = 128, 40
bm = bmesh.new(); grid = []
for iu in range(NU):
    phi = 2 * math.pi * iu / NU; zh = hairline(phi); row = []
    for iv in range(NV + 1):
        z = zh + (0.999 - zh) * (iv / NV) ** 0.9
        r = math.sqrt(max(0.0, 1 - z * z)); n = Vector((math.sin(phi) * r, -math.cos(phi) * r, z))
        row.append(bm.verts.new(head_shape(n) + (head_shape(n) - HEAD_C).normalized() * cap_off(z)))
    grid.append(row)
for iu in range(NU):
    a, b = grid[iu], grid[(iu + 1) % NU]
    for iv in range(NV):
        bm.faces.new((a[iv], b[iv], b[iv + 1], a[iv + 1]))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
me = bpy.data.meshes.new("SM_Char_Hero_Hair_Cap"); bm.to_mesh(me); bm.free()
cap = bpy.data.objects.new("SM_Char_Hero_Hair_Cap", me); sc.collection.objects.link(cap)
cap.data.materials.append(M_HAIR); cap.data.materials.append(M_UNDER)
for p in cap.data.polygons:
    n = (p.center - HEAD_C); n = Vector((n.x / HEAD_S.x, n.y / HEAD_S.y, n.z / HEAD_S.z))
    if n.z < 0.30: p.material_index = 1  # тёмный андеркат по бокам и сзади
finish(cap, None, thick=0.003)

bm = bmesh.new()
gold = math.pi * (3 - math.sqrt(5)); N_S = 520
for i in range(N_S):
    z = 1 - (i / (N_S - 1)) * 1.1
    if z < 0.26: break
    rr = math.sqrt(max(0, 1 - z * z)); th = gold * i
    n = Vector((math.cos(th) * rr, math.sin(th) * rr, z))
    if n.y < -0.40 and n.z < 0.47: continue  # открытый лоб
    base = head_shape(n * 0.97) + (head_shape(n) - HEAD_C).normalized() * cap_off(n.z)
    outward = (base - HEAD_C).normalized()
    up = Vector((0, 0, 1))
    # сверху — вверх, на висках — наружу (широкий круглый силуэт как в референсе)
    w_out = 0.25 + 0.95 * (1 - z)
    dirv = (outward * w_out + up * (0.55 + 0.45 * z) + Vector((0, 0.08, 0))).normalized()
    dirv = (dirv + Vector((random.uniform(-.16, .16), random.uniform(-.10, .10), random.uniform(-.04, .08)))).normalized()
    length = random.uniform(0.040, 0.070) * (1.15 - 0.35 * z)
    rad = random.uniform(0.013, 0.020)
    mat = dirv.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=random.choice((4, 5)), radius1=rad, radius2=0.0, depth=length,
                          matrix=Matrix.Translation(base + dirv * length * 0.45) @ mat)
# чёлка: ряд прядей по линии волос, закрывает край шапки, торчит вверх-вперёд
for j in range(13):
    t = -1 + 2 * j / 12
    ang = t * 1.05
    n = Vector((math.sin(ang) * 0.82, -math.cos(ang) * 0.82, 0.55 + 0.06 * abs(t))).normalized()
    base = head_shape(n * 0.99)
    dirv = (Vector((0.35 * math.sin(ang), -0.42, 0.85)) + Vector((random.uniform(-.1, .1), 0, 0))).normalized()
    length = random.uniform(0.05, 0.075); rad = random.uniform(0.017, 0.022)
    mat = dirv.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=rad, radius2=0.0, depth=length,
                          matrix=Matrix.Translation(base + dirv * length * 0.38) @ mat)
    if j % 2 == 0 and abs(t) < 0.85:
        d2 = (Vector((0.5 * math.sin(ang), -0.85, -0.25)) + Vector((random.uniform(-.15, .15), 0, random.uniform(-.1, .1)))).normalized()
        l2 = random.uniform(0.030, 0.045)
        m2 = d2.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.016, radius2=0.0, depth=l2,
                              matrix=Matrix.Translation(base + Vector((0, 0.004, 0.006)) + d2 * l2 * 0.4) @ m2)
me = bpy.data.meshes.new("SM_Char_Hero_Hair_Spikes"); bm.to_mesh(me); bm.free()
spikes = bpy.data.objects.new("SM_Char_Hero_Hair_Spikes", me); sc.collection.objects.link(spikes)
finish(spikes, M_HAIR, smooth=False, thick=0.003)

# ---------- капюшон-«шарф» вокруг шеи ----------
bm = bmesh.new()
bmesh.ops.create_circle(bm, segments=1, radius=1)  # заглушка, ниже заменим
bm.free()
bpy.ops.mesh.primitive_torus_add(location=(0, 0.012, 1.445), major_radius=0.076, minor_radius=0.042,
                                 major_segments=48, minor_segments=16)
hood = bpy.context.object; hood.name = "SM_Char_Hero_Hood_Collar"
hood.scale = (1.16, 1.10, 1.2)
for vt in hood.data.vertices:  # складки ткани и подъём сзади
    a = math.atan2(vt.co.y, vt.co.x)
    k = 1 + 0.025 * math.sin(a * 7 + 1.0) + 0.015 * math.sin(a * 3)
    vt.co.x *= k; vt.co.y *= k
    vt.co.z += 0.008 * math.sin(a * 5) + 0.03 * max(0, vt.co.y / 0.1)
finish(hood, M_HOOD, thick=0.004)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(0, 0.10, 1.40))
hb = bpy.context.object; hb.name = "SM_Char_Hero_Hood_Back"; hb.scale = (0.12, 0.06, 0.08)
finish(hb, M_HOOD, thick=0.004)

# ---------- пуговицы: лучом на поверхность куртки ----------
dg = bpy.context.evaluated_depsgraph_get()
for i, z in enumerate((1.30, 1.18, 1.06)):
    hit, loc, nrm, *_ = body.ray_cast(Vector((0.035, -1, z)), Vector((0, 1, 0)))
    if hit:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.011, location=loc - Vector((0, 0.004, 0)))
        b = bpy.context.object; b.name = f"SM_Char_Hero_Button_{i+1:02d}"; b.scale.y = 0.6
        finish(b, M_GOLD, thick=0.002)

# ---------- нос (объёмный: даёт тень на одной стороне, как в рисовке) ----------
def face_front(z):
    zu = (z - HEAD_C.z) / HEAD_S.z
    return head_shape(Vector((0.0, -math.sqrt(max(0.0, 1 - zu * zu)), zu)))
top, mid, tip = face_front(1.612), face_front(1.592), face_front(1.578)
verts = [top + Vector((0, 0.002, 0)), tip + Vector((0, -0.0075, 0.001)),
         tip + Vector((0.0062, 0.001, -0.002)), tip + Vector((-0.0062, 0.001, -0.002)),
         mid + Vector((0.006, 0.002, 0)), mid + Vector((-0.006, 0.002, 0))]
faces = [(0, 1, 4), (0, 5, 1), (1, 2, 4), (1, 5, 3), (1, 3, 2)]
me = bpy.data.meshes.new("SM_Char_Hero_Nose"); me.from_pydata(verts, [], faces); me.update()
nose = bpy.data.objects.new("SM_Char_Hero_Nose", me); sc.collection.objects.link(nose)
finish(nose, M_SKIN, smooth=False)

# ---------- Freestyle: рисованная обводка разной толщины ----------
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "RELATIVE"
vl = sc.view_layers[0]; vl.use_freestyle = True
fs = vl.freestyle_settings; fs.crease_angle = math.radians(128)
for ls in list(fs.linesets): fs.linesets.remove(ls)
def lineset(name, thick, **sel):
    ls = fs.linesets.new(name); ls.select_by_visibility = True
    for k in ("select_silhouette", "select_border", "select_crease", "select_contour", "select_external_contour"):
        setattr(ls, k, sel.get(k, False))
    st = bpy.data.linestyles.new("LS_" + name); ls.linestyle = st
    st.color = (0.17, 0.09, 0.09); st.thickness = thick; st.caps = "ROUND"
    st.chaining = "PLAIN"; st.use_same_object = False
    tm = st.thickness_modifiers.new("taper", "ALONG_STROKE")
    tm.mapping = "CURVE"; tm.value_min = 0.35; tm.value_max = 1.0
    cm = tm.curve; pts = cm.curves[0].points
    pts[0].location = (0, 0.35); pts[1].location = (1, 0.35); pts.new(0.5, 1.0); cm.update()
    nm = st.geometry_modifiers.new("hand", "PERLIN_NOISE_1D"); nm.frequency = 8; nm.amplitude = 0.6
    return ls
lineset("Outer", 3.4, select_silhouette=True, select_border=True, select_external_contour=True, select_contour=True)
lineset("Inner", 1.7, select_crease=True)

# ---------- окружение / камеры ----------
w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.60, 0.66, 1)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.32, fill_type="NGON", location=(0, -0.02, 0.001))
sh = bpy.context.object; sh.name = "SM_Env_Shadow_Blob"
ms = bpy.data.materials.new("MAT_Shadow_Blob"); ms.use_nodes = True
ms.node_tree.nodes.clear(); o_ = ms.node_tree.nodes.new("ShaderNodeOutputMaterial")
e_ = ms.node_tree.nodes.new("ShaderNodeEmission"); e_.inputs["Color"].default_value = (0.62, 0.63, 0.70, 1)
ms.node_tree.links.new(e_.outputs[0], o_.inputs[0]); sh.data.materials.append(ms); sh.scale.y = 0.6; to_col(sh)

target = bpy.data.objects.new("EMP_Cam_Target", None); target.location = (0, 0, 0.95); C_CAM.objects.link(target)
face_t = bpy.data.objects.new("EMP_Cam_Face", None); face_t.location = (0, 0, 1.64); C_CAM.objects.link(face_t)
views = [("Front", (0, -3.3, 1.0), target, 50), ("ThreeQuarter", (2.1, -2.6, 1.15), target, 50),
         ("Side", (3.3, 0, 1.0), target, 50), ("Back", (0, 3.3, 1.0), target, 50),
         ("Face", (0.28, -1.05, 1.60), face_t, 85)]
for i, (nm, loc, tgt, lens) in enumerate(views):
    cd = bpy.data.cameras.new(f"CAM_Hero_{nm}_01"); cd.lens = lens
    cam = bpy.data.objects.new(cd.name, cd); cam.location = loc; C_CAM.objects.link(cam)
    tc = cam.constraints.new("TRACK_TO"); tc.target = tgt
    mk = sc.timeline_markers.new(nm, frame=i + 1); mk.camera = cam
    if i == 0: sc.camera = cam

sc.render.engine = "CYCLES"
sc.cycles.samples = 16
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0
sc.cycles.transparent_max_bounces = 16
print("[char_hero] objects:", len(sc.objects), "tris≈", sum(len(o.data.polygons) for o in sc.objects if o.type == "MESH"))
