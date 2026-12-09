"""Персонаж в аниме-стиле (фан-копия героя из референс-ролика), v6: тело — CC0 базовый меш Blender Studio.
Навыки blender-skills: blender-director → character-artist (пропорции ~7 голов, плечи ≈1.4× бёдер)
→ anime-style (cel 2 тона с жёсткой границей, линии) → складки капюшона процедурно
→ materials → lighting (тёплый ключ, сиреневые тени, контровой rim) → rendering (Freestyle-линии).
Имена — references/naming-conventions.md. Шейдинг — эмиссия с фиксированным «ключевым» светом.
Кадры 1–5 — ракурсы (маркеры камер): фронт, 3/4, профиль, спина, крупный план лица."""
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
random.seed(11)

def new_col(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
C_CHAR, C_CAM = new_col("COL_Char_Hero"), new_col("COL_Cameras")
C_HAIR = new_col("COL_Char_Hero_Hair")
C_INK = new_col("COL_Char_Hero_InkStrokes")
def to_col(o, c=C_CHAR):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    c.objects.link(o)

# ================= материалы =================
KEY = Vector((-0.80, -0.52, 0.30)).normalized()   # тёплый ключ спереди-слева-сверху
RIM = Vector((0.75, 0.55, 0.35)).normalized()      # контровой свет сзади-справа
lin = lambda c: tuple(x ** 2.2 for x in c)          # sRGB → linear

def node_mat(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    return m

def toon(name, lit, shade, tex=None, rim=0.22):
    """Cel 2 тона: N·L → ColorRamp(constant). + тёплый rim по краю. Эмиссия."""
    lit_l, shade_l = lin(lit), lin(shade)
    m = node_mat(name); nt = m.node_tree
    N, Lk = nt.nodes, nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission")
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = KEY
    Lk.new(geo.outputs["Normal"], dot.inputs[0])
    mp = N.new("ShaderNodeMapRange"); mp.inputs["From Min"].default_value = -1.0
    Lk.new(dot.outputs["Value"], mp.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    cr.elements[0].position = 0.0; cr.elements[0].color = (*shade_l, 1)
    cr.elements[1].position = 0.47; cr.elements[1].color = (*lit_l, 1)
    Lk.new(mp.outputs["Result"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if tex:
        ti = N.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(tex); ti.extension = "EXTEND"
        uv = N.new("ShaderNodeUVMap"); Lk.new(uv.outputs["UV"], ti.inputs["Vector"])
        div = N.new("ShaderNodeMix"); div.data_type = "RGBA"; div.blend_type = "DIVIDE"; div.inputs["Factor"].default_value = 1.0
        Lk.new(col, div.inputs[6]); div.inputs[7].default_value = (*lit_l, 1)
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
        Lk.new(ti.outputs["Color"], mul.inputs[6]); Lk.new(div.outputs[2], mul.inputs[7])
        col = mul.outputs[2]
    if rim > 0:
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.62
        Lk.new(lw.outputs["Facing"], st.inputs[0])
        rd = N.new("ShaderNodeVectorMath"); rd.operation = "DOT_PRODUCT"; rd.inputs[1].default_value = RIM
        Lk.new(geo.outputs["Normal"], rd.inputs[0])
        rs = N.new("ShaderNodeMath"); rs.operation = "GREATER_THAN"; rs.inputs[1].default_value = 0.15
        Lk.new(rd.outputs["Value"], rs.inputs[0])
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
        Lk.new(st.outputs[0], mm.inputs[0]); Lk.new(rs.outputs[0], mm.inputs[1])
        k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = rim
        Lk.new(mm.outputs[0], k.inputs[0])
        add = N.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "SCREEN"
        Lk.new(k.outputs[0], add.inputs["Factor"]); Lk.new(col, add.inputs[6]); add.inputs[7].default_value = (*lin((1.0, 0.80, 0.62)), 1)
        col = add.outputs[2]
    Lk.new(col, em.inputs["Color"]); Lk.new(em.outputs[0], out.inputs["Surface"])
    return m

M_SKIN  = toon("MAT_Skin_Toon_Peach", (0.97, 0.85, 0.77), (0.79, 0.64, 0.69), rim=0.15)
M_EARIN = toon("MAT_Skin_Toon_EarInner", (0.86, 0.66, 0.64), (0.62, 0.46, 0.58), rim=0)
M_FACE  = toon("MAT_Skin_Toon_Face", (0.97, 0.85, 0.77), (0.79, 0.64, 0.69), tex=FACE_TEX, rim=0.15)
M_HAIR  = toon("MAT_Hair_Toon_Pink", (0.71, 0.54, 0.66), (0.48, 0.33, 0.44), rim=0.15)
M_UNDER = toon("MAT_Hair_Toon_Undercut", (0.23, 0.165, 0.21), (0.15, 0.10, 0.14), rim=0)
M_UNI   = toon("MAT_Fabric_Toon_Uniform_Navy", (0.149, 0.169, 0.271), (0.078, 0.086, 0.157), rim=0)
M_PANTS = toon("MAT_Fabric_Toon_Pants_Navy", (0.135, 0.150, 0.245), (0.070, 0.078, 0.140), rim=0)
M_HOOD  = toon("MAT_Fabric_Toon_Hood_Red", (0.72, 0.15, 0.16), (0.46, 0.10, 0.13), rim=0.25)
M_GOLD  = toon("MAT_Metal_Toon_Button_Gold", (1.0, 0.80, 0.35), (0.70, 0.46, 0.18), rim=0)
M_SILV  = toon("MAT_Metal_Toon_Buckle_Silver", (0.85, 0.86, 0.90), (0.50, 0.52, 0.60), rim=0)
M_SHOE  = toon("MAT_Canvas_Toon_Shoe_Red", (0.72, 0.16, 0.17), (0.45, 0.08, 0.11), rim=0)
M_SOLE  = toon("MAT_Rubber_Toon_Sole_White", (0.96, 0.95, 0.93), (0.70, 0.68, 0.76), rim=0)
M_BELT  = toon("MAT_Leather_Toon_Belt_Black", (0.13, 0.12, 0.14), (0.06, 0.06, 0.08), rim=0)
M_INKS  = node_mat("MAT_Ink_Stroke")
_n = M_INKS.node_tree.nodes; _n.clear(); _o = _n.new("ShaderNodeOutputMaterial"); _e = _n.new("ShaderNodeEmission")
_e.inputs["Color"].default_value = (*lin((0.165, 0.10, 0.10)), 1); M_INKS.node_tree.links.new(_e.outputs[0], _o.inputs[0])

def finish(o, mat, smooth=True):
    if mat and not o.data.materials: o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = smooth
    to_col(o); return o

def obj_from_bm(bm, name):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def skin_mesh(name, pts, edges, radii, subdiv=2):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], edges, [])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    sk = o.modifiers.new("SKIN", "SKIN"); sk.use_smooth_shade = True; sk.branch_smoothing = 0.6
    for i, r in enumerate(radii): o.data.skin_vertices[0].data[i].radius = r
    o.data.skin_vertices[0].data[0].use_root = True
    sd = o.modifiers.new("SUBD", "SUBSURF"); sd.levels = sd.render_levels = subdiv
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="SKIN"); bpy.ops.object.modifier_apply(modifier="SUBD"); o.select_set(False)
    return o

class Skel:
    def __init__(s): s.P, s.E, s.R = [], [], []
    def v(s, p, r, parent=None):
        s.P.append(Vector(p)); s.R.append(r); i = len(s.P) - 1
        if parent is not None: s.E.append((parent, i))
        return i

# ================= тело: базовый меш Blender Studio (CC0) → одежда регионами =================
BASE = os.path.join(ROOT, "assets", "base", "base_body_male_stylized.blend")
if not os.path.exists(BASE): BASE = os.path.join(os.getcwd(), "assets", "base", "base_body_male_stylized.blend")
with bpy.data.libraries.load(BASE) as (_fr, _to): _to.meshes = _fr.meshes[:1]   # в файле один меш
BASE_ME = _to.meshes[0]
EL = Vector((0.29, 0.0, 1.14)); WR = Vector((0.392, 0.011, 0.975)); FD = (WR - EL).normalized()
SH = Vector((0.205, 0.02, 1.375))
def arm(sgn):
    return (Vector((SH.x * sgn, SH.y, SH.z)), Vector((0.313 * sgn, 0.027, 1.154)), Vector((WR.x * sgn, WR.y, WR.z)))
def is_hand(c):
    a = Vector((abs(c.x), c.y, c.z))
    return a.x > 0.25 and (a - EL).dot(FD) > 0.212
def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def region(name, keep, offset, mat=None, smooth_it=0):
    """копия базового тела: только грани keep(center), вершины сдвинуты по нормали на offset(co)."""
    bm = bmesh.new(); bm.from_mesh(BASE_ME)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
    inner = [v for v in bm.verts if not v.is_boundary]
    for _ in range(smooth_it):                                 # ткань без анатомических бугров (край не трогаем)
        bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts: v.co = v.co + v.normal * offset(v.co)
    o = obj_from_bm(bm, name)
    if mat: o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    sub = o.modifiers.new("SUBD", "SUBSURF"); sub.levels = sub.render_levels = 1
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)   # ray_cast штрихов — по итоговой форме
    to_col(o); return o

HEM, PANT_TOP, ANK = 0.872, 0.905, 0.165
def jacket_off(c):
    ax = abs(c.x)
    if ax > 0.215 and c.z < 1.36:                              # рукав: свободный, с манжетой
        t = (Vector((ax, c.y, c.z)) - EL).dot(FD)
        return 0.020 + 0.010 * sstep(0.10, 0.20, t)
    chest = sstep(1.05, 1.30, c.z) * (1 - sstep(1.40, 1.47, c.z))
    return 0.018 + 0.012 * chest + 0.012 * (1 - sstep(HEM, HEM + 0.07, c.z))   # грудь шире, полы чуть расходятся
JACKET_TOP = float(os.environ.get("JACKET_TOP", "1.465"))
NECK_V = float(os.environ.get("JACKET_NECK_V", "9"))   # спереди вырез под капюшон: всё выше этой z при y<0
jacket = region("SM_Char_Hero_Jacket", lambda c: HEM < c.z < JACKET_TOP and not (c.z > NECK_V and c.y < -0.02) and not is_hand(c), jacket_off, M_UNI, smooth_it=8)
def pants_off(c):
    baggy = sstep(0.17, 0.27, c.z) * (1 - sstep(0.80, 0.90, c.z))
    return 0.016 + 0.022 * baggy + 0.010 * (1 - sstep(ANK, ANK + 0.05, c.z))
pants = region("SM_Char_Hero_Pants", lambda c: ANK < c.z < PANT_TOP and not is_hand(c) and abs(c.x) < 0.26, pants_off, M_PANTS, smooth_it=8)
hands = region("SM_Char_Hero_Hands", lambda c: is_hand(c), lambda c: 0.0, M_SKIN)
body = jacket

# обувь: высокие кеды — голенище, носок, тонкая белая подошва, шнуровка
for s in (1, -1):
    x = 0.098 * s
    S = Skel()
    hl = S.v((x, 0.040, 0.068), (0.056, 0.052))
    bl = S.v((x, -0.055, 0.060), (0.060, 0.046), hl)
    S.v((x + 0.004 * s, -0.130, 0.054), (0.054, 0.042), bl)
    an = S.v((x, 0.012, 0.150), (0.064, 0.062), hl)
    S.v((x, 0.010, 0.225), (0.068, 0.066), an)
    shoe = skin_mesh("SM_Char_Hero_Shoe_" + ("L" if s > 0 else "R"), S.P, S.E, S.R)
    finish(shoe, M_SHOE)
    T = Skel()
    a = T.v((x, 0.050, 0.019), (0.058, 0.019)); b = T.v((x, -0.055, 0.018), (0.063, 0.019), a)
    T.v((x + 0.004 * s, -0.160, 0.022), (0.056, 0.021), b)
    sole = skin_mesh("SM_Char_Hero_Sole_" + ("L" if s > 0 else "R"), T.P, T.E, T.R)
    finish(sole, M_SOLE)
    for i, yy in enumerate((-0.010, -0.040, -0.070, 0.020)):
        hit, loc, nrm, *_ = shoe.ray_cast(Vector((x, yy, 0.4)), Vector((0, 0, -1)))
        if hit:
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc + Vector((0, 0, 0.003)))
            lc = bpy.context.object; lc.name = f"SM_Char_Hero_Lace_{'L' if s > 0 else 'R'}_{i+1:02d}"
            lc.scale = (0.050, 0.008, 0.004); lc.rotation_euler = (math.radians(-25), 0, 0)
            finish(lc, M_SOLE, smooth=False)


# ремень: кольцо по сечению штанов (лучи изнутри наружу), видно под краем куртки
NB = 72; bm = bmesh.new(); ringz = []
for zz in (HEM - 0.030, HEM + 0.004):
    row = []
    for j in range(NB):
        a = 2 * math.pi * j / NB; dirv = Vector((math.sin(a), -math.cos(a), 0))
        hit, loc, nrm, *_ = pants.ray_cast(Vector((0, 0.0, zz)), dirv)
        row.append(bm.verts.new((loc if hit else dirv * 0.15 + Vector((0, 0, zz))) + dirv * 0.006))
    ringz.append(row)
for j in range(NB):
    bm.faces.new((ringz[0][j], ringz[0][(j + 1) % NB], ringz[1][(j + 1) % NB], ringz[1][j]))
belt = obj_from_bm(bm, "SM_Char_Hero_Belt")
sol = belt.modifiers.new("THICK", "SOLIDIFY"); sol.thickness = 0.004
finish(belt, M_BELT)
hit, loc, nrm, *_ = belt.ray_cast(Vector((0, -1, HEM - 0.013)), Vector((0, 1, 0)))
bpy.ops.mesh.primitive_cube_add(size=1, location=loc + Vector((0, -0.006, 0)))
bk = bpy.context.object; bk.name = "SM_Char_Hero_Belt_Buckle"; bk.scale = (0.034, 0.008, 0.026)
finish(bk, M_SILV, smooth=False)

# ================= шея и голова =================
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.050, depth=0.16, location=(0, 0.008, 1.48))
neck = bpy.context.object; neck.name = "SM_Char_Hero_Neck"; finish(neck, M_SKIN)

HEAD_C = Vector((0, -0.008, 1.632)); HEAD_S = Vector((0.093, 0.102, 0.122))
def head_shape(p):
    """единичная сфера → голова: широкие скулы, угловатая челюсть, квадратный подбородок."""
    x, y, z = p
    if z < 0:
        t = -z
        if t < 0.30: fx = 1.0                                   # скулы
        elif t < 0.66: fx = 1.0 - (t - 0.30) / 0.36 * 0.13       # прямая щека до угла челюсти
        else: fx = 0.90 - (t - 0.66) / 0.34 * 0.46               # угловатая челюсть к острому подбородку
        x *= fx
        y *= 1 - 0.18 * t ** 1.6
        y -= 0.14 * t ** 2.2
        z *= 0.90
        if t > 0.80: z = -0.72 - (t - 0.80) * 0.35   # короткий плоский подбородок
    else:
        x *= 1 - 0.05 * z
    return Vector((x * HEAD_S.x, y * HEAD_S.y, z * HEAD_S.z)) + HEAD_C

bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=48, radius=1.0)
for vt in bm.verts: vt.co = head_shape(vt.co)
uvl = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for lp in f.loops:
        co = lp.vert.co; lp[uvl].uv = ((co.x + 0.09) / 0.18, (co.z - 1.49) / 0.28)
head = obj_from_bm(bm, "SM_Char_Hero_Head"); finish(head, M_FACE)

for s in (1, -1):  # уши с внутренней прорисовкой
    sfx = "L" if s > 0 else "R"
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1, location=(0.091 * s, 0.014, 1.616))
    ear = bpy.context.object; ear.name = "SM_Char_Hero_Ear_" + sfx; ear.scale = (0.008, 0.020, 0.028)
    ear.rotation_euler = (0, 0, math.radians(-14 * s)); finish(ear, M_SKIN)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=(0.096 * s, 0.012, 1.614))
    ei = bpy.context.object; ei.name = "SM_Char_Hero_Ear_Inner_" + sfx; ei.scale = (0.005, 0.011, 0.017)
    ei.rotation_euler = (0, 0, math.radians(-14 * s)); finish(ei, M_EARIN)

# ================= волосы: объёмная шапка + ~30 крупных изогнутых прядей =================
def hairline(phi):
    c, b = max(0.0, math.cos(phi)), max(0.0, -math.cos(phi))
    return 0.02 + 0.48 * c ** 3 - 0.70 * b ** 1.5
def cap_off(z):
    return 0.010 + 0.040 * max(0.0, z) ** 1.2          # объём растёт к макушке
NU, NV = 256, 120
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
    for iv in range(NV): bm.faces.new((a[iv], b[iv], b[iv + 1], a[iv + 1]))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
cap = obj_from_bm(bm, "SM_Char_Hero_Hair_Cap")
cap.data.materials.append(M_HAIR); cap.data.materials.append(M_UNDER)
for p in cap.data.polygons:
    n = p.center - HEAD_C; n = Vector((n.x / HEAD_S.x, n.y / HEAD_S.y, n.z / HEAD_S.z)).normalized()
    if (n.z < 0.24 and abs(n.x) > 0.78 and -0.30 < n.y < 0.50) or (n.z < -0.05 and n.y > 0.35): p.material_index = 1  # андеркат: узкая полоса над ухом + низ затылка
finish(cap, None); to_col(cap, C_HAIR)

def scalp(theta, phi):
    """точка на поверхности объёма волос: theta от макушки, phi=0 спереди."""
    n = Vector((math.sin(theta) * math.sin(phi), -math.sin(theta) * math.cos(phi), math.cos(theta)))
    return head_shape(n) + (head_shape(n) - HEAD_C).normalized() * cap_off(n.z), (head_shape(n) - HEAD_C).normalized()

def lock(bm, base, dirv, bend, L, w, sides=5, steps=7, flat=0.55):
    """изогнутая прядь-клин: сечение — сплюснутый многоугольник, сужается к кончику."""
    pts = [base + dirv * L * t + bend * L * 0.35 * t * t for t in [i / steps for i in range(steps + 1)]]
    rings = []
    for i, p in enumerate(pts):
        t = i / steps
        T = (pts[min(i + 1, steps)] - pts[max(i - 1, 0)]).normalized()
        Bv = T.cross(Vector((0, 0, 1)) if abs(T.z) < 0.95 else Vector((1, 0, 0))).normalized(); Nv = Bv.cross(T)
        rw = w * (1 - t) ** 0.85
        if i == steps:
            rings.append([bm.verts.new(p)]); break
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append(bm.verts.new(p + Bv * math.cos(a) * rw + Nv * math.sin(a) * rw * flat))
        rings.append(ring)
    for i in range(len(rings) - 2):
        A, C = rings[i], rings[i + 1]
        for k in range(sides): bm.faces.new((A[k], A[(k + 1) % sides], C[(k + 1) % sides], C[k]))
    A, tip = rings[-2], rings[-1][0]
    for k in range(sides): bm.faces.new((A[k], A[(k + 1) % sides], tip))
    bm.faces.new(list(reversed(rings[0])))

bm = bmesh.new(); UP = Vector((0, 0, 1))
def spike(theta, phi, L, w, up=0.55, jit=0.12):
    """крупный шип, растущий от объёма наружу и вверх (веером, как в референсе)."""
    base, nrm = scalp(theta, phi)
    dirv = (nrm * (1 - up) + UP * up + Vector((random.uniform(-jit, jit), random.uniform(-jit, jit), 0))).normalized()
    lock(bm, base - nrm * 0.014, dirv, (UP * 0.15 + nrm * 0.10), L * random.uniform(0.80, 1.15), w * random.uniform(0.9, 1.1), sides=6)
spike(0.0, 0.0, 0.070, 0.034, up=1.0)
for theta, n, L, w, up in ((0.30, 7, 0.070, 0.034, 0.75), (0.62, 12, 0.068, 0.034, 0.50), (0.95, 16, 0.062, 0.032, 0.30),
                          (1.22, 18, 0.052, 0.028, 0.15)):
    for k in range(n):
        phi = 2 * math.pi * (k + 0.5 * (n % 2)) / n + random.uniform(-0.1, 0.1)
        nz = math.cos(theta); fr = math.cos(phi)
        if theta > 0.9 and fr > 0.55: continue                       # спереди — место чёлки
        if theta > 1.1 and abs(math.sin(phi)) > 0.85: L2 = L * 0.6     # над андеркатом короче
        else: L2 = L
        spike(theta, phi, L2, w, up)
for k in range(11):                                                  # чёлка: рваные острые пряди вниз до бровей
    phi = (k - 5) * 0.15 + random.uniform(-0.03, 0.03)
    base, nrm = scalp(math.radians(54), phi)
    horiz = Vector((math.sin(phi), -math.cos(phi), 0))
    dirv = (-UP * 0.80 + horiz * 0.55).normalized()
    L = (0.050 if k % 2 == 0 else 0.038) * (1 - 0.25 * abs(k - 5) / 5)
    lock(bm, base - nrm * 0.010 + UP * 0.012, dirv, horiz * 0.35 + UP * 0.05, L, 0.022, sides=6)
for i in range(70):                                                  # мелкие шипы между крупными
    theta = random.uniform(0.15, 1.15); phi = random.uniform(0, 2 * math.pi)
    if math.cos(phi) > 0.55 and theta > 0.85: continue
    spike(theta, phi, 0.036, 0.020, up=0.4, jit=0.2)
spikes = obj_from_bm(bm, "SM_Char_Hero_Hair_Locks")
finish(spikes, M_HAIR, smooth=True); to_col(spikes, C_HAIR)

# ================= воротник-стойка формы =================
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.062, depth=0.05, location=(0, 0.010, 1.450))
col_ = bpy.context.object; col_.name = "SM_Char_Hero_Collar_Stand"; finish(col_, M_UNI)

# ================= капюшон-шарф: ткань со складками, V на груди =================
def hood_ring(s, phi):
    """s: 0 — нижний край на плечах/груди, 1 — верх у челюсти. phi=0 спереди."""
    front = max(0.0, math.cos(phi)); back = max(0.0, -math.cos(phi))
    rx = 0.150 - 0.088 * s + 0.030 * math.sin(math.pi * s)
    ry = 0.118 - 0.060 * s + 0.026 * math.sin(math.pi * s)
    z = 1.405 + float(os.environ.get('HOOD_RISE', '0.105')) * s - 0.035 * front ** 4 * (1 - s) ** 1.2 + 0.030 * back * s
    fold = 0.010 * (1 - abs(math.sin(4.5 * phi + 1.2 * s))) * math.sin(math.pi * min(1, s * 1.2 + 0.1)) + 0.004 * math.sin(4 * phi + 1.3)
    r = 1 + fold / 0.1
    return Vector((math.sin(phi) * rx * r, -math.cos(phi) * ry * r + 0.012, z + 0.010 * math.sin(6 * phi) * s))
K, M_ = 14, 96
bm = bmesh.new(); rows = []
for k in range(K + 1):
    rows.append([bm.verts.new(hood_ring(k / K, 2 * math.pi * j / M_)) for j in range(M_)])
for k in range(K):
    for j in range(M_):
        bm.faces.new((rows[k][j], rows[k][(j + 1) % M_], rows[k + 1][(j + 1) % M_], rows[k + 1][j]))
hood = obj_from_bm(bm, "SM_Char_Hero_Hood_Scarf")
so = hood.modifiers.new("THICK", "SOLIDIFY"); so.thickness = 0.014; so.offset = 0
finish(hood, M_HOOD); to_col(hood, C_HAIR)   # складки капюшона — тоже внутренние штрихи
# капюшон, лежащий на спине: плоский мешок со складками
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
for vt in bm.verts:
    x, y, z = vt.co
    a = math.atan2(z, x)
    vt.co = Vector((x * 0.100 * (1 + 0.06 * math.sin(7 * a)), 0.035 * y + 0.008 * math.sin(5 * x + 3 * z), z * 0.070))
    vt.co += Vector((0, 0.130, 1.395 - 0.02 * (1 - abs(x))))
hb = obj_from_bm(bm, "SM_Char_Hero_Hood_Back"); finish(hb, M_HOOD)

# ================= пуговицы =================
for i, z in enumerate((1.20, 1.06)):
    hit, loc, nrm, *_ = body.ray_cast(Vector((0.0, -1, z)), Vector((0, 1, 0)))
    if hit:
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.012, depth=0.006, location=loc - Vector((0, 0.002, 0)),
                                            rotation=(math.radians(90), 0, 0))
        b = bpy.context.object; b.name = f"SM_Char_Hero_Button_{i+1:02d}"; finish(b, M_GOLD, smooth=False)

# ================= рисованные складки на одежде (штрихи по поверхности) =================
def surface_stroke(name, obj, pts, width, look=Vector((0, 1, 0)), lift=0.0025):
    """кистевой штрих: точки (x,z) проецируются лучом на поверхность, лента с сужением к концам."""
    hits = []
    for x, z in pts:
        o = Vector((x, 0, z)) - look * 2
        hit, loc, nrm, *_ = obj.ray_cast(o, look)
        if hit: hits.append((loc, nrm))
    if len(hits) < 2: return
    bm = bmesh.new(); L, Rr = [], []
    for i, (p, n) in enumerate(hits):
        t = i / (len(hits) - 1)
        tg = (hits[min(i + 1, len(hits) - 1)][0] - hits[max(i - 1, 0)][0]).normalized()
        sd = tg.cross(n).normalized(); w = width * (0.15 + 0.85 * math.sin(math.pi * t))
        L.append(bm.verts.new(p + n * lift + sd * w / 2)); Rr.append(bm.verts.new(p + n * lift - sd * w / 2))
    for i in range(len(hits) - 1): bm.faces.new((L[i], L[i + 1], Rr[i + 1], Rr[i]))
    o = obj_from_bm(bm, name); o.data.materials.append(M_INKS); to_col(o, C_INK)

def arc(c, a, b, bulge, n=8):
    """дуга от c+a до c+b с прогибом bulge (в плоскости xz)."""
    out = []
    for i in range(n + 1):
        t = i / n; p = c + a * (1 - t) + b * t
        out.append((p.x, p.y + bulge * math.sin(math.pi * t)))
    return out
from mathutils import Vector as V2
FRONT = Vector((0, 1, 0)); BACK = Vector((0, -1, 0))
surface_stroke("INK_Jacket_Placket", jacket, [(0.006, z) for z in [1.40 - i * 0.025 for i in range(20)]], 0.0035)
for s in (1, -1):
    sh, el, wr = arm(s)
    d2 = V2((wr.x - el.x, wr.z - el.z)).normalized(); pr = V2((d2.y, -d2.x)) * s
    e2 = V2((el.x, el.z))
    for k, u in enumerate((-0.035, -0.005, 0.030)):          # складки на сгибе локтя
        c = e2 + d2 * u
        surface_stroke(f"INK_Elbow_{s}_{k}", body, arc(c, pr * 0.05, -pr * 0.02, 0.010 + 0.004 * k), 0.0032 - 0.0006 * k)
    w2 = V2((wr.x, wr.z))
    surface_stroke(f"INK_Cuff_{s}", body, arc(w2 - d2 * 0.045, pr * 0.06, -pr * 0.06, -0.006), 0.0030)
    surface_stroke(f"INK_Armpit_{s}", jacket, [(0.17 * s, 1.24), (0.175 * s, 1.20), (0.170 * s, 1.15)], 0.0028)
    for k in range(3):                                        # диагональные «клинья» на рукаве
        c = V2((sh.x, sh.z)) + (V2((el.x, el.z)) - V2((sh.x, sh.z))) * (0.35 + 0.18 * k)
        surface_stroke(f"INK_Sleeve_{s}_{k}", body, [(c.x - 0.030 * s, c.y + 0.012), (c.x, c.y - 0.004), (c.x + 0.020 * s, c.y - 0.020)], 0.0030)
    for k in range(2):                                        # клинья на бедре
        zz = 0.74 - 0.08 * k
        surface_stroke(f"INK_ThighWedge_{s}_{k}", pants, [(0.140 * s, zz + 0.03), (0.110 * s, zz), (0.080 * s, zz - 0.035)], 0.0030)
    for k, zz in enumerate((0.515, 0.485, 0.455)):           # складки под коленом
        c = V2((0.080 * s, zz))
        surface_stroke(f"INK_Knee_{s}_{k}", pants, arc(c, V2((-0.075, 0.01 * k)), V2((0.06, -0.008)), -0.010 - 0.003 * k), 0.0032)
    for k, xx in enumerate((-0.045, -0.012, 0.030)):         # сборка штанины над ботинком
        surface_stroke(f"INK_PantCuff_{s}_{k}", pants, [(0.085 * s + xx, 0.30), (0.085 * s + xx * 1.1, 0.27), (0.085 * s + xx * 0.9, 0.24)], 0.0028)
    surface_stroke(f"INK_Thigh_{s}", pants, [(0.05 * s, 0.80), (0.07 * s, 0.74), (0.08 * s, 0.68)], 0.0028)
for k, (pts, w) in enumerate((([(-0.11, 1.430), (-0.05, 1.418), (0.02, 1.425), (0.09, 1.445)], 0.0050),   # складки капюшона
                               ([(-0.08, 1.470), (-0.03, 1.458), (0.03, 1.462)], 0.0040),
                               ([(0.05, 1.495), (0.09, 1.470), (0.11, 1.440)], 0.0040))):
    surface_stroke(f"INK_Hood_Fold_{k}", hood, pts, w, lift=0.010)
surface_stroke("INK_Back_Seam", jacket, [(0.0, z) for z in [1.36 - i * 0.03 for i in range(14)]], 0.0030, look=BACK)

# ================= голова крупнее (~1/7 роста): масштаб от подбородка =================
PIV = Vector((0, 0, 1.53)); HM = Matrix.Translation(PIV) @ Matrix.Scale(1.28, 4) @ Matrix.Translation(-PIV)
for o in list(sc.objects):
    if o.type == "MESH" and (o.name.startswith(("SM_Char_Hero_Head", "SM_Char_Hero_Ear", "SM_Char_Hero_Hair"))):
        o.matrix_world = HM @ o.matrix_world

# ================= Freestyle: жирный тёмный контур + тонкие внутренние штрихи =================
sc.render.use_freestyle = True; sc.render.line_thickness_mode = "RELATIVE"
vl = sc.view_layers[0]; vl.use_freestyle = True
fs = vl.freestyle_settings; fs.crease_angle = math.radians(135)
for ls in list(fs.linesets): fs.linesets.remove(ls)
def lineset(name, thick, taper_min, **sel):
    ls = fs.linesets.new(name); ls.select_by_visibility = True
    for k in ("select_silhouette", "select_border", "select_crease", "select_contour", "select_external_contour"):
        setattr(ls, k, sel.get(k, False))
    st = bpy.data.linestyles.new("LS_" + name); ls.linestyle = st
    st.color = lin((0.165, 0.10, 0.10)); st.thickness = thick; st.caps = "ROUND"
    st.chaining = "PLAIN"; st.use_same_object = False
    tm = st.thickness_modifiers.new("taper", "ALONG_STROKE"); tm.mapping = "CURVE"
    tm.value_min = taper_min; tm.value_max = 1.0; tm.blend = "MULTIPLY"   # умножать, а не заменять толщину
    pts = tm.curve.curves[0].points; pts[0].location = (0, 0); pts[1].location = (1, 0); pts.new(0.5, 1.0); tm.curve.update()
    nm = st.geometry_modifiers.new("hand", "PERLIN_NOISE_1D"); nm.frequency = 6; nm.amplitude = 0.5
    return ls
lo = lineset("Outer", 13.0, 0.55, select_silhouette=True, select_border=True, select_external_contour=True, select_contour=True)
lo.select_by_collection = True; lo.collection = C_INK; lo.collection_negation = "EXCLUSIVE"
li = lineset("Inner", 2.6, 0.3, select_crease=True)
li.select_by_collection = True; li.collection = C_HAIR   # внутренние штрихи только в волосах

# ================= окружение / камеры =================
w = bpy.data.worlds.new("World"); sc.world = w
if not w.node_tree: w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.60, 0.66, 1)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.34, fill_type="NGON", location=(0, -0.02, 0.001))
shb = bpy.context.object; shb.name = "SM_Env_Shadow_Blob"; shb.scale.y = 0.6
ms = node_mat("MAT_Shadow_Blob")
ms.node_tree.nodes.clear(); o_ = ms.node_tree.nodes.new("ShaderNodeOutputMaterial")
e_ = ms.node_tree.nodes.new("ShaderNodeEmission"); e_.inputs["Color"].default_value = (0.42, 0.44, 0.52, 1)
ms.node_tree.links.new(e_.outputs[0], o_.inputs[0]); shb.data.materials.append(ms); to_col(shb)

target = bpy.data.objects.new("EMP_Cam_Target", None); target.location = (0, 0, 0.98); C_CAM.objects.link(target)
face_t = bpy.data.objects.new("EMP_Cam_Face", None); face_t.location = (0, 0, 1.67); C_CAM.objects.link(face_t)
views = [("Front", (0, -3.3, 1.0), target, 50), ("ThreeQuarter", (2.1, -2.6, 1.15), target, 50),
         ("Side", (3.3, 0, 1.0), target, 50), ("Back", (0, 3.3, 1.0), target, 50),
         ("Face", (0.32, -1.20, 1.63), face_t, 85)]
for i, (nm, loc, tgt, lens) in enumerate(views):
    cd = bpy.data.cameras.new(f"CAM_Hero_{nm}_01"); cd.lens = lens
    cam = bpy.data.objects.new(cd.name, cd); cam.location = loc; C_CAM.objects.link(cam)
    cam.constraints.new("TRACK_TO").target = tgt
    mk = sc.timeline_markers.new(nm, frame=i + 1); mk.camera = cam
    if i == 0: sc.camera = cam

sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 16
print("[char_hero] objects:", len(sc.objects), "tris≈", sum(len(o.data.polygons) for o in sc.objects if o.type == "MESH"))
