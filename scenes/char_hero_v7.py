"""Герой v7: туловище из char_hero.py (тело — CC0 базовый меш, куртка, штаны, ремень, кеды)
+ голова, лицо, шея и капюшон — модель пользователя, раскрашенная кадром конкурента (assets/models/painted)."""
import bpy, bmesh, os, math
from mathutils import Vector, Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in dir() else os.getcwd()
os.environ.setdefault("JACKET_TOP", "1.425"); os.environ.setdefault("JACKET_NECK_V", "1.375")
exec(open(os.path.join(ROOT, "scenes", "char_hero.py"), encoding="utf-8").read())

# убрать процедурную голову, волосы, шею, воротник и капюшон
DROP = ("SM_Char_Hero_Head", "SM_Char_Hero_Ear", "SM_Char_Hero_Hair", "SM_Char_Hero_Neck",
        "SM_Char_Hero_Collar", "SM_Char_Hero_Hood", "INK_Hood_Fold")
for o in list(sc.objects):
    if o.name.startswith(DROP): bpy.data.objects.remove(o, do_unlink=True)

# голова-бюст: подогнать размер к телу и посадить на шею
BUST = os.path.join(ROOT, "assets", "models", "painted", "hero_bust_day.blend")
with bpy.data.libraries.load(BUST) as (_f, _t): _t.objects = ["SM_Char_Hero_Bust"]
bust = _t.objects[0]; bust.name = "SM_Char_Hero_HeadBust"
C_BUST = new_col("COL_Char_Hero_HeadBust"); C_BUST.objects.link(bust)
bm = bmesh.new(); bm.from_mesh(bust.data)
cut = [f for f in bm.faces if (lambda c: c.z < -0.78 or (c.z < -0.45 and abs(c.x) > 0.62))(f.calc_center_median())]
bmesh.ops.delete(bm, geom=cut, context="FACES")                     # плечи бюста убираем — их даёт куртка тела
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(bust.data); bm.free()
CHIN_B, HEADY_B = -0.133, -0.082          # подбородок и центр головы бюста (по кадру/замеру)
K_ = 0.27                                 # масштаб: подбородок→макушка ≈ 0.30 м
CHIN_W = Vector((0.0, -0.030, 1.548))     # подбородок на теле
bust.data.transform(Matrix.Translation(CHIN_W) @ Matrix.Scale(K_, 4) @ Matrix.Translation(Vector((0.0, -HEADY_B, -CHIN_B))))
bust.matrix_world = Matrix.Identity(4)
# шея под капюшоном (на случай щелей)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.048, depth=0.14, location=(0, 0.0, 1.47))
nk = bpy.context.object; nk.name = "SM_Char_Hero_Neck_Fill"; finish(nk, M_SKIN)
print("[v7] bust z %.3f..%.3f" % (min(v.co.z for v in bust.data.vertices), max(v.co.z for v in bust.data.vertices)))

# обводка: тело — как раньше (только COL_Char_Hero), бюст — только внешний контур (его сетка шумная)
lo.collection = C_CHAR; lo.collection_negation = "INCLUSIVE"
fs.linesets.remove(li)
lb = lineset("Bust", 9.0, 0.6, select_external_contour=True, select_border=True)
lb.select_by_collection = True; lb.collection = C_BUST
