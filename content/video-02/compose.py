"""One Short from the talking still (rig.py) and the 3D scenes (scene3d.js).
EP=short-01.json python compose.py plan  <dir> <hero.png> <mask.png>            -> plan.json, bg.jpg
python compose.py video <dir> <hero.png> <mask.png> <out.mp4> [--still sec,sec]
<dir> holds voice.wav and timing.json from speak_short.py; render3d.js puts its frames in <dir>/f3d."""
import sys, json, os, subprocess, tempfile, wave
MODE, DIR, IMG, MASK = sys.argv[1:5]; OUT = sys.argv[5] if MODE == 'video' else ''; ARGS = sys.argv[:]
sys.argv = ['rig.py', DIR, IMG, MASK, 'SHORT', 'x', 'x']
os.environ['FPS'] = '30'
import rig as r, numpy as np, cv2
from rig import np, ss, pop, W, H, FPS, N, LINES, Image, ImageDraw, ImageFont
from multiprocessing import Pool
import stage as g3
EP = json.load(open(os.environ['EP'])); HOOK = EP['hook']; PX = 620            # PX: size of the small mascot render
def lips():                                       # mouth shape from the letters of each word at its real time
    V = {**dict.fromkeys('аәяё', (1., 1.06)), **dict.fromkeys('еэ', (.72, 1.12)), **dict.fromkeys('іиы', (.5, 1.14)), **dict.fromkeys('оө', (.8, .74)), **dict.fromkeys('ұүую', (.45, .66)), **dict.fromkeys('мбп', (0., 1.)), **dict.fromkeys('фв', (.12, 1.)), **dict.fromkeys('сзшжщчцтднл', (.24, 1.05)), **dict.fromkeys('рйкгқғңх', (.34, 1.))}
    K = 4; n = N * K; o, d = np.zeros(n), np.ones(n)
    for l in LINES:
        for q in l['says']:
            for w, a, b in q['words']:
                c = [x for x in w.lower() if x in V]; z = np.array([1.7 if x in 'аәяёеэіиыоөұүую' else 1. for x in c]); e = np.concatenate([[0], np.cumsum(z)]) / max(z.sum(), 1)
                for x, u, v in zip(c, e, e[1:]): i, j = [int((a + (b - a) * k - .035) * FPS * K) for k in (u, v)]; o[max(i, 0):j], d[max(i, 0):j] = V[x]
    h = np.hanning(9); o, d = [np.convolve(x, h / h.sum(), 'same') for x in (o, d)]; lv = np.clip(r.raw * 1.6, 0, 1) ** .5
    return np.array([o[f * K:f * K + K].min() if o[f * K:f * K + K].min() < .1 else o[f * K:f * K + K].mean() for f in range(N)]) * (.25 + .75 * lv), d[::K]
r.opn, r.rnd = lips()
def line(t): return max((i for i, l in enumerate(LINES) if t >= l['from']), default=0)
def say(l, i): return l['says'][min(i, len(l['says']) - 1)]['start']
SLIPS = {int(i): q for i, q in EP['slips'].items()}
TILT_, CX_, CY_, SIDE_ = 11., 572, 838, 760        # the head crop, same numbers as in live.py
CROP = cv2.getRotationMatrix2D((CX_, CY_), TILT_, 512 / SIDE_); CROP[:, 2] += 256 - CX_, 256 - CY_
def acting(f):                                    # what the head does: turn, nod, look, brows, eyes, smile, lips
    t = f / FPS; i = line(t); l = LINES[i]; age = t - l['from']; md = BEAT[i]; b = float(r.beat[f]); o = float(r.opn[f]); d = float(r.rnd[f]); n = lambda a, p=0.: float(np.sin(t * a + p) * .6 + np.sin(t * a * 1.73 + p * 2 + 1) * .4)
    look = float(1 - ss(age, .45, .75)) if i else 0.; j = float(np.exp(-age * 2.2)); left = l['end'] - t; end = float(ss(-left, -.25, .1)); k = dict(yaw=-15 * look + 6 * n(1.1) + 6 * n(2.3, 1) * b, pitch=3 * n(1.4, 2) + 6 * b - 2, roll=4 * n(.9, 3) + 5 * n(1.9, 1) * b, gx=12 * look + 3 * n(.8), gy=0., brow=6 + 10 * b, smile=.15)
    eye = .36
    if md == 'shock': k['pitch'] -= 9 * j; k['brow'] = 14 + 10 * b; eye = .4 + .13 * j; k['smile'] = 0
    if md == 'worried': k['brow'] = -16 - 8 * b; k['roll'] += 4; k['smile'] = 0
    if md == 'curious': k['roll'] += 6; k['brow'] = 10 + 10 * b
    if md == 'happy': k['smile'] = .45 + .35 * end; k['yaw'] *= .7
    k.update(eye=eye * (1 - r.blink(t)), lip=.0 if o < .04 else .04 + .46 * min(o, 1.1), pucker=max(0, 1 - d) * 38 * min(1, o * 3), spread=max(0, d - 1) * 40 * min(1, o * 2)); return k
BEAT = {}; STAGE = []
def plan():
    P = []
    for f in range(N):
        t = f / FPS; i = line(t); l = LINES[i]; age = t - l['from']; c = l['who'] == 'C'; k = l['shot']
        d = dict(rd=float(r.rnd[f]) if c else 1., t=t, age=age, o=float(r.opn[f] * 1.1) if c else 0., beat=float(r.beat[f]) if c else 0., blink=r.blink(t, .9), w=W, h=H)
        if EP.get('stage'):
            c = g3.camera(LINES, i, t); m = g3.mascot(LINES, i, t, d['o'], d['rd'], float(r.beat[f]), d['blink']); STAGE.append(dict(m, cam=c.tolist(), at=[float(x) for x in g3.project(c, g3.MASCOT)]))
        if k == 'host' or EP.get('stage') and not k.startswith('screen'): P.append(None); continue
        if k == 'host-wide': d.update(shot='perch', w=PX, h=PX, wave=i == len(LINES) - 1 and t > say(l, 1) - .2)
        elif k.startswith('mascot'):
            d.update(shot='mascot', drop='phone' in EP and i == 1); q = [(say(l, n) - .05, x) for n, x in SLIPS[i] if t >= say(l, n) - .05]
            if q: d['slip'] = [*q[-1][1], t - q[-1][0]]
        else:
            first = not LINES[i - 1]['shot'].startswith('screen'); kind = k.split('-')[1]
            d.update(shot='screen', kind=kind, jump=first, on=(age - .5) if first else 1, k=t - {'guess': say(l, 0) + .5, 'book': l['start'] + .1, 'ask': say(l, 1), 'work': l['start'], 'try': l['start'], 'voice': l['start'], 'call': l['start'], 'lock': l['start']}[kind], second=t - say(l, 1) if len(l['says']) > 1 else -9., words=[t - b for q in l['says'] for _, b, _ in q['words']], push=float(ss(age, .3, 2)) if kind == 'book' else 1. if kind == 'ask' and age > 9 else 0.)
        d['panel'] = bool(EP.get('stage')); P.append(d)
    if STAGE: json.dump(STAGE, open(f'{DIR}/stage.json', 'w'))
    BEAT.update(zip([i for i, l in enumerate(LINES) if l['who'] == 'H'], EP['beats'])); json.dump({f: acting(f) for f in range(N) if LINES[line(f / FPS)]['who'] == 'H'}, open(f'{DIR}/heads.json', 'w')); A = r.PA[..., None]; cv2.imwrite(f'{DIR}/green.png', np.clip(r.NOBOT * A + np.array([40, 200, 40.]) * (1 - A), 0, 255).astype(np.uint8)); json.dump(P, open(f'{DIR}/plan.json', 'w')); cv2.imwrite(f'{DIR}/bg.jpg', cv2.GaussianBlur(np.clip(r.PLATE * 1.1, 0, 255).astype(np.uint8), (0, 0), 5)); print(N, 'frames,', sum(p is not None for p in P), 'in 3D')
# ---- text ---------------------------------------------------------------------
def runs(d, x, y, parts, f, **k):
    for s, c in parts: d.text((x, y), s, font=f, fill=c, anchor='lm', **k); x += f.getlength(s)
def hook(j):
    im = Image.new('RGBA', (W, 170)); d = ImageDraw.Draw(im); o = dict(stroke_width=10, stroke_fill=(6, 10, 26, 240)); parts = [(HOOK[0][0], (255, 255, 255, 255)), (HOOK[0][1], (255, 213, 74, 255))] if j == 0 else [(HOOK[1], (120, 255, 190, 255))]
    f, tw = r.fit(''.join(p[0] for p in parts), 100 if j == 0 else 84, 960); runs(d, (W - tw) / 2, 85, parts, f, **o); return im
def bubble(words, n, host, tail, side):           # words already said change colour
    f, tw = r.fit(' '.join(words), 78, 860 if not side else 560); w, h, p = int(tw) + 84, 144, 50; im = Image.new('RGBA', (w + 2 * p, h + 2 * p)); d = ImageDraw.Draw(im); col = (255, 252, 242, 255) if host else (0, 138, 126, 255)
    for q in range(12): d.rounded_rectangle((p - 12 + q, p - 4 + q, p + w + 12 - q, p + h + 20 - q), 46, fill=(0, 0, 0, 5 + q * 5))
    d.rounded_rectangle((p, p, p + w, p + h), 38, fill=col); m = p + h / 2
    if side: d.polygon([(p + 2, m - 26), (p + 2, m + 26), (p - 34, m + 10)], fill=col)
    else: tx = p + w / 2 + max(-w / 2 + 70, min(w / 2 - 70, tail)); d.polygon([(tx - 28, p + h - 2), (tx + 28, p + h - 2), (tx + 4, p + h + 38)], fill=col)
    a, b = ' '.join(words[:n]), ' '.join(words[n:]); on, off = ((214, 40, 57, 255), (22, 26, 44, 255)) if host else ((255, 255, 255, 255), (2, 44, 42, 255))
    runs(d, p + 42, m, [(a + (' ' if a and b else ''), on), (b, off)], f); return im
def phone():                                     # incoming call beside the host
    w, h = 330, 640; im = Image.new('RGBA', (w + 40, h + 40)); d = ImageDraw.Draw(im); d.rounded_rectangle((8, 14, w + 32, h + 34), 62, fill=(0, 0, 0, 90)); d.rounded_rectangle((20, 14, w + 20, h + 14), 56, fill=(16, 18, 26, 255)); d.rounded_rectangle((34, 28, w + 6, h), 44, fill=(28, 44, 84, 255)); m = w / 2 + 20
    d.ellipse((m - 68, 100, m + 68, 236), fill=(52, 226, 200, 255)); d.text((m, 168), ('?' if ' ' in EP['phone'] else EP['phone'][0]), font=ImageFont.truetype(r.FONT, 84), fill=(16, 22, 42), anchor='mm'); d.text((m, 298), EP['phone'], font=r.fit(EP['phone'], 66, 270)[0], fill='white', anchor='mm'); d.text((m, 362), 'қоңырау…', font=ImageFont.truetype(r.FONT, 36), fill=(170, 186, 220), anchor='mm')
    for x, c in ((m - 72, (229, 72, 77)), (m + 72, (38, 190, 110))): d.ellipse((x - 48, 480, x + 48, 576), fill=c)
    return im
def subscribe():
    im = Image.new('RGBA', (620, 190)); d = ImageDraw.Draw(im); d.rounded_rectangle((20, 24, 600, 176), 76, fill=(0, 0, 0, 90)); d.rounded_rectangle((20, 14, 600, 166), 76, fill=(230, 33, 44, 255)); d.text((310, 90), 'ЖАЗЫЛУ', font=ImageFont.truetype(r.FONT, 88), fill='white', anchor='mm'); return im
PH = []                                           # phrases of at most 3 short words, at the time they are spoken
for i, l in enumerate(LINES):
    for q in l['says']:
        ws, g = [w for w, _, _ in q['words']], []
        for j, w in enumerate(ws):
            g.append((w, q['words'][j][1]))
            if j == len(ws) - 1 or w[-1] in ',:' or len(' '.join(x[0] for x in g) + ' ' + ws[j + 1]) > 15 or len(g) == 3: PH.append((i, g)); g = []
def caption(fr, t, i, at, side=False):
    g = next((g for k, g in reversed(PH) if k == i and t >= g[0][1] - .04), None); host = LINES[i]['who'] == 'H'
    if not g: return
    ws = [w for w, _ in g]; n = sum(t >= b for _, b in g); wd = r.fit(' '.join(ws), 78, 560 if side else 860)[1] + 84
    x = at[0] + wd / 2 if side else min(max(at[0], wd / 2 + 40), W - wd / 2 - 40); x = min(x, W - wd / 2 - 24); r.paste(fr, r.sprite((*ws, n, host, side, int(at[0] - x)), lambda: bubble(ws, n, host, at[0] - x, side)), x, at[1], .82 + .18 * pop((t - g[0][1] + .04) / .15))
# ---- frames -------------------------------------------------------------------
BEAT = dict(zip([i for i, l in enumerate(LINES) if l['who'] == 'H'], EP['beats']))
CI = cv2.invertAffineTransform(CROP); EDGE = np.zeros((512, 512), np.float32); EDGE[14:-14, 14:-14] = 1; EDGE = cv2.warpAffine(cv2.GaussianBlur(EDGE, (21, 21), 0), CI, (W, H)); PA0 = r.PA.copy()
def head(f):                                      # living head back into the picture; green gives its outline
    p = f'{DIR}/head/{f:04}.jpg'; c = cv2.imread(p).astype(np.float32); g = c[..., 1] - np.maximum(c[..., 0], c[..., 2]); a = 1 - np.clip((g - 6) / 60, 0, 1); a = cv2.erode(a.astype(np.float32), np.ones((3, 3), np.uint8)); rim = cv2.dilate((g > 25).astype(np.uint8), np.ones((13, 13), np.uint8)) > 0; c[..., 1] = np.where(rim, np.minimum(c[..., 1], (c[..., 0] + c[..., 2]) / 2 + 2), c[..., 1])
    c = c + (np.array([40, 26, 22.]) - c) * (1 - a[..., None]) * .8; c, a = [cv2.warpAffine(x, CI, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for x in (c, a.astype(np.float32))]
    b = cv2.GaussianBlur(c, (0, 0), 1.6); c = np.clip(c + .5 * (c - b), 0, 255); e = EDGE[..., None]; r.PA = PA0 * (1 - EDGE) + np.clip(a, 0, 1) * EDGE; return r.NOBOT * (1 - e) + c * e
def host(f, t, i):
    l = LINES[i]; age = t - l['from']; md = BEAT[i]; o, b = r.opn[f], r.beat[f]; n = lambda a, p=0.: float(np.sin(t * a + p) * .6 + np.sin(t * a * 1.73 + p * 2 + 1) * .4); hit = float(np.exp(-age * 5) * np.sin(age * 16))
    brow = {'curious': 5, 'worried': 4, 'shock': 10, 'happy': 6}[md] + 5 * b; gaze = 5. if age < .55 or (md == 'curious' and age < 1.2) else 1.2 * n(.9)      # first a look at the mascot, then at us
    live = os.path.exists(f'{DIR}/head/{f:04}.jpg'); src = head(f) if live else r.face(r.NOBOT, min(1.15, o * 1.12), r.rnd[f], r.blink(t), brow, gaze); q = .25 if live else 1.; lift = {'curious': .7, 'worried': .3, 'shock': 1.2, 'happy': 1.}[md]
    hq = .2 if i == 0 and 'phone' in EP else 1.     # the hand with the phone stays quiet
    c, a = r.body(src, q * (2.2 * n(1.3) + 4.6 * n(2.7, 1) * b + (2.6 if gaze > 4 else 0) + 5 * hit * (md == 'shock')), 7 * n(.9, 2) + 5 * b, 5 * n(1.5) - 13 * b - 26 * max(0, hit), hq * (4 * n(1.6, 1) - 20 * b * lift * (.6 + .4 * n(3.4))), -30 * hq * b * lift * (.7 + .3 * n(2.9, 2)), 6 * np.sin(t * 1.9), 9 * n(.7) + 6 * n(2.2) * b)
    global LAYER; LAYER = c, a[..., None]
    if EP.get('stage'): return
    dx = 5 * n(.4, 3); bg = cv2.warpAffine(r.PLATE, np.float32([[1.012, 0, -6.5 + dx], [0, 1.012, -11]]), (W, H), borderMode=cv2.BORDER_REPLICATE); a = a[..., None]; fr = (bg * (1 - a) + c * a).astype(np.float32); fr[1500:, 735:] = r.NOBOT[1500:, 735:]; fr[1660:] = r.NOBOT[1660:]
    wide = l['shot'] == 'host-wide'
    if wide:
        m = cv2.imread(f'{DIR}/f3d/{f:04}.png', -1).astype(np.float32); sz = 430; m = cv2.resize(m, (sz, sz), interpolation=cv2.INTER_AREA); foot = .5 + (1.13 * .5) / (9.4 * np.tan(np.deg2rad(9.5))); y0, x0 = int(1530 - sz * foot), 905 - sz // 2; sh = np.exp(-((r.XX - 905) / 95) ** 2 - ((r.YY - 1530) / 10) ** 2)[..., None] * .5; fr *= 1 - sh
        x1 = min(W, x0 + sz); al = m[:, :x1 - x0, 3:] / 255; fr[y0:y0 + sz, x0:x1] = fr[y0:y0 + sz, x0:x1] * (1 - al) + m[:, :x1 - x0, :3] * al
    Z, cx, cy = (1.0 + .035 * age, 600, 1050) if wide else (1.42 + .05 * age + .05 * float(np.exp(-age * 6)), 530, 930); cx += 5 * n(.6); cy += 5 * n(.5, 2); x0, y0 = min(max(cx - W / 2 / Z, 0), W - W / Z), min(max(cy - (.5 if wide else .53) * H / Z, 0), H - H / Z)
    fr = cv2.warpAffine(np.clip(fr, 0, 255), np.float32([[Z, 0, -x0 * Z], [0, Z, -y0 * Z]]), (W, H), borderMode=cv2.BORDER_REPLICATE); return fr, ((575 - x0) * Z, (585 - y0) * Z)
BOOKS = np.zeros((H, W), np.uint8); cv2.fillPoly(BOOKS, [np.array([[769, 1512], [840, 1505], [1080, 1512], [1080, 1720], [735, 1700], [735, 1618], [755, 1610], [755, 1560], [769, 1555]])], 1)
NEAR = BOOKS.astype(np.float32); NEAR[1642:] = 1; NEAR = cv2.GaussianBlur(NEAR, (0, 0), 1.2)[..., None]
if EP.get('stage'): DEPTH = g3.depth_map(r.PA, BOOKS); SG = json.load(open(f'{DIR}/stage.json')) if MODE == 'video' else []
def room(f, t, i):                                # the 3D room: far wall, host and table with depth, Blender mascot
    a = SG[f]; c = np.array(a['cam']); blur = c[6]
    if LINES[i]['who'] == 'H': host(f, t, i); col, al = LAYER
    else: col, al = r.body(r.NOBOT, .8 * np.sin(t), 0, 0, 0, 0, 6 * np.sin(t * 1.9), 5 * np.sin(t * .7)); al = al[..., None]
    col = col * (1 - NEAR) + r.NOBOT * NEAR; al = np.maximum(al, NEAR); mid = np.dstack([col * al, al * 255]).astype(np.float32)
    if blur > 3.2: k = NEAR * float(np.clip((blur - 3) / 5, 0, 1)) + (1 - float(np.clip((blur - 3) / 5, 0, 1))); mid = mid * k + cv2.GaussianBlur(mid, (0, 0), (blur - 3) * .9 + .3) * (1 - k)
    bg = r.PLATE if blur < .3 else cv2.GaussianBlur(r.PLATE, (0, 0), blur * .9)
    fr = cv2.remap(g3.pad(bg), *g3.warp(c, 51.), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); m = cv2.remap(g3.pad(mid), *g3.warp(c, DEPTH), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); m = np.clip(m, 0, 255); fr = fr * (1 - m[..., 3:] / 255) + m[..., :3]
    p = f'{DIR}/m3d/{f:04}.png'
    if os.path.exists(p):
        q = cv2.imread(p, -1); q = q if q.shape[0] == H else cv2.resize(q, (W, H), interpolation=cv2.INTER_CUBIC); q = q.astype(np.float32); z = q[..., 3:] / 255; fr = fr * (1 - z) + q[..., :3] * z
    return fr.astype(np.float32), c, a
def room_frame(f):
    t = f / FPS; i = line(t); l = LINES[i]; k = l['shot']; fr, c, a = room(f, t, i); fr *= VIG; age = t - l['from']
    if l['who'] == 'H': x, y, _ = g3.project(c, g3.ray(575, 585, 38.8)); at = (x, max(y - 95, 330))
    else: at = (a['at'][0], 925 - 130 * a['z'])
    if k.startswith('screen') and age > .22:
        p = cv2.imread(f'{DIR}/f3d/{f:04}.jpg'); h, w = 580, 960; p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA); m = np.zeros((h + 80, w + 80), np.float32); card = np.zeros((h + 80, w + 80, 4), np.float32)
        cv2.rectangle(m, (40 + 44, 40), (40 + w - 44, 40 + h), 1, -1); cv2.rectangle(m, (40, 40 + 44), (40 + w, 40 + h - 44), 1, -1); [cv2.circle(m, q, 44, 1, -1, cv2.LINE_AA) for q in ((84, 84), (w - 4, 84), (84, h - 4), (w - 4, h - 4))]
        sh = np.roll(cv2.GaussianBlur(m, (0, 0), 13), 14, 0) * .55; card[40:40 + h, 40:40 + w, :3] = p[..., ::-1]; al = m + sh * (1 - m); card[..., :3] = card[..., :3] * (m / np.maximum(al, 1e-3))[..., None]; card[..., 3] = al * 255
        r.paste(fr, cv2.warpAffine(card, cv2.getRotationMatrix2D((w / 2 + 40, h / 2 + 40), 1.2 * np.sin(t * 1.3), 1), (w + 80, h + 80)), W / 2, 520 + 6 * np.sin(t * 1.7), .55 + .45 * pop((age - .22) / .3))
    for n_, x in SLIPS.get(i, []):
        q = t - max(say(l, n_), l['from'] + .4) + .05; nx = [say(l, m_) for m_, _ in SLIPS[i] if m_ > n_]
        if q >= 0 and (not nx or t < nx[0] - .05): r.paste(fr, r.sprite(('slip', i, n_), lambda: r.paper(*x)), W / 2 + 10, 520 + 7 * np.sin(t * 2), 1.75 * pop(q / .25))
    if i == 0:
        for j, (y, t1) in enumerate(((175, .0), (292, .75))):
            if t >= t1: r.paste(fr, r.sprite(f'hook{j}', lambda: hook(j)), W / 2, y, .6 + .4 * pop((t - t1 + .05) / .25))
        at = (at[0], max(at[1], 455))
        if 'phone' in EP: z = np.sin(t * 60) * (np.sin(t * 5) > -.3); key = int(round(z * 2)); x, y, _ = g3.project(c, g3.ray(232, 1150, 38.)); r.paste(fr, r.sprite(('phone', key), lambda: phone().rotate(9 + key * 1.2, expand=True, resample=Image.BICUBIC)), x + 4 * z, y, .3 + .62 * pop(t / .3))
    if age > .12 or not i: caption(fr, t, i, at)
    t2 = say(LINES[-1], 1)
    if i == len(LINES) - 1 and t > t2: q = t - t2; r.paste(fr, r.sprite('sub', subscribe), W / 2, 1650, pop(q / .3) * (1 - .08 * float(np.exp(-((q - .9) / .09) ** 2))))
    return np.clip(fr, 0, 255).astype(np.uint8)
def render(f):
    if EP.get('stage'): return room_frame(f)
    t = f / FPS; i = line(t); l = LINES[i]; k = l['shot']
    if k.startswith('host'): fr, head = host(f, t, i); at = (head[0], max(head[1] - 80, 330)); side = False
    else: fr = cv2.imread(f'{DIR}/f3d/{f:04}.jpg').astype(np.float32); side = k.startswith('screen'); at = (560, 1235) if side else (345, 590)
    fr *= VIG; age = t - l['from']
    if i and age < .09: fr = np.clip(fr * (1.28 - 3 * age), 0, 255)
    if i == 0:
        for j, (y, t1) in enumerate(((175, .0), (292, .75))):
            if t >= t1: r.paste(fr, r.sprite(f'hook{j}', lambda: hook(j)), W / 2, y, .6 + .4 * pop((t - t1 + .05) / .25))
        at = (at[0], max(at[1], 455))
        if 'phone' in EP: z = np.sin(t * 60) * (np.sin(t * 5) > -.3); key = int(round(z * 2)); r.paste(fr, r.sprite(('phone', key), lambda: phone().rotate(9 + key * 1.2, expand=True, resample=Image.BICUBIC)), 205 + 4 * z, 1120, .3 + .7 * pop(t / .3))
    caption(fr, t, i, at, side); last = LINES[-1]; t2 = say(last, 1)
    if i == len(LINES) - 1 and t > t2: q = t - t2; r.paste(fr, r.sprite('sub', subscribe), W / 2, 1650, pop(q / .3) * (1 - .08 * float(np.exp(-((q - .9) / .09) ** 2))))
    return np.clip(fr, 0, 255).astype(np.uint8)
VIG = (1 - .32 * np.clip(((r.XX / W - .5) ** 2 + (r.YY / H - .5) ** 2) * 1.6, 0, 1))[..., None]
def part(a):
    i, f0, f1, d = a; fn = f'{d}/{i:02}.mp4'; p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-threads', '1', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', fn], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(render(f).tobytes())
    p.stdin.close(); assert p.wait() == 0; return fn
# ---- sound: voice, soft beat, pops and whooshes, all made here ------------------
def sound(fn):
    sr = 44100; v = np.interp(np.arange(int(N / FPS * sr)) / sr, np.arange(len(r.WAV)) / r.SR, r.WAV); m = np.zeros(len(v)); g = np.random.default_rng(2)
    def add(t, x, a):
        i = max(0, int(t * sr)); x = x[:max(0, len(m) - i)]; m[i:i + len(x)] += x * a
    T = lambda d: np.arange(int(d * sr)) / sr
    blip = lambda a, b, d: np.sin(2 * np.pi * np.cumsum(np.linspace(a, b, int(d * sr))) / sr) * np.exp(-T(d) * 5 / d); nz = lambda d, k: np.convolve(g.standard_normal(int(d * sr)), np.ones(k) / k, 'same') * np.sin(np.pi * T(d) / d) ** 2
    for i, l in enumerate(LINES):
        if i: add(l['from'] - .1, nz(.28, 9), .5)
        if l['shot'].startswith('screen') and not LINES[i - 1]['shot'].startswith('screen'): add(l['from'] + .05, blip(260, 720, .3), .16); add(l['from'] + .55, blip(150, 60, .16), .5); add(l['from'] + .6, blip(880, 1320, .2), .1)
        if l['shot'] == 'screen-book': add(l['start'] + 1.72, blip(130, 45, .28), .8); add(l['start'] + 1.72, nz(.1, 3), .5)
        if l['shot'] == 'screen-work': [add(l['says'][0]['words'][j][2], blip(780, 1250, .14), .2) for j in (1, 2, 4)]
        if l['shot'] == 'screen-try': add(say(l, 1) + .1, blip(130, 45, .28), .7)
        for n_, _ in SLIPS.get(i, []): add(say(l, n_) - .05, nz(.16, 2), .3); add(say(l, n_), blip(620, 940, .1), .16)
    if 'phone' in EP:
        for a in (0, .22, .9, 1.12): add(a, blip(1050, 1050, .2) + blip(1320, 1320, .2), .12)
    for l in LINES:
        if l['shot'] == 'screen-call': add(l['start'] + .5, blip(480, 180, .2), .35); [add(say(l, 1) + .1 + a, blip(430, 430, .5), .1) for a in (0, .9)]
        if l['shot'] == 'screen-lock': add(l['start'] + 1.25, blip(300, 90, .1), .8); add(l['start'] + 1.33, blip(1500, 900, .06), .3); add(say(l, 1) + .85, blip(130, 45, .28), .8)
        if l['shot'] == 'screen-voice': add(l['start'] + 1.1, blip(300, 900, .25), .2); add(l['start'] + 2.2, blip(220, 90, .2), .5)
    for _, q in PH: add(q[0][1] - .04, blip(700, 1000, .06), .05)
    add(say(LINES[-1], 1), blip(660, 1320, .35), .15); bpm = 104; b = 60 / bpm
    for k in range(int(N / FPS / b) + 1):
        root = [110, 110, 87.3, 98][k // 4 % 4]
        if k % 2 == 0: add(k * b, blip(120, 48, .2), .22)
        else: add(k * b, nz(.09, 2), .07)
        add((k + .5) * b, nz(.035, 1), .035)
        for q in (2, 2.4 if root > 90 else 2.52, 3): add(k * b + (.5 * b if k % 2 else 0), np.sin(2 * np.pi * root * q * T(.32)) * np.exp(-T(.32) * 11), .032)
        add(k * b, np.sin(2 * np.pi * root * T(b)) * np.exp(-T(b) * 4), .08)
    x = np.clip(v * 1.0 + m * .75, -1, 1)
    with wave.open(fn, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype(np.int16).tobytes())
if __name__ == '__main__':
    if MODE == 'plan': plan(); sys.exit()
    if '--still' in ARGS:
        with Pool(4) as p: im = p.map(render, [int(float(x) * FPS) for x in ARGS[-1].split(',')])
        h = (len(im) + 1) // 2; im += [im[-1] * 0] * (2 * h - len(im)); cv2.imwrite(OUT, cv2.resize(np.vstack([np.hstack(im[:h]), np.hstack(im[h:])]), None, fx=.34, fy=.34, interpolation=cv2.INTER_AREA)); sys.exit()
    with tempfile.TemporaryDirectory() as d:
        with Pool(4) as p: fs = p.map(part, [(i, a, min(N, a + 40), d) for i, a in enumerate(range(0, N, 40))], chunksize=1)
        open(f'{d}/l.txt', 'w').write(''.join(f"file '{f}'\n" for f in fs)); sound(f'{d}/a.wav')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{d}/l.txt', '-i', f'{d}/a.wav', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5', '-ar', '44100', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT], check=True)
    print('done', round(N / FPS, 1), 's')
