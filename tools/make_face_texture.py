"""Рисует текстуру лица T_Char_Hero_Face_BC.png (фронтальная проекция головы).
Мировые координаты лица: x∈[-0.09,0.09], z∈[1.49,1.77] → 900x1400 px."""
import sys
from PIL import Image, ImageDraw
W, H = 900, 1400
X0, X1, Z0, Z1 = -0.09, 0.09, 1.49, 1.77
SS = 2  # суперсэмплинг
SKIN = (250, 216, 190)
LINE = (52, 30, 28)
IRIS = (214, 160, 70)
IRIS_D = (150, 95, 40)

def P(x, z):
    return ((x - X0) / (X1 - X0) * W * SS, (Z1 - z) / (Z1 - Z0) * H * SS)
def L(w):  # толщина линии в мировых единицах → px
    return max(1, int(w / (X1 - X0) * W * SS))

img = Image.new("RGB", (W * SS, H * SS), SKIN)
d = ImageDraw.Draw(img)

def bez(p0, p1, p2, n=24):
    return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0], (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1]) for t in [i/n for i in range(n+1)]]

def eye(s):  # s=+1 правый на экране, -1 левый
    cx, cz = 0.034 * s, 1.622
    inner, outer = cx - 0.019 * s, cx + 0.021 * s
    # белок (миндалевидный)
    top = bez((inner, cz + 0.001), (cx, cz + 0.019), (outer, cz + 0.005))
    bot = bez((outer, cz + 0.005), (cx + 0.002 * s, cz - 0.012), (inner, cz + 0.001))
    d.polygon([P(*p) for p in top + bot], fill=(255, 252, 248))
    # радужка (верх перекрыт веком)
    ix, iz, r = cx + 0.001 * s, cz + 0.002, 0.0092
    d.ellipse([P(ix - r, iz + r * 1.15), P(ix + r, iz - r * 1.15)], fill=IRIS, outline=IRIS_D, width=L(0.0012))
    pr = 0.0032
    d.ellipse([P(ix - pr, iz + pr * 1.3), P(ix + pr, iz - pr * 1.3)], fill=(90, 50, 25))
    hr = 0.0018
    d.ellipse([P(ix + 0.003 * s - hr, iz + 0.004 + hr), P(ix + 0.003 * s + hr, iz + 0.004 - hr)], fill=(255, 255, 255))
    # маска: закрасить всё над верхним веком кожей
    above = top + [(outer, cz + 0.03), (inner, cz + 0.03)]
    d.polygon([P(*p) for p in above], fill=SKIN)
    below = bot + [(inner, cz - 0.03), (outer, cz - 0.03)]
    d.polygon([P(*p) for p in below], fill=SKIN)
    # толстая линия верхнего века + «крылышко»
    d.line([P(*p) for p in top] + [P(outer + 0.004 * s, cz + 0.002)], fill=LINE, width=L(0.0042), joint="curve")
    # складка века
    d.line([P(*p) for p in bez((cx - 0.008 * s, cz + 0.015), (cx + 0.004 * s, cz + 0.020), (outer - 0.001 * s, cz + 0.011), 16)], fill=LINE, width=L(0.0011))
    # нижнее веко (тонкое, только внешняя часть)
    d.line([P(*p) for p in bez((cx + 0.006 * s, cz - 0.010), (cx + 0.014 * s, cz - 0.008), (outer, cz + 0.003), 16)], fill=LINE, width=L(0.0011))
    # фирменные метки под глазами
    d.line([P(cx + 0.006 * s, cz - 0.020), P(cx + 0.017 * s, cz - 0.016)], fill=LINE, width=L(0.0016))
    # бровь: прямая, толстая, чуть вверх к краю
    brow = [P(cx - 0.020 * s, 1.653), P(cx + 0.000 * s, 1.657), P(cx + 0.023 * s, 1.656)]
    d.line(brow, fill=LINE, width=L(0.0042), joint="curve")

eye(1); eye(-1)
# нос: короткая линия-тень
d.line([P(0.004, 1.600), P(0.006, 1.584), P(-0.002, 1.581)], fill=(200, 140, 120), width=L(0.0018), joint="curve")
# рот: лёгкая улыбка
d.line([P(*p) for p in bez((-0.016, 1.550), (0.0, 1.543), (0.017, 1.551))], fill=LINE, width=L(0.0018), joint="curve")
d.line([P(-0.006, 1.538), P(0.006, 1.538)], fill=(215, 160, 140), width=L(0.0012))

img = img.resize((W, H), Image.LANCZOS)
out = sys.argv[1] if len(sys.argv) > 1 else "assets/textures/T_Char_Hero_Face_BC.png"
img.save(out)
print("saved", out)
