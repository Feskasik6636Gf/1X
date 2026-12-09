"""Герой v8: голова построена С НУЛЯ по замерам модели пользователя (assets/analysis/head_profile.json):
форма черепа/лица — гладкая поверхность по радиальному профилю (симметризована и сглажена),
волосы — объём по профилю + процедурные острые пряди, лицо — нарисованная текстура по ориентирам кадра,
уши — процедурные. Туловище, капюшон, шея — из scenes/char_hero.py (v6)."""
import bpy, bmesh, os, math, json, random
from mathutils import Vector, Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in dir() else os.getcwd()
os.environ.setdefault("HOOD_RISE", "0.135")
exec(open(os.path.join(ROOT, "scenes", "char_hero.py"), encoding="utf-8").read())
for o in list(sc.objects):                                   # старая процедурная голова не нужна
    if o.name.startswith(("SM_Char_Hero_Head", "SM_Char_Hero_Ear", "SM_Char_Hero_Hair")): bpy.data.objects.remove(o, do_unlink=True)

# ---- правки судьи (раунд 5): тёплая тень, розовые волосы, оранжево-красный капюшон, жирная коричневая обводка ----
def recolor(m, lit, shade, pos=None):
    for n in m.node_tree.nodes:
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color = (*lin(shade), 1); n.color_ramp.elements[1].color = (*lin(lit), 1)
            if pos is not None: n.color_ramp.elements[1].position = pos
SKIN_LIT, SKIN_SH = (0.97, 0.85, 0.77), (0.86, 0.66, 0.63)
recolor(M_SKIN, SKIN_LIT, SKIN_SH, 0.40)
recolor(M_HAIR, (0.87, 0.58, 0.70), (0.62, 0.37, 0.52))
recolor(M_UNDER, (0.29, 0.19, 0.25), (0.21, 0.13, 0.18))
recolor(M_HOOD, (0.84, 0.27, 0.18), (0.58, 0.14, 0.12))
for nm_, th_ in (("Outer", 4.0), ("Inner", 1.8)):
    ls_ = fs.linesets.get(nm_)
    if ls_: ls_.linestyle.thickness = th_; ls_.linestyle.color = lin((0.16, 0.10, 0.13))

import numpy as np
D = json.load(open(os.path.join(ROOT, "assets", "analysis", "head_profile.json")))
CEN = Vector(D["center"]); TH = np.radians(D["theta_deg"]); PH = np.radians(D["phi_deg"]); LM = D["landmarks_bust"]
R = np.array(D["r_first"], float)
R = 0.5 * (R + R[:, (-np.arange(R.shape[1])) % R.shape[1]])          # симметрия лево/право
def blur(A, s_t, s_p):                                               # гауссово сглаживание по θ и φ (φ — по кругу)
    def k(s): x = np.arange(-3 * int(math.ceil(s)), 3 * int(math.ceil(s)) + 1); w = np.exp(-x * x / (2 * s * s)); return w / w.sum()
    kt, kp = k(s_t), k(s_p); B = np.apply_along_axis(lambda r: np.convolve(np.r_[r[-len(kp):], r, r[:len(kp)]], kp, "same")[len(kp):-len(kp)], 1, A)
    return np.apply_along_axis(lambda c: np.convolve(np.pad(c, len(kt), mode="edge"), kt, "same")[len(kt):-len(kt)], 0, B)
R_face = blur(R, 0.8, 0.8); R_hair = blur(R, 2.2, 2.5)
def radius(t, p, hair):
    A = R_hair if hair else R_face
    ti = np.interp(t, TH, np.arange(len(TH))); pi_ = (p % (2 * math.pi)) / (2 * math.pi) * len(PH)
    i0, j0 = int(ti), int(pi_) % len(PH); i1, j1 = min(i0 + 1, len(TH) - 1), (j0 + 1) % len(PH); ft, fp = ti - int(ti), pi_ - int(pi_)
    return (A[i0, j0] * (1 - ft) * (1 - fp) + A[i1, j0] * ft * (1 - fp) + A[i0, j1] * (1 - ft) * fp + A[i1, j1] * ft * fp)
def hairline(p):                                                     # граница волос (cosθ): лоб выше, затылок ниже
    f, b = max(0.0, math.cos(p)), max(0.0, -math.cos(p))
    return 0.27 + 0.20 * f * f - 0.24 * b * b
def dirv(t, p): return Vector((math.sin(t) * math.sin(p), -math.sin(t) * math.cos(p), math.cos(t)))
def surf(t, p):
    hair = math.cos(t) > hairline(p) - 0.04
    return CEN + dirv(t, p) * radius(t, p, hair)

# ---- поверхность головы (в координатах модели-бюста) ----
NT, NP, TMAX = 110, 160, math.radians(146)
bm = bmesh.new(); grid = []
for i in range(NT + 1):
    t = TMAX * i / NT; row = []
    for j in range(NP):
        p = 2 * math.pi * j / NP; row.append(bm.verts.new(surf(max(t, 1e-3), p)))
    grid.append(row)
for i in range(NT):
    for j in range(NP): bm.faces.new((grid[i][j], grid[i][(j + 1) % NP], grid[i + 1][(j + 1) % NP], grid[i + 1][j]))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()   # нормали наружу
# V-подбородок: ниже рта лицо сужается к острому подбородку (у героя угловатая челюсть)
_mz, _cz, _fx = LM["mouth"][1], LM["chin_z"], (LM["eye_L"][0] + LM["eye_R"][0]) / 2
for v in bm.verts:
    if v.co.y < CEN.y + 0.05 and v.co.z < _mz + 0.10:
        t = min(1.0, max(0.0, (_mz + 0.10 - v.co.z) / (_mz + 0.10 - _cz)))
        v.co.x = _fx + (v.co.x - _fx) * (1 - 0.22 * t ** 1.3)
bm.normal_update()
# лицо: обведённая с кадра текстура (tools/trace_face.py) в координатах того же кадра, по которому снята форма головы
FACE_TRACED = os.path.join(ROOT, "assets", "textures", "T_Char_Hero_Face_Traced.png")
IMG_S, IMG_PX, IMG_PZ, IMG_W, IMG_H = 0.003515, 259.0, 312.0, 503.0, 597.0     # совмещение кадра с моделью (fit_ref_mask)
eyeL, eyeR, mouth = LM["eye_L"], LM["eye_R"], LM["mouth"]; FXc = (eyeL[0] + eyeR[0]) / 2
uvl = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    back = f.normal.y > 0.30
    for lp in f.loops:
        c = lp.vert.co
        if back: lp[uvl].uv = (0.01, 0.99); continue
        lp[uvl].uv = ((IMG_PX + c.x / IMG_S) / IMG_W, 1 - (IMG_PZ - c.z / IMG_S) / IMG_H)
M_FACE_T = toon("MAT_Skin_Toon_Face_Traced", SKIN_LIT, SKIN_SH, tex=FACE_TRACED, rim=0.15); recolor(M_FACE_T, SKIN_LIT, SKIN_SH, 0.40)
head = obj_from_bm(bm, "SM_Char_Hero_Head"); head.data.materials.append(M_FACE_T); head.data.materials.append(M_HAIR); head.data.materials.append(M_UNDER)
for p in head.data.polygons:
    n = (p.center - CEN).normalized(); ph = math.atan2(n.x, -n.y)
    h = hairline(ph)
    if n.z > h: p.material_index = 1
    elif n.z > h - 0.13 and abs(math.sin(ph)) > 0.90 and n.z > -0.05 and n.y > 0.0: p.material_index = 2   # андеркат: узкая полоса над ухом
    p.use_smooth = True
to_col(head)

# ---- уши ----
for s in (1, -1):
    ex = LM["ear_x"][1 if s > 0 else 0]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1, location=(ex + 0.02 * s, CEN.y + 0.03, LM["ear_z"]))
    ear = bpy.context.object; ear.name = "SM_Char_Hero_Ear_" + ("L" if s > 0 else "R"); ear.scale = (0.045, 0.10, 0.15)
    ear.rotation_euler = (0, 0, math.radians(-12 * s)); finish(ear, M_SKIN)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=(ex + 0.045 * s, CEN.y + 0.02, LM["ear_z"]))
    ei = bpy.context.object; ei.name = "SM_Char_Hero_Ear_Inner_" + ("L" if s > 0 else "R"); ei.scale = (0.02, 0.055, 0.09)
    ei.rotation_euler = (0, 0, math.radians(-12 * s)); finish(ei, M_EARIN)

# ---- острые пряди: объём волос × направление «наружу и вверх», как у модели ----
random.seed(5); bm = bmesh.new(); UP = Vector((0, 0, 1))
def spike(t, p, L, w, up):
    base = surf(t, p); n = (base - CEN).normalized()
    d = (n * (1 - up) + UP * up + Vector((random.uniform(-.12, .12), random.uniform(-.12, .12), 0))).normalized()
    side = n.cross(UP).normalized() if abs(n.z) < 0.95 else Vector((1, 0, 0))
    bend = UP * 0.10 + n * 0.12 + side * random.uniform(-0.25, 0.25)      # изогнутое лезвие, а не прямой конус
    lock(bm, base - n * 0.04, d, bend, L * random.uniform(0.7, 1.3), w * random.uniform(0.85, 1.2), sides=4, flat=0.30)
for t_deg, n_, L, w, up in ((8, 7, 0.24, 0.14, 0.85), (24, 12, 0.26, 0.14, 0.62), (40, 16, 0.27, 0.135, 0.40), (55, 20, 0.27, 0.13, 0.18), (66, 22, 0.20, 0.11, 0.08)):
    for k in range(n_):
        p = 2 * math.pi * (k + 0.5 * (n_ % 2)) / n_ + random.uniform(-.08, .08); t = math.radians(t_deg + random.uniform(-4, 4))
        if math.cos(t) < hairline(p) - 0.02: continue
        spike(t, p, L, w, up)
for i in range(110):                                       # мелкие шипы между крупными
    t = math.radians(random.uniform(5, 62)); p = random.uniform(0, 2 * math.pi)
    if math.cos(t) < hairline(p) + 0.03: continue
    spike(t, p, 0.13, 0.085, 0.35)
for k in range(15):                                        # чёлка: рваные пряди вниз до бровей
    p = (k - 7) * 0.11; t = math.acos(min(0.99, hairline(p) + 0.06))
    base = surf(t, p); n = (base - CEN).normalized(); hz = Vector((math.sin(p), -math.cos(p), 0))
    L = (0.20 if k % 2 == 0 else 0.15) * (1 - 0.35 * abs(k - 7) / 7)
    lock(bm, base - n * 0.03 + UP * 0.03, (-UP * 0.80 + hz * 0.55).normalized(), hz * 0.35, L * random.uniform(0.8, 1.25), 0.10, sides=4, flat=0.30)
locks = obj_from_bm(bm, "SM_Char_Hero_Hair_Locks"); finish(locks, M_HAIR); to_col(locks, C_HAIR)

# ---- в координаты тела: подбородок → (0, -0.012, 1.548), рост головы (подбородок→макушка) 0.30 м ----
K_ = 0.30 / (LM["hair_top_z"] - LM["chin_z"])
HM2 = Matrix.Translation(Vector((0, -0.012, 1.548))) @ Matrix.Scale(K_, 4) @ Matrix.Translation(-Vector((FXc, CEN.y, LM["chin_z"])))
for o in list(sc.objects):
    if o.type == "MESH" and o.name.startswith(("SM_Char_Hero_Head", "SM_Char_Hero_Ear", "SM_Char_Hero_Hair")):
        o.data.transform(HM2 @ o.matrix_basis); o.matrix_basis = Matrix.Identity(4)   # matrix_basis: учитывает свежий масштаб/поворот
print("[v8] head scale %.3f" % K_)

# шея шире и короче видна: капюшон выше, к подбородку
nk = bpy.data.objects.get("SM_Char_Hero_Neck")
if nk: nk.scale = (1.2, 1.2, 1.0)
