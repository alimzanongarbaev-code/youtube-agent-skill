"""Moves the 3D character still like a puppet: mouth, blinks, brows, head, hand, mascot.
python rig.py <timing/voice dir> <hero.png> <person mask.png> <chapter prefix> <title> <out.mp4> [--still t,t,t]
Coordinates below belong to this one hero image (1080x1920)."""
import sys, json, wave, re, subprocess, tempfile, os, numpy as np, cv2
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1)
DIR, IMG, MASK, CH, TITLE, OUT = sys.argv[1:7]
W, H, FPS = 1080, 1920, int(os.environ.get('FPS', 24))
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
ss = lambda x, a=0., b=1.: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# ---- timing -------------------------------------------------------------
D = json.load(open(f'{DIR}/timing.json'))
ci = next(i for i, c in enumerate(D['chapters']) if c[1].startswith(CH))
T0 = D['chapters'][ci][0] + 1.4
T1 = D['chapters'][ci + 1][0] if ci + 1 < len(D['chapters']) else D['total']
LINES = [l for l in D['lines'] if D['chapters'][ci][0] <= l['from'] < T1]
w = wave.open(f'{DIR}/voice.wav'); SR = w.getframerate(); WAV = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
VIS = {**dict.fromkeys('аәяАӘЯ', (1.1, 1.)), **dict.fromkeys('еэіиыЕЭІИЫ', (.65, 1.1)), **dict.fromkeys('оөОӨ', (.95, .74)), **dict.fromkeys('ұүуюҰҮУЮ', (.6, .66)), **dict.fromkeys('мбпМБП', (.05, 1.))}
for l in LINES:
    words, groups, k = l['text'].split(), [], 0
    while k < len(words):
        n = 1
        while n < 3 and k + n < len(words) and not re.search(r'[.?!:,]$', words[k + n - 1]) and len(' '.join(words[k:k + n + 1])) <= 20: n += 1
        if len(words) - k - n == 1 and not re.search(r'[.?!:,]$', words[k + n - 1]): n += 1
        groups.append(' '.join(words[k:k + n])); k += n
    tot, used, l['groups'] = len(l['text']) + 1, 0, []
    for g in groups:
        l['groups'].append((l['start'] + (l['end'] - l['start']) * used / tot, g)); used += len(g) + 1
def loud(t):
    i = int(t * SR); y = WAV[max(0, i - SR // 40):i + SR // 40]; return float(np.sqrt((y ** 2).mean())) if len(y) else 0.
N = int((T1 - T0) * FPS)
raw = np.array([loud(T0 + f / FPS) for f in range(N)]); raw = np.clip(raw / np.percentile(raw, 90), 0, 1)
who = np.array([next((l['who'] for l in reversed(LINES) if T0 + f / FPS >= l['from']), LINES[0]['who']) for f in range(N)])
opn, rnd = np.zeros(N), np.ones(N)
for f in range(N):
    t = T0 + f / FPS; l = next((l for l in LINES if l['start'] <= t < l['end']), None)
    if l:
        o, r = VIS.get(l['text'][min(len(l['text']) - 1, int((t - l['start']) / (l['end'] - l['start']) * len(l['text'])))], (.55, 1.))
        opn[f], rnd[f] = raw[f] ** .7 * (.45 + .55 * o), r
sm = lambda x, k: np.convolve(np.pad(x, len(k) // 2, 'edge'), np.array(k) / sum(k), 'valid')
opn, rnd, beat = sm(opn, [1, 2, 1]), sm(rnd, [1, 2, 2, 1, 1]), sm(raw, np.hanning(17))
rng = np.random.default_rng(3); BLINK = []; t = T0 + 1.1
while t < T1: BLINK.append(t); t += rng.uniform(1.8, 4.2)
def blink(t, off=0.):
    d = min(abs(t - off - b) for b in BLINK); return float(1 - ss(d, .045, .13))

# ---- layers -------------------------------------------------------------
im = cv2.imread(IMG); seg = cv2.imread(MASK, 0).astype(np.float32) / 255
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); box = np.zeros((H, W), np.uint8); box[1232:1530, 785:] = 1
teal = (hsv[..., 0] > 78) & (hsv[..., 0] < 100) & (hsv[..., 1] > 110) & (hsv[..., 2] > 60)
gold = (hsv[..., 0] > 15) & (hsv[..., 0] < 36) & (hsv[..., 1] > 110) & (hsv[..., 2] > 130); gold[1335:] = False; gold[:, :960] = False
m = ((teal | gold) & (box > 0)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
cnt = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
bot = np.zeros((H, W), np.uint8); cv2.drawContours(bot, [cnt], -1, 1, -1)
botA = cv2.GaussianBlur(bot.astype(np.float32), (5, 5), 0)
def fill(src, mask, grow, s=4):      # inpaint small, blend back soft
    g = cv2.dilate(mask, np.ones((grow, grow), np.uint8)); sm_ = cv2.resize(src, (W // s, H // s), interpolation=cv2.INTER_AREA)
    out = cv2.resize(cv2.inpaint(sm_, cv2.resize(g, (W // s, H // s), interpolation=cv2.INTER_NEAREST), 5, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC)
    a = cv2.GaussianBlur(g.astype(np.float32), (9, 9), 0)[..., None]; return src * (1 - a) + out * a
NOBOT = fill(im, bot, 17).astype(np.float32)
person = ((seg > .06) & (cv2.dilate(bot, np.ones((9, 9), np.uint8)) == 0)).astype(np.uint8); person[1650:] = 0
PLATE = fill(NOBOT.astype(np.uint8), person, 25).astype(np.float32)
PA = np.where(cv2.dilate(bot, np.ones((13, 13), np.uint8)) > 0, 1., seg).astype(np.float32); PA[1600:, 735:] = 0
PA[1500:, 800:] = 0; PA = cv2.GaussianBlur(PA, (3, 3), 0)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

# ---- face ---------------------------------------------------------------
TILT = np.deg2rad(14.6); ct, st = float(np.cos(TILT)), float(np.sin(TILT))
FX, FY, FW, FH = 390, 740, 340, 400
fy, fx = np.mgrid[FY:FY + FH, FX:FX + FW].astype(np.float32)
def local(cx, cy): dx, dy = fx - cx, fy - cy; return dx * ct + dy * st, -dx * st + dy * ct
def face(src, o, r, b, brow, gaze):
    sx, sy = fx.copy(), fy.copy()
    def shift(du, dv):                      # displacement given in tilted face axes
        nonlocal sx, sy; sx += du * ct - dv * st; sy += du * st + dv * ct
    # jaw and lips
    u, v = local(529.7, 965.5); hw = 50 * (1 - .28 * (1 - r) / .34)
    v = v - 7.5 * np.clip(1 - (u / hw) ** 2, 0, 1)          # split under the resting teeth, so they stay with the upper lip
    lens = np.clip(1 - (u / hw) ** 2, 0, 1) ** .75; O = 30 * o; up, dn = .16 * O * lens, .84 * O * lens
    s = ss(v - dn, 6, 44); jaw = .84 * O * ((1 - s) * lens + s * np.exp(-(u / 78) ** 2)) * (1 - ss(v, 88, 135)); below = v > dn
    shift(0, np.where(below, -np.where(v < dn + 6, dn, jaw), np.where(v < -up, up * (1 - ss(-v, 4, 34)), 0)).astype(np.float32))
    pinch = np.exp(-(u / 75) ** 4) * np.exp(-((v - 8) / 38) ** 2); shift((u * (50 / hw - 1) * pinch).astype(np.float32), 0)
    # brows, eyes
    for bx, by in ((503, 775), (643, 815)):
        q, p = local(bx, by); shift(0, (brow * np.exp(-(q / 44) ** 2 - (p / 17) ** 2)).astype(np.float32))
    lids = []
    for ex, ey, a, hu, hl in ((501.7, 821, 28, 13, 11), (624.5, 850.5, 29, 12, 11.5)):
        q, p = local(ex, ey); arc = np.clip(1 - (q / a) ** 2, 0, 1)
        g = np.exp(-((q * q + p * p) / 260) ** 2) * (arc > 0); shift((-gaze * g).astype(np.float32), 0)
        if b > .02:
            top = -hu * arc; e = top + b * (hu + hl * .8) * arc; y0 = top - 13          # skin above the eye slides down over it
            inside = (arc > 0) & (p > y0) & (p < e); src_v = y0 + (p - y0) * (top - 2 - y0) / np.maximum(e - y0, 1e-3)
            shift(0, np.where(inside, src_v - p, 0).astype(np.float32)); lids.append((np.abs(p - e), arc))
    out = cv2.remap(src, sx, sy, cv2.INTER_CUBIC)
    for d, arc in lids:
        k = (np.clip(2.6 - d, 0, 1) * np.clip(arc * 4, 0, 1) * min(1, b * 1.4) * .85)[..., None]; out = out * (1 - k) + np.array([22, 26, 42]) * k
    if O > 2.5:                              # inside of the mouth
        inn = np.clip(np.minimum(v + up, dn - v) + .3, 0, 1.6) / 1.6 * np.clip((lens - .04) * 14, 0, 1)
        dep = np.clip((v + up) / np.maximum(up + dn, 1), 0, 1)[..., None]
        col = np.array([24, 18, 62.]) * (1 - dep) + np.array([40, 32, 104.]) * dep
        tg = (np.exp(-(u / (hw * .55)) ** 2) * ss(dep[..., 0], .5, .95) * min(1, O / 16))[..., None]; col = col * (1 - tg) + np.array([98, 92, 196.]) * tg
        out = out * (1 - inn[..., None]) + col * inn[..., None]
    f = np.minimum.reduce([fx - FX, FX + FW - 1 - fx, fy - FY, FY + FH - 1 - fy]); f = np.clip(f / 14, 0, 1)[..., None]
    res = src.copy(); roi = res[FY:FY + FH, FX:FX + FW]; res[FY:FY + FH, FX:FX + FW] = roi * (1 - f) + np.clip(out, 0, 255) * f
    return res

# ---- body, head, hand ----------------------------------------------------
wHead = 1 - ss(YY + .12 * (XX - 540), 985, 1125); wHand = (1 - ss(np.sqrt(((XX - 245) / 165) ** 2 + ((YY - 1430) / 165) ** 2), .95, 1.38)) * (1 - ss(XX, 318, 400))
hgt = np.clip((1640 - YY) / 1000, 0, 1)
def body(src, rot, tx, ty, hrot, hy_, breathe, sway):
    sx, sy = XX - sway * hgt, YY + breathe * hgt
    a = np.deg2rad(rot) * wHead; dx, dy = sx - 522, sy - 1085; ca, sa = np.cos(a), np.sin(a)
    sx, sy = 522 + dx * ca + dy * sa - tx * wHead, 1085 - dx * sa + dy * ca - ty * wHead
    a = np.deg2rad(hrot) * wHand; dx, dy = sx - 70, sy - 1585; ca, sa = np.cos(a), np.sin(a)
    sx, sy = 70 + dx * ca + dy * sa, 1585 - dx * sa + dy * ca - hy_ * wHand
    sx, sy = sx.astype(np.float32), sy.astype(np.float32)
    return cv2.remap(src, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), cv2.remap(PA, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

# ---- mascot ---------------------------------------------------------------
BX, BY, BW, BH = 700, 1080, 380, 460
by, bx = np.mgrid[BY:BY + BH, BX:BX + BW].astype(np.float32)
def mascot(frame, o, b, squash, rot, hop):
    s = im[BY:BY + BH, BX:BX + BW].astype(np.float32).copy(); yy, xx = by, bx
    if b > .05:
        for ex, ey in ((860, 1355), (944, 1360)):
            k = np.clip(1.25 - np.sqrt(((xx - ex) / 19) ** 2 + ((yy - ey) / 34) ** 2), 0, .1)[..., None] * 10 * min(1, b * 2); s = s * (1 - k) + np.array([186, 184, 22.]) * k
            hh = 30 * (1 - b); d = np.sqrt(((xx - ex) / 15) ** 2 + ((yy - ey - 4) / max(hh, 4)) ** 2); k = np.clip((1.05 - d) * 8, 0, 1)[..., None]; s = s * (1 - k) + np.array([38, 28, 20.]) * k
    if o > .1:
        ew, eh = 21 + 7 * o, 6 + 25 * o; cy = 1409 + eh * .35
        k = np.clip((1.28 - np.sqrt(((xx - 898) / 24) ** 2 + ((yy - 1408) / 14) ** 2)) * 6, 0, 1)[..., None]; s = s * (1 - k) + np.array([178, 176, 14.]) * k
        d = np.sqrt(((xx - 898) / ew) ** 2 + ((yy - cy) / eh) ** 2); k = np.clip((1 - d) * 9, 0, 1)[..., None]
        tg = np.clip((1 - np.sqrt(((xx - 898) / (ew * .7)) ** 2 + ((yy - cy - eh * .75) / (eh * .6)) ** 2)) * 5, 0, 1)[..., None]
        s = s * (1 - k) + (np.array([44, 24, 52.]) * (1 - tg) + np.array([112, 104, 236.]) * tg) * k
    a = np.deg2rad(rot); dx, dy = (xx - 930) * (1 + squash * .6), (yy - 1522 + hop) / (1 + squash)
    sx = (930 + dx * np.cos(a) + dy * np.sin(a) - BX).astype(np.float32); sy = (1522 - dx * np.sin(a) + dy * np.cos(a) - BY).astype(np.float32)
    c = cv2.remap(np.clip(s, 0, 255), sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); al = cv2.remap(botA[BY:BY + BH, BX:BX + BW], sx, sy, cv2.INTER_LINEAR)[..., None]
    sh = np.exp(-((xx - 930) / 95) ** 2 - ((yy - 1524) / 9) ** 2)[..., None] * (.55 - min(.4, hop / 60)); r = frame[BY:BY + BH, BX:BX + BW] * (1 - sh)
    frame[BY:BY + BH, BX:BX + BW] = r * (1 - al) + c * al

# ---- text ------------------------------------------------------------------
_c = {}
def sprite(key, fn):
    if key not in _c: _c[key] = np.array(fn()).astype(np.float32)
    return _c[key]
def paste(frame, sp, cx, cy, s=1., alpha=1.):
    if s <= .02: return
    if abs(s - 1) > .004: sp = cv2.resize(sp, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    h, w = sp.shape[:2]; x, y = int(round(cx - w / 2)), int(round(cy - h / 2)); x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    p = sp[y0 - y:y1 - y, x0 - x:x1 - x]; a = p[..., 3:] / 255 * alpha; frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - a) + p[..., 2::-1] * a
def fit(text, size, mx):
    f = ImageFont.truetype(FONT, size)
    while f.getlength(text) > mx: size -= 2; f = ImageFont.truetype(FONT, size)
    return f, f.getlength(text)
def bubble(text, host, tail):
    f, tw = fit(text, 72, 800); w, h, p = int(tw) + 90, 142, 40; im_ = Image.new('RGBA', (w + 2 * p, h + 2 * p + 40)); d = ImageDraw.Draw(im_)
    for i in range(12): d.rounded_rectangle((p - 12 + i, p - 4 + i, p + w + 12 - i, p + h + 20 - i), 50, fill=(0, 0, 0, 6 + i * 5))
    col = (255, 253, 245, 255) if host else (52, 226, 200, 255); d.rounded_rectangle((p, p, p + w, p + h), 44, fill=col); tx = p + w / 2 + max(-w / 2 + 70, min(w / 2 - 70, tail))
    d.polygon([(tx - 30, p + h - 2), (tx + 30, p + h - 2), (tx + 6, p + h + 40)], fill=col); d.text((p + w / 2, p + h / 2), text, font=f, fill=(16, 22, 42, 255), anchor='mm'); return im_
def title():
    f, tw = fit(TITLE, 84, 980); im_ = Image.new('RGBA', (W, 160)); ImageDraw.Draw(im_).text((W / 2, 80), TITLE, font=f, fill=(255, 213, 74, 255), anchor='mm', stroke_width=9, stroke_fill=(6, 10, 26, 235)); return im_
def paper(big, sub, red):                   # torn slip that pops up beside the mascot
    w, h = 400, 270; im_ = Image.new('RGBA', (w, h + 24)); d = ImageDraw.Draw(im_); d.rectangle((0, 0, w, h), fill=(250, 250, 246, 255))
    for x in range(0, w, 25): d.polygon([(x, h - 1), (x + 25, h - 1), (x + 12, h + 20)], fill=(250, 250, 246, 255))
    f, _ = fit(big, 74, w - 50); d.text((w / 2, 88), big, font=f, fill=(20, 24, 40, 255), anchor='mm')
    for x in range(24, w - 24, 22): d.line((x, 158, x + 12, 158), fill=(170, 170, 170, 255), width=4)
    f, _ = fit(sub, 62, w - 50); d.text((w / 2, 212), sub, font=f, fill=(214, 48, 49, 255) if red else (16, 150, 120, 255), anchor='mm'); return im_.rotate(-5 if red else 5, expand=True, resample=Image.BICUBIC)
SLIPS = [('жоқ кітап', 'Кітап', 'ЖОҚ!', 1), ('болмаған дәйексөз', 'Дәйексөз', 'ОЙДАН!', 1), ('қате сан', 'Сан', 'ҚАТЕ!', 1), ('маңызды нәрсені', 'Маңызды', 'ТЕКСЕР!', 0), ('сан, күн', 'Сан, күн', 'ТЕКСЕР!', 0), ('дәрі, ақша', 'Дәрі, ақша', 'ТЕКСЕР!', 0), ('мәтін жазу', 'Мәтін', 'AI ІСІ', 0), ('аудару', 'Аударма', 'AI ІСІ', 0), ('клиентпен', 'Клиент', 'АДАМ ІСІ', 0), ('нәтижеге жауап', 'Жауапкершілік', 'АДАМ ІСІ', 0),
         ('жалған дауыс', 'Дауыс', 'ЖАЛҒАН!', 1), ('жалған фото', 'Фото', 'ЖАЛҒАН!', 1), ('жалған видео', 'Видео', 'ЖАЛҒАН!', 1), ('қайта қоңырау', 'Өзің қайта', 'ҚОҢЫРАУ ШАЛ', 0), ('құпия сөз', 'Құпия сөз', 'КЕЛІСІП АЛ', 0), ('растау код', 'Растау коды', 'АЙТПА!', 1),
         ('денем жоқ', 'Дене', 'ЖОҚ', 1), ('тілдік модель', 'Тілдік', 'МОДЕЛЬ', 0), ('іздеу құралы', 'Іздеу', 'ҚОСЫЛСА', 0), ('білмеймін. «қызық', 'Сезім', 'БЕЛГІСІЗ', 0), ('шай әкеле', 'Шай', 'ӘКЕЛМЕЙДІ', 1), ('тірі адамдармен', 'Достар', 'КЕРЕК!', 0),
         ('пароль', 'Пароль', 'ЖАЗБА!', 1), ('банк картасының', 'Банк картасы', 'ЖАЗБА!', 1), ('жеке куәлік', 'Жеке куәлік', 'ЖАЗБА!', 1), ('аударма сияқты', 'Аударма', 'СИЯҚТЫ', 1), ('мақал-мәтел', 'Мақал-мәтел', 'ШАТАСАДЫ', 1), ('«ауызекі', 'Ауызекі', 'ҚАЗАҚША', 0), ('мысал көрсеткен', 'Мысал', 'КӨРСЕТ!', 0),
         ('телефоныңызды', 'Телефон', 'КӨРМЕЙДІ', 1), ('аккаунтын бұзу', 'Бұзу', 'БОЛМАЙДЫ!', 1), ('алдайтын хат', 'Алдау', 'БОЛМАЙДЫ!', 1), ('мен кіммін', '1', 'КІММІН?', 0), ('маған не керек', '2', 'НЕ КЕРЕК?', 0), ('қандай шектеуім', '3', 'ШЕКТЕУІМ', 0), ('қандай түрде', '4', 'ЖАУАП ТҮРІ', 0),
         ('сенімді емессің', 'Осыны сұра', 'АҚЫЛДЫ!', 0)]
SLIP = []
for l in LINES:
    low = l['text'].lower()
    for key, a, b_, red in SLIPS:
        i = low.find(key)
        if i >= 0: SLIP.append((l['start'] + (l['end'] - l['start']) * i / len(low), a, b_, red))
SLIP.sort()
def pop(x): x = float(np.clip(x, 0, 1)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2

# ---- frame -----------------------------------------------------------------
def shot(t):                                 # zoom and focus, with real cuts between speakers
    i = max(k for k, l in enumerate(LINES) if k == 0 or t >= l['from']); l = LINES[i]; age = t - l['from']; long = l['end'] - l['start'] > 6
    if l['who'] == 'H': return (1.0 if i == 0 and age < 1.0 else 1.26) + .012 * age, 560, 900
    if long and age > (l['end'] - l['from']) * .5: return 1.02 + .008 * age, 600, 1100
    return 1.36 + .010 * age, 1010, 1420
def render(f):
    t = T0 + f / FPS; host = who[f] == 'H'; o, bt = opn[f], beat[f]; ho, co = (o, 0.) if host else (0., o); hb, cb = (bt, 0.) if host else (0., bt)
    n = lambda a, p=0.: float(np.sin(t * a + p) * .6 + np.sin(t * a * 1.73 + p * 2 + 1) * .4)
    look = 0. if host else 1.
    src = face(NOBOT, ho, rnd[f] if host else 1., blink(t), 7 * hb + (2.5 * max(0, n(.9)) if not host else 0), 1.5 * n(.7) + 4.5 * look)
    nod = 0 if host else 5 * max(0., float(np.sin(t * 3.1))) * (1 if n(.5) > .1 else 0)      # listens and nods
    c, a = body(src, 1.5 * n(1.15) + (2.6 * n(2.3, 1) * hb) + 1.4 * look, 5 * n(.8, 2) + 5 * look, 4 * n(1.4) - 9 * hb + nod, (3.2 * n(1.5, 1)) - 13 * hb * (.6 + .4 * n(3.1)), -20 * hb * (.7 + .3 * n(2.7, 2)), 5 * np.sin(t * 1.7), 6 * n(.6))
    dx = 5 * n(.4, 3); bg = cv2.warpAffine(PLATE, np.float32([[1.012, 0, -6.5 + dx], [0, 1.012, -11]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
    a = a[..., None]; frame = (bg * (1 - a) + c * a).astype(np.float32); frame[1500:, 735:] = NOBOT[1500:, 735:]
    frame[1660:] = NOBOT[1660:]
    glow = 1 + .05 * n(1.9); lamp = np.exp(-((XX - 90) ** 2 + (YY - 930) ** 2) / 90000)[..., None]; frame *= 1 + (glow - 1) * lamp * 2
    hop = max(0., 24 * abs(float(np.sin(t * 5.2))) * cb + 2 * n(2)); mascot(frame, co * 1.15, blink(t, .9), .035 * n(2.1) + .10 * co - .05 * cb, 3 * n(1.3) + 6 * n(3.3, 1) * cb, hop)
    Z, cx, cy = shot(t); cx += 4 * n(.5); cy += 4 * n(.45, 2)
    x0, y0 = min(max(cx - cx / Z, 0), W - W / Z), min(max(cy - cy / Z, 0), H - H / Z)
    frame = cv2.warpAffine(np.clip(frame, 0, 255), np.float32([[Z, 0, -x0 * Z], [0, Z, -y0 * Z]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    P = lambda x, y: ((x - x0) * Z, (y - y0) * Z)
    top = np.linspace(.55, 0, 420)[:, None, None]; frame[:420] *= 1 - top
    paste(frame, sprite('title', title), W / 2, 200, 1 + .25 * (1 - pop((t - T0) / .3)))
    l = next((l for l in reversed(LINES) if t >= l['from']), LINES[0])
    s = next((s for s in reversed(SLIP) if s[0] <= t < s[0] + 1.9), None)
    if s:
        k = pop((t - s[0]) / .28) * (1 - ss(t, s[0] + 1.7, s[0] + 1.9)); mx, my = P(930, 1250); paste(frame, sprite(s[1:], lambda: paper(*s[1:])), (222 if Z < 1.15 else 235) + 5 * n(2), (610 if Z < 1.15 else 1230) + 8 * n(1.6), k * .92)
    g = next((g for g in reversed(l['groups']) if t >= g[0]), None)
    if g and t < l['end'] + .22:
        hx, hy_ = P(575, 585) if host else P(935, 1225); wd = fit(g[1], 72, 800)[1] + 90; bxx = min(max(hx, wd / 2 + 36), W - wd / 2 - 36); byy = max(hy_ - 95, 385)
        paste(frame, sprite((g[1], host, int(hx - bxx)), lambda: bubble(g[1], host, hx - bxx)), bxx, byy, .8 + .2 * pop((t - g[0]) / .16))
    frame[1908:, :int(W * f / N)] = (74, 213, 255)
    return np.clip(frame, 0, 255).astype(np.uint8)
def part(a):
    i, f0, f1, d = a; fn = f'{d}/{i:02}.mp4'
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-threads', '1', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', fn], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(render(f).tobytes())
    p.stdin.close(); assert p.wait() == 0; return fn
if __name__ == '__main__':
    if '--still' in sys.argv:
        ts = [float(x) for x in sys.argv[-1].split(',')]
        if ts == [-1]: ts = [min(s[0] + .6, T1 - .1) - T0 for s in SLIP[:4]]
        cv2.imwrite(OUT, cv2.resize(np.hstack([render(int(x * FPS)) for x in ts]), None, fx=.42, fy=.42, interpolation=cv2.INTER_AREA)); sys.exit()
    with tempfile.TemporaryDirectory() as d:
        step = FPS * 4
        with Pool(4) as pool: fs = pool.map(part, [(i, a, min(N, a + step), d) for i, a in enumerate(range(0, N, step))], chunksize=1)
        open(f'{d}/l.txt', 'w').write(''.join(f"file '{f}'\n" for f in fs))
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{d}/l.txt', '-ss', str(T0), '-t', str(N / FPS), '-i', f'{DIR}/voice.wav', '-c:v', 'copy', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '44100', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT], check=True)
    print('done', round(N / FPS, 1), 's')
