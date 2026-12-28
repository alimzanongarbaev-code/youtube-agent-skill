"""python mimic.py <LivePortrait dir> <dir> [worker workers | sheet]   (after compose.py plan; writes <dir>/head/*.jpg on green)
The host's face moves like a real person: head, eyes, brows and cheeks follow the motion recordings that come with LivePortrait,
the lips take real mouth shapes chosen for every sound and opened exactly as much as the voice asks."""
import sys, os, json, pickle, numpy as np, cv2, torch
LP, D, REST = sys.argv[1], sys.argv[2], sys.argv[3:]; sys.argv = ['live.py', LP]; import live as L
from src.utils.camera import get_rotation_matrix
FPS = 30; LIP = [6, 12, 14, 17, 19, 20]; T = lambda a: torch.from_numpy(np.asarray(a, np.float32)); NAMES = ('talking', 'd5', 'd7', 'd8', 'laugh', 'aggrieved'); REC = {}
for n in NAMES:                                   # every recording relative to its own calm first frame, at 30 fps
    d = pickle.load(open(f'{LP}/assets/examples/driving/{n}.pkl', 'rb')); m = d['motion']; k = 'R' if 'R' in m[0] else 'R_d'; R0 = np.asarray(m[0][k]).reshape(3, 3); g = lambda key, *s: np.stack([np.asarray(x[key]).reshape(*s) for x in m])
    rv = np.stack([cv2.Rodrigues((np.asarray(x[k]).reshape(3, 3) @ R0.T).astype(np.float64))[0][:, 0] for x in m]); e = g('exp', 63); sc = g('scale', -1)[:, :1]; t = g('t', -1)[:, :2]; a = np.hstack([rv, e - e[0], sc / sc[0], t - t[0]]); f = d.get('output_fps', 30)
    q = np.arange(0, len(a) - 1, f / FPS); REC[n] = np.stack([np.interp(q, np.arange(len(a)), a[:, j]) for j in range(a.shape[1])], 1)
def takes(P, F):                                  # piecewise: (recording, first second, speed) for each stretch, cross-faded
    out = np.zeros((len(F), 69)); w = np.zeros(len(F))
    for i, (a, n, t0, v) in enumerate(P):
        b = P[i + 1][0] if i + 1 < len(P) else F[-1] / FPS + 1
        for j, f in enumerate(F):
            t = f / FPS; g = min(1, max(0, (t - a) / .3 + (1 if i == 0 else .5))) * min(1, max(0, (b - t) / .3 + .5 if i + 1 < len(P) else 1))
            if g > 0: r = REC[n]; q = np.clip((t0 + (t - a) * v) * FPS, 0, len(r) - 1.001); q0 = int(q); out[j] += g * (r[q0] * (1 - q + q0) + r[q0 + 1] * (q - q0)); w[j] += g
    return out / w[:, None]
def lips(h, tgt, puck, happy):                    # Viterbi: real mouth shapes near the wanted opening, moving smoothly
    f = lambda v: L.S['lip'](torch.cat([h.xs.view(1, -1), torch.tensor([[.12, v]])], 1)).reshape(21, 3).float() / h.sc.reshape(-1)[0]
    ix = np.array(LIP); o = ((f(.5) - f(0.)) * 2).numpy()[ix].ravel(); base = f(0.).numpy()[ix].ravel(); part = lambda n, a, b: REC[n][a:b, 3:66].reshape(-1, 21, 3)[:, ix].reshape(-1, 18)
    lib = np.vstack([part('talking', 38, 150), part('laugh', 0, 64), part('d8', 185, 240), part('d5', 100, 145)] if happy else [part('talking', 0, 85), part('d5', 0, 100), part('d7', 0, 178), part('d8', 90, 215), part('aggrieved', 0, 68)])
    op = (lib - base) @ o / (o @ o); p = REC['d5'][53, 3:66].reshape(21, 3)[ix].ravel(); p = p - o * (p @ o) / (o @ o); pk = lib @ p / (p @ p); dist = np.linalg.norm(lib[:, None] - lib[None], axis=2); sd = dist.mean()
    c = lambda i: ((op - tgt[i]) / .2) ** 2 + .6 * ((pk - puck[i]) / .5) ** 2; cost = c(0); back = []
    for i in range(1, len(tgt)): z = cost[:, None] + 2.2 * (dist / sd) ** 2; back.append(z.argmin(0)); cost = z.min(0) + c(i)
    s = [int(cost.argmin())]
    for b in back[::-1]: s.append(int(b[s[-1]]))
    s = s[::-1]; e = lib[s] + .85 * (np.array(tgt) - op[s])[:, None] * o; q = np.pad(e, ((2, 2), (0, 0)), 'edge'); return sum(w * q[i:len(q) - 4 + i] for i, w in enumerate((.06, .24, .4, .24, .06)))
torch.set_grad_enabled(False); h = L.Head(cv2.imread(f'{D}/green.png')); P = json.load(open(f'{D}/heads.json')); EP = json.load(open(os.environ['EP'])); tim = json.load(open(f'{D}/timing.json'))['lines']; FR = {}; H = [l for l in tim if l['who'] == 'H']
K = sorted(map(int, P)); RUN = np.split(np.array(K), np.where(np.diff(K) > 1)[0] + 1); assert len(RUN) == len(H) == len(EP['faces'])
for l, face, F in zip(H, EP['faces'], RUN):
    F = [int(f) for f in F]
    a = takes([(l['from'] + x[0], *x[1:]) for x in face['takes']], F); tg = [P[str(f)]['lip'] for f in F]; pu = [min(1, P[str(f)]['pucker'] / 16) for f in F]; e = a[:, 3:66].reshape(-1, 21, 3); e[:, LIP] = lips(h, tg, pu, face.get('happy')).reshape(-1, 6, 3)
    for f, r, x in zip(F, a, e): FR[f] = (r[:3], x, r[66], r[67:])
def draw(f):
    rv, e, sc, t = FR[f]; R = T(cv2.Rodrigues(rv * 1.1)[0])[None] @ h.R; x = h.sc * float(sc) * (h.kp @ R + h.exp + T(e)[None]) + h.t; x[..., :2] += T(t) * .5; d = L.S['stitching'](L.concat_feat(h.xs, x)); x = x + d[..., :63].reshape(1, 21, 3); x[..., :2] += d[..., 63:65].view(1, 1, 2)
    o = L.G(feature=L.W_(h.f, kp_source=h.xs, kp_driving=x)['out']); return (o[0].float().permute(1, 2, 0).clamp(0, 1).numpy()[..., ::-1] * 255).astype(np.uint8)
if __name__ == '__main__':
    os.makedirs(f'{D}/head', exist_ok=True); F = sorted(FR); print(len(F), 'of', len(P), 'heads planned')
    with torch.autocast('cpu', dtype=torch.bfloat16, enabled='avx512_bf16' in open('/proc/cpuinfo').read()):
        if REST[0] == 'sheet': i = F[::8][:60]; w = [cv2.putText(cv2.resize(draw(f)[60:460, 60:460], (160, 160)).copy(), f'{f/FPS:.1f} {P[str(f)]["lip"]:.2f}', (3, 14), 0, .45, (255, 255, 255), 1) for f in i]; w += [w[0] * 0] * (-len(w) % 12); cv2.imwrite(f'{D}/mimic.jpg', np.vstack([np.hstack(w[k:k + 12]) for k in range(0, len(w), 12)]))
        else:
            torch.set_num_threads(max(1, 4 // int(REST[1])))
            for f in F[int(REST[0])::int(REST[1])]: cv2.imwrite(f'{D}/head/{f:04}.jpg', draw(f), [1, 96])
