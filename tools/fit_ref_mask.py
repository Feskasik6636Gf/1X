import sys, numpy as np, cv2
sil_p, img_p, s0, px0, pz0, out = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6]), sys.argv[6]
img = cv2.imread(img_p); H, W = img.shape[:2]
sil = cv2.imread(sil_p, cv2.IMREAD_UNCHANGED)[:, :, 3] > 128          # 0.002 м/пкс, центр (600,600)
ys, xs = np.nonzero(sil); mx = (xs - 600) * 0.002; mz = (600 - ys) * 0.002   # точки модели
def mask(s, px, pz):
    m = np.zeros((H, W), np.uint8)
    u = np.round(px + mx / s).astype(int); v = np.round(pz - mz / s).astype(int)
    k = (u >= 0) & (u < W) & (v >= 0) & (v < H); m[v[k], u[k]] = 1
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
# маска персонажа на кадре: GrabCut, старт — грубое совмещение модели
g = mask(s0, px0, pz0); gc = np.where(g > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype(np.uint8)
gc[cv2.erode(g, np.ones((25, 25), np.uint8)) > 0] = cv2.GC_FGD
bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
cv2.grabCut(img, gc, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
ref = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
best = None
for s in np.linspace(s0 * 0.88, s0 * 1.12, 25):
    for dx in range(-30, 31, 3):
        for dz in range(-30, 31, 3):
            m = mask(s, px0 + dx, pz0 + dz); iou = (m & ref).sum() / max(1, (m | ref).sum())
            if best is None or iou > best[0]: best = (iou, s, px0 + dx, pz0 + dz)
iou, s, px, pz = best
for s2 in np.linspace(s * 0.98, s * 1.02, 9):
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            m = mask(s2, px + dx, pz + dz); i2 = (m & ref).sum() / max(1, (m | ref).sum())
            if i2 > best[0]: best = (i2, s2, px + dx, pz + dz)
print("BEST iou %.3f s %.6f px %.1f pz %.1f" % best)
m = mask(*best[1:]); vis = img.copy(); vis[cv2.Canny(m * 255, 50, 150) > 0] = (0, 255, 0); vis[cv2.Canny(ref * 255, 50, 150) > 0] = (255, 0, 255)
cv2.imwrite(out, vis); cv2.imwrite(out.replace(".png","_mask.png"), ref * 255)
