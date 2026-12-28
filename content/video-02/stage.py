"""One continuous 3D room for a Short: camera moves, the picture layers with depth, and where the Blender mascot stands.
The numbers match the Blender scene (sahna.blend): camera angle 2*atan(9.6/40), layers at depth 38-51, mascot at MASCOT."""
import numpy as np, cv2
K, F, W, H, P = .01 / 40, 4000., 1080, 1920, 162
ss = lambda x, a=0., b=1.: (lambda t: t * t * (3 - 2 * t))(float(np.clip((x - a) / (b - a), 0, 1)))
ray = lambda u, v, d: np.array([(u - 540) * K * d, d, (960 - v) * K * d])
MASCOT = ray(926, 1518, 37.6)
def cam_line(l, i, t):                            # camera of one line at time t: place, target, background blur
    p = ss(t, l['from'], l['end'] + .5); z = 1 if i % 4 < 2 else -1; k = l['shot']
    if k == 'host-wide': return np.array([z * (-.95 + 1.9 * p), .8 + 3.2 * p, .4 - .4 * p, .25 + .1 * p, 40, -.2 - .3 * p, 0.])
    if k == 'host': return np.array([z * (.9 - 1.5 * p) + .1, 12.5 + 3 * p, .3, .7, 41, .45, 3.])
    return np.array([2.3 + z * (.7 - 1.3 * p), 19 + 1.4 * p, -2.5, 3.25, 37.6, -2.5, 8.])
def camera(L, i, t):
    c = cam_line(L[i], i, t)
    if i: q = ss(t - L[i]['from'], -.02, .4); c = cam_line(L[i - 1], i - 1, L[i]['from']) * (1 - q) + c * q
    return c
def basis(c):
    d = c[3:6] - c[:3]; d = d / np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); return r, np.cross(r, d), d
def project(c, x):
    r, u, d = basis(c); q = x - c[:3]; z = q @ d; return 540 + F * (q @ r) / z, 960 - F * (q @ u) / z, F / z
def warp(c, depth):                               # for every output pixel, the source pixel on a layer (flat, or a depth map)
    s = 4; y, x = np.mgrid[0:H // s + 1, 0:W // s + 1].astype(np.float32) * s; r, u, d = basis(c); D = [((x - 540) / F) * r[k] + ((960 - y) / F) * u[k] + d[k] for k in range(3)]
    q = np.full(x.shape, depth if np.isscalar(depth) else 41., np.float32)
    for _ in range(1 if np.isscalar(depth) else 5):
        m = (q - c[1]) / D[1]; U = (c[0] + m * D[0]) / (K * q) + 540; V = 960 - (c[2] + m * D[2]) / (K * q)
        if not np.isscalar(depth): q = cv2.remap(depth, U.astype(np.float32), V.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    A = np.float32([[1 / s, 0, 0], [0, 1 / s, 0]]); return [cv2.warpAffine((g + P).astype(np.float32), A, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) for g in (U, V)]
def depth_map(pa, books):                         # rounded body, hand nearer, table coming towards us
    pm = (pa > .5).astype(np.uint8); pm[1642:] = 0; dt = cv2.distanceTransform(cv2.copyMakeBorder(pm, 0, 0, 200, 200, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[:, 200:-200]
    d = 40.6 - 2.2 * np.sqrt(np.clip(dt / 190, 0, 1)); y = np.arange(H)[:, None] * np.ones((1, W)); d = np.where(y > 1642, 39.4 - (y - 1642) / 278 * 4.5, d); d[books > 0] = 38.4
    h = np.zeros((H, W), np.float32); cv2.ellipse(h, (275, 1430), (120, 140), 0, 0, 360, 1, -1); return cv2.GaussianBlur((d - h).astype(np.float32), (0, 0), 22)
def pad(i):
    r = cv2.copyMakeBorder(i, P, P, P, P, cv2.BORDER_REFLECT); r[P + 1500:P + 1722, -P:] = r[P + 1500:P + 1722, -P - 1:-P]; return r
def hop(t, t0, T=.55, h=.55):
    u = (t - t0) / T
    if -.35 < u < 0: return 0, 1 - .13 * np.sin(np.pi * (u + .35) / .35)
    if 0 <= u <= 1: return h * 4 * u * (1 - u), 1 + .09 * abs(1 - 2 * u)
    if 1 < u < 1.8: v = (u - 1) / .8; return 0, 1 - .15 * np.sin(2.5 * np.pi * v) * (1 - v) ** 1.5
    return 0, 1
def mascot(L, i, t, o, rd, beat, blink):          # pose of the Blender mascot
    l = L[i]; C = l['who'] == 'C'; z, q, spin = 0, 1, 0; J = []
    for j, m in enumerate(L):
        if m['who'] == 'C': J += [(m['from'] + .3, .42 if j == 1 else .34)] + [(x['start'] + .05, .22) for x in m['says'][1:]]
    J.append((L[-1]['says'][-1]['start'] + .1, .5))
    for t0, h in J: a, b = hop(t, t0, h=h, T=.5 if h > .3 else .34); z += a; q *= b; spin += ss(t, t0, t0 + .8) * (h > .3)
    q *= 1 + .012 * np.sin(np.pi * t) + (.05 * beat if C else 0); n = np.sin(2 * np.pi * t / 2.5)
    return dict(z=float(z), q=float(q), spin=float(spin), rx=float(-.05 * beat if C else 0), ry=float(.05 * n + (.07 * np.sin(t * 6.1) * beat if C else 0)), rz=float((-.02 if C else -.34) + .13 * np.sin(2 * np.pi * t / 5) + (.12 * np.sin(t * 3.3) * beat if C else 0)), o=float(o if C else 0), rd=float(rd), eye=float((1 - .93 * blink) * (1.12 if C and i == 1 else 1)))
