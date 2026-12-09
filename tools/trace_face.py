"""Текстура лица «в точь-в-точь»: линии лица конкурента обведены с кадра по 28 точкам (anime-face-detector).
Кожа — ровный цвет, линии — тёмные штрихи с кадра (очищенные), глаза и рот — цвета кадра внутри их контуров.
Usage: python3 tools/trace_face.py <ref.jpg> <landmarks.json> <out.png> [scale=4]"""
import sys, json, numpy as np, cv2
ref_p, lm_p, out_p = sys.argv[1:4]; SC = int(sys.argv[4]) if len(sys.argv) > 4 else 4
img = cv2.imread(ref_p); H, W = img.shape[:2]
P = np.array(json.load(open(lm_p))["points"])[:, :2]
SKIN = np.array([196, 217, 247], np.uint8)          # BGR = MAT_Skin_Toon_Peach (0.97, 0.85, 0.77)
INK = np.array([40, 34, 52], np.uint8)
# область лица: контур 0–4 снизу, сверху — линия на 0.55 высоты «брови→подбородок» над бровями
brow_y = P[5:11, 1].min(); chin_y = P[2, 1]; top = brow_y - 0.10 * (chin_y - brow_y)
poly = np.vstack([P[0:5], [[P[4, 0] + 6, top], [P[0, 0] - 6, top]]]).astype(np.int32)
face = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(face, cv2.convexHull(poly), 1)
face = cv2.erode(face, np.ones((5, 5), np.uint8))       # без внешнего контура (его рисует Freestyle)
lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32); L = lab[:, :, 0]
# линии: темнее местного фона кожи (адаптивно), чтобы тени кадра не попадали
bg = cv2.medianBlur(L.astype(np.uint8), 21).astype(np.float32)
line = ((bg - L) > 28) & (face > 0)
line = cv2.morphologyEx(line.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
n, cc, st, _ = cv2.connectedComponentsWithStats(line, 8)            # убрать крошки
keep = np.zeros_like(line)
for i in range(1, n):
    if st[i, cv2.CC_STAT_AREA] >= 6: keep[cc == i] = 1
# глаза и рот: цвета кадра внутри контуров (немного расширены)
def region(idx, grow):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [cv2.convexHull(P[idx].astype(np.int32))], 1)
    return cv2.dilate(m, np.ones((grow, grow), np.uint8))
eyes = region(list(range(11, 17)), 5) | region(list(range(17, 23)), 5)
mouth = region(list(range(24, 28)), 3)
brows = region(list(range(5, 8)), 9) | region(list(range(8, 11)), 9)
keep[cv2.dilate(mouth, np.ones((5, 5), np.uint8)) > 0] = 0     # рот рисуем сами: маленький, почти закрытый
BROW = np.array([45, 45, 95], np.uint8)                           # брови тёмно-коричневые (RGB 95,45,45)
# сборка в увеличенном масштабе (сглаженные края)
up = lambda a, interp=cv2.INTER_CUBIC: cv2.resize(a, (W * SC, H * SC), interpolation=interp)
out = np.zeros((H * SC, W * SC, 3), np.float32); out[:] = SKIN
src = up(img).astype(np.float32)
a_eye = cv2.GaussianBlur(up(eyes.astype(np.float32)), (0, 0), SC * 0.6)[..., None]
hsv = cv2.cvtColor(src.clip(0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
white = ((hsv[..., 2] > 200) & (hsv[..., 1] < 110))[..., None]              # белки: светлые → почти белые
src = np.where(white, np.array([236, 238, 246], np.float32), src)
# радужка: средние тона внутри глаз → янтарь (верх темнее), как у героя днём
eyes_up = up(eyes.astype(np.float32)) > 0.5
lum = src @ np.array([0.11, 0.59, 0.30], np.float32)
iris = eyes_up & ~white[..., 0] & (lum > 55) & (lum < 200)
amber = np.array([62, 165, 222], np.float32); amber_d = np.array([30, 88, 150], np.float32)
yy = np.repeat(np.linspace(0, 1, H * SC)[:, None], W * SC, 1)
ys, xs = np.nonzero(iris); DISK = np.zeros((H * SC, W * SC), bool)
for idx in (slice(11, 17), slice(17, 23)):                     # чистая радужка: янтарный градиент, зрачок, блик
    E = P[idx] * SC; cx0 = E[:, 0].mean(); sel = np.abs(xs - cx0) < 0.6 * (np.ptp(E[:, 0]) + SC)
    if not sel.any(): continue
    icx, icy = xs[sel].mean(), ys[sel].mean(); eh = np.ptp(E[:, 1]); r = max(eh * 0.80, np.ptp(E[:, 0]) * 0.26)
    em = up(region(list(range(idx.start, idx.stop)), 3).astype(np.float32)) > 0.5
    Y, X = np.ogrid[:H * SC, :W * SC]; rr = np.hypot(X - icx, Y - icy)
    disk = (rr < r) & em; DISK |= (rr < r * 0.92) & em
    t = np.clip((Y - (icy - r)) / (2 * r), 0, 1)
    colr = amber_d[None, None] * (1 - t[..., None]) + amber[None, None] * t[..., None]
    src = np.where(disk[..., None], colr, src)
    src = np.where(((rr < r * 0.33) & em)[..., None], np.array([30, 30, 45], np.float32), src)
    src = np.where(((rr < r * 1.0) & (rr > r * 0.86) & em & disk)[..., None], np.array([40, 60, 100], np.float32), src)
    hl = np.hypot(X - (icx - r * 0.35), Y - (icy - r * 0.35)) < r * 0.20
    src = np.where((hl & em)[..., None], np.array([245, 245, 250], np.float32), src)

out = out * (1 - a_eye) + src * a_eye
lines_soft = cv2.GaussianBlur(up(keep.astype(np.float32)), (0, 0), SC * 0.45)
dark = np.clip((lines_soft - 0.25) * 2.2, 0, 1) * ~DISK; dark = dark[..., None]
browm = cv2.GaussianBlur(up(brows.astype(np.float32)), (0, 0), SC)[..., None]
ink = INK.astype(np.float32) * (1 - browm) + BROW.astype(np.float32) * browm
out = out * (1 - dark) + ink * dark
# рот: короткая верхняя линия + узкая тёмная щель + штрих нижней губы (как в кадре, но меньше)
m = P[24:28]; mx, my = m[:, 0].mean() * SC, m[:, 1].mean() * SC; mw = np.ptp(m[:, 0]) * SC * 0.60
pts = lambda a: np.round(np.array(a) * 16).astype(np.int32)
gap = np.array([[mx - mw / 2, my], [mx - mw / 4, my - SC * 1.2], [mx + mw / 4, my - SC * 1.2], [mx + mw / 2, my],
                [mx + mw / 4, my + SC * 1.6], [mx - mw / 4, my + SC * 1.6]])
cv2.fillPoly(out, [pts(gap)], (60, 45, 95), cv2.LINE_AA, 4)
cv2.polylines(out, [pts([[mx - mw * 0.62, my + SC * 0.3], [mx - mw / 4, my - SC * 1.4], [mx + mw / 4, my - SC * 1.4], [mx + mw * 0.62, my + SC * 0.3]])], False, INK.tolist(), int(SC * 1.3), cv2.LINE_AA, 4)
cv2.polylines(out, [pts([[mx - mw * 0.22, my + SC * 4.2], [mx + mw * 0.22, my + SC * 4.2]])], False, INK.tolist(), int(SC * 0.9), cv2.LINE_AA, 4)
# нос: боковая линия по теневой стороне + кончик
nx, ny = P[23, 0] * SC, P[23, 1] * SC; by = P[5:11, 1].mean() * SC; h = ny - by
cv2.polylines(out, [pts([[nx + 0.07 * h, by + 0.62 * h], [nx + 0.07 * h, by + 0.85 * h], [nx + 0.02 * h, ny]])], False, INK.tolist(), int(SC * 1.0), cv2.LINE_AA, 4)
cv2.polylines(out, [pts([[nx - 0.05 * h, ny + 0.01 * h], [nx + 0.03 * h, ny]])], False, INK.tolist(), int(SC * 1.1), cv2.LINE_AA, 4)
cv2.imwrite(out_p, np.clip(out, 0, 255).astype(np.uint8))
cv2.imwrite(out_p.replace(".png", "_check.png"), np.hstack([img, cv2.resize(np.clip(out, 0, 255).astype(np.uint8), (W, H))]))
print("ok", out_p, W * SC, H * SC)
