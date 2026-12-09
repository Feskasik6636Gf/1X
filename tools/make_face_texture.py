"""Текстура лица T_Char_Hero_Face_BC.png (фронтальная проекция головы), v2.
Рисованные штрихи с сужением на концах, как в референсе: толстое верхнее веко с «крылом»,
янтарная радужка, брови, морщинки между бровей, метки под глазами, носогубки, приоткрытый рот.
Мировые координаты лица: x∈[-0.09,0.09], z∈[1.49,1.77] → 900x1400 px."""
import sys, math
from PIL import Image, ImageDraw, ImageFilter
W, H = 900, 1400
X0, X1, Z0, Z1 = -0.09, 0.09, 1.49, 1.77
SS = 3
SKIN = (247, 217, 196)
INK = (48, 26, 24)
BROW = (78, 42, 36)
SOFT = (176, 120, 112)
IRIS = (222, 165, 62)
IRIS_D = (150, 88, 30)

def P(x, z):
    return ((x - X0) / (X1 - X0) * W * SS, (Z1 - z) / (Z1 - Z0) * H * SS)
def px(w):
    return w / (X1 - X0) * W * SS

img = Image.new("RGB", (W * SS, H * SS), SKIN)
d = ImageDraw.Draw(img)

def bez(pts, n=40):
    """квадратичная/кубическая кривая Безье по 3–4 точкам."""
    out = []
    for i in range(n + 1):
        t = i / n
        if len(pts) == 3:
            a, b, c = pts
            out.append(((1-t)**2*a[0]+2*(1-t)*t*b[0]+t*t*c[0], (1-t)**2*a[1]+2*(1-t)*t*b[1]+t*t*c[1]))
        else:
            a, b, c, e = pts
            out.append(((1-t)**3*a[0]+3*(1-t)**2*t*b[0]+3*(1-t)*t*t*c[0]+t**3*e[0],
                        (1-t)**3*a[1]+3*(1-t)**2*t*b[1]+3*(1-t)*t*t*c[1]+t**3*e[1]))
    return out

def stroke(pts, w, col=INK, taper=(0.25, 0.25), profile=None):
    """кистевой штрих: ширина растёт от кончика к середине и снова сужается."""
    pp = [P(*p) for p in pts]
    n = len(pp); left, right = [], []
    for i, (x, y) in enumerate(pp):
        t = i / (n - 1)
        if profile: k = profile(t)
        else:
            k = 1.0
            if t < taper[0]: k = 0.15 + 0.85 * math.sin(t / taper[0] * math.pi / 2)
            if t > 1 - taper[1]: k = min(k, 0.15 + 0.85 * math.sin((1 - t) / taper[1] * math.pi / 2))
        x0, y0 = pp[max(0, i - 1)]; x1, y1 = pp[min(n - 1, i + 1)]
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L; hw = px(w) * k / 2
        left.append((x + nx * hw, y + ny * hw)); right.append((x - nx * hw, y - ny * hw))
    d.polygon(left + right[::-1], fill=col)

def eye(s):
    cx, cz = 0.035 * s, 1.623
    inner, outer = cx - 0.019 * s, cx + 0.020 * s
    top = bez([(inner, cz - 0.001), (cx - 0.006 * s, cz + 0.016), (cx + 0.012 * s, cz + 0.014), (outer, cz + 0.003)])
    bot = bez([(outer, cz + 0.003), (cx + 0.010 * s, cz - 0.009), (cx - 0.008 * s, cz - 0.009), (inner, cz - 0.001)])
    d.polygon([P(*p) for p in top + bot], fill=(252, 246, 238))
    ix, iz, r = cx + 0.0005 * s, cz + 0.002, 0.0090
    d.ellipse([P(ix - r, iz + r * 1.1), P(ix + r, iz - r * 1.1)], fill=IRIS)
    d.chord([P(ix - r, iz + r * 1.1), P(ix + r, iz - r * 1.1)], 180, 360, fill=IRIS_D)  # тёмный верх радужки
    d.ellipse([P(ix - r, iz + r * 1.1), P(ix + r, iz - r * 1.1)], outline=(120, 70, 30), width=int(px(0.0010)))
    pr = 0.0033
    d.ellipse([P(ix - pr, iz + pr * 1.3), P(ix + pr, iz - pr * 1.3)], fill=(70, 36, 20))
    hr = 0.0016
    d.ellipse([P(ix + 0.0035 * s - hr, iz + 0.004 + hr), P(ix + 0.0035 * s + hr, iz + 0.004 - hr)], fill=(255, 255, 255))
    # кожа над веком и под глазом закрывает лишнее
    d.polygon([P(*p) for p in top + [(outer, cz + 0.04), (inner, cz + 0.04)]], fill=SKIN)
    d.polygon([P(*p) for p in bot + [(inner, cz - 0.04), (outer, cz - 0.04)]], fill=SKIN)
    # верхнее веко: толстый штрих + «крыло» наружу
    stroke(top + [(outer + 0.005 * s, cz + 0.0005)], 0.0048, taper=(0.35, 0.18))
    # складка века
    stroke(bez([(cx - 0.012 * s, cz + 0.017), (cx + 0.004 * s, cz + 0.023), (outer - 0.002 * s, cz + 0.013)]), 0.0013, col=INK)
    # нижнее веко — короткий тонкий штрих у внешнего угла
    stroke(bez([(cx + 0.004 * s, cz - 0.0095), (cx + 0.014 * s, cz - 0.007), (outer + 0.001 * s, cz + 0.002)]), 0.0014)
    # метки под глазами (2 коротких штриха)
    stroke(bez([(cx + 0.003 * s, cz - 0.019), (cx + 0.010 * s, cz - 0.017), (cx + 0.016 * s, cz - 0.012)]), 0.0017)
    stroke(bez([(cx + 0.008 * s, cz - 0.024), (cx + 0.014 * s, cz - 0.022), (cx + 0.019 * s, cz - 0.017)]), 0.0014)
    # бровь: широкая кисть, внутренний конец ниже
    stroke([(cx - 0.022 * s, 1.6525), (cx - 0.004 * s, 1.6575), (cx + 0.014 * s, 1.6600)], 0.0068, col=BROW, taper=(0.10, 0.05))
    stroke([(cx + 0.013 * s, 1.6600), (cx + 0.020 * s, 1.6590), (cx + 0.027 * s, 1.6545)], 0.0052, col=BROW, taper=(0.05, 0.5))  # излом

eye(1); eye(-1)
# морщинки между бровей
for s in (1, -1):
    stroke(bez([(0.006 * s, 1.662), (0.0072 * s, 1.656), (0.0066 * s, 1.650)]), 0.0009, col=SOFT)
# тень боковой грани носа
d.polygon([P(0.0045, 1.6080), P(0.0110, 1.5900), P(0.0090, 1.5800), P(0.0035, 1.5790), P(0.0060, 1.5950)], fill=(222, 182, 176))
# нос: короткий штрих-уголок + линия ноздри
stroke(bez([(0.0045, 1.6030), (0.0060, 1.5900), (0.0035, 1.5790)]), 0.0016, col=SOFT, taper=(0.4, 0.2))
stroke(bez([(0.0035, 1.5790), (-0.0015, 1.5768), (-0.0060, 1.5790)]), 0.0018, col=INK, taper=(0.3, 0.5))
stroke(bez([(0.0060, 1.5800), (0.0085, 1.5785), (0.0095, 1.5815)]), 0.0012, col=SOFT)
# одна тонкая носогубная линия (теневая сторона)

# рот: приоткрытая улыбка
mouth_top = bez([(-0.023, 1.5510), (-0.009, 1.5450), (0.009, 1.5450), (0.023, 1.5520)])
mouth_bot = bez([(0.020, 1.5500), (0.007, 1.5395), (-0.007, 1.5395), (-0.020, 1.5490)])
d.polygon([P(*p) for p in mouth_top + mouth_bot], fill=(120, 52, 48))
d.polygon([P(*p) for p in bez([(-0.013, 1.5482), (0.0, 1.5455), (0.013, 1.5482)]) +
           bez([(0.012, 1.5462), (0.0, 1.5438), (-0.012, 1.5462)])], fill=(250, 244, 238))  # зубы
stroke(mouth_top, 0.0024, taper=(0.2, 0.2))
stroke(bez([(-0.014, 1.5466), (0.0, 1.5446), (0.014, 1.5466)]), 0.0008, col=SOFT)  # линия верхних зубов
for s_ in (1, -1):  # линия щеки и лёгкая носогубка
    stroke(bez([(0.018 * s_, 1.568), (0.021 * s_, 1.562), (0.022 * s_, 1.557)]), 0.0008, col=(205, 160, 150))
stroke(bez([(-0.007, 1.5345), (0.0, 1.5335), (0.007, 1.5345)]), 0.0012, col=SOFT)  # нижняя губа

img = img.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.4))
out = sys.argv[1] if len(sys.argv) > 1 else "assets/textures/T_Char_Hero_Face_BC.png"
img.save(out)
print("saved", out)
