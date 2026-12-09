"""28 точек аниме-лица (hysts/anime-face-detector) на кадрах конкурента → JSON + картинка с точками.
Usage: python3 tools/face_landmarks.py <img...>   → assets/analysis/landmarks_<name>.json/.png
Порядок точек: 0–4 контур лица, 5–7 левая бровь, 8–10 правая бровь, 11–16 левый глаз, 17–22 правый глаз, 23 нос, 24–27 рот."""
import sys, os, json, cv2
from anime_face_detector import create_detector
det = create_detector("yolov3", device="cpu")
for p in sys.argv[1:]:
    img = cv2.imread(p); preds = det(img)
    name = os.path.splitext(os.path.basename(p))[0]
    if not preds: print(name, "лицо не найдено"); continue
    pr = max(preds, key=lambda d: d["bbox"][4]); kp = pr["keypoints"]
    out = {"image": p, "size": [img.shape[1], img.shape[0]], "bbox": [float(x) for x in pr["bbox"]],
           "points": [[float(x), float(y), float(c)] for x, y, c in kp]}
    json.dump(out, open(f"assets/analysis/landmarks_{name}.json", "w"), indent=1)
    vis = img.copy(); x0, y0, x1, y1 = map(int, pr["bbox"][:4]); cv2.rectangle(vis, (x0, y0), (x1, y1), (0, 255, 0), 1)
    for i, (x, y, c) in enumerate(kp):
        cv2.circle(vis, (int(x), int(y)), 3, (0, 255, 255), -1); cv2.putText(vis, str(i), (int(x) + 3, int(y) - 3), 0, 0.35, (255, 255, 0), 1)
    cv2.imwrite(f"assets/analysis/landmarks_{name}.png", vis)
    print(name, "score %.2f" % pr["bbox"][4], "min conf %.2f" % min(kp[:, 2]))
