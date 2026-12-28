"""python live.py <LivePortrait dir> <hero.png> <dir> [frame,frame]   (after compose.py plan; writes <dir>/head/*.jpg on green)
Moves the host's drawn head with LivePortrait (MIT code and weights; InsightFace is not used, the crop is fixed by hand)."""
import sys, os, json, time, numpy as np, cv2, torch, yaml
sys.path.insert(0, LP := sys.argv[1])
from src.utils.helper import load_model, concat_feat
from src.utils.camera import get_rotation_matrix, headpose_pred_to_degree
torch.set_grad_enabled(False)
C = f'{LP}/src/config/models.yaml'; ld = lambda n, k: load_model(f'{LP}/w/{n}.pth', yaml.safe_load(open(C)), 'cpu', k)
F, M, W_, G, S = ld('appearance_feature_extractor', 'appearance_feature_extractor'), ld('motion_extractor', 'motion_extractor'), ld('warping_module', 'warping_module'), ld('spade_generator', 'spade_generator'), ld('stitching_retargeting_module', 'stitching_retargeting_module')
CX, CY, SIDE, TILT = 572, 838, 760, 11.      # face centre, crop side and tilt in the 1080x1920 picture
A = cv2.getRotationMatrix2D((CX, CY), TILT, 512 / SIDE); A[:, 2] += 256 - CX, 256 + 0 - CY
class Head:
    def __init__(s, img):                     # img: BGR 1080x1920
        s.crop = cv2.warpAffine(img, A, (512, 512), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        x = torch.from_numpy(cv2.resize(s.crop, (256, 256), interpolation=cv2.INTER_AREA)[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255
        s.f = F(x); k = M(x); s.ang = [headpose_pred_to_degree(k[n]) for n in ('pitch', 'yaw', 'roll')]; s.kp, s.exp = k['kp'].reshape(1, 21, 3), k['exp'].reshape(1, 21, 3); s.sc = k['scale'][..., None]; s.t = k['t'][:, None].clone(); s.t[..., 2] = 0
        s.R = get_rotation_matrix(*s.ang); s.xs = s.sc * (s.kp @ s.R + s.exp) + s.t
    def draw(s, pitch=0, yaw=0, roll=0, lip=None, eye=None, smile=0, brow=0, gx=0, gy=0, pucker=0, spread=0):
        e = s.exp.clone()
        def a(i, j, v): e[0, i, j] += v
        a(11, 0, gx * (.0007 if gx > 0 else .001)); a(15, 0, gx * (.001 if gx > 0 else .0007)); a(11, 1, -.0005 * gy); a(15, 1, -.0005 * gy); a(13, 1, -.00015 * gy); a(16, 1, -.00015 * gy)
        for i, j, v in ((20, 1, -.01), (14, 1, -.02), (17, 1, .0065), (17, 2, .003), (13, 1, -.00275), (16, 1, -.00275), (3, 1, -.0035), (7, 1, -.0035)): a(i, j, smile * v)
        if brow > 0: a(1, 1, brow * .001); a(2, 1, -brow * .001)
        else: a(1, 0, -brow * .001); a(2, 0, brow * .001); a(1, 1, brow * .0003); a(2, 1, -brow * .0003)
        a(20, 2, -.001 * spread); a(20, 1, -.001 * spread); a(14, 1, .001 * (pucker - spread)); a(3, 1, -.0005 * pucker); a(7, 1, -.0005 * pucker); a(17, 2, -.0005 * pucker)
        x = s.sc * (s.kp @ get_rotation_matrix(s.ang[0] + pitch, s.ang[1] + yaw, s.ang[2] + roll) + e) + s.t
        if eye is not None: x = x + S['eye'](torch.cat([s.xs.view(1, -1), torch.tensor([[.36, .36, eye]])], 1)).reshape(1, 21, 3)
        if lip is not None: x = x + S['lip'](torch.cat([s.xs.view(1, -1), torch.tensor([[.12, lip]])], 1)).reshape(1, 21, 3)
        d = S['stitching'](concat_feat(s.xs, x)); x = x + d[..., :63].reshape(1, 21, 3); x[..., :2] += d[..., 63:65].view(1, 1, 2)
        o = G(feature=W_(s.f, kp_source=s.xs, kp_driving=x)['out']); return (o[0].float().permute(1, 2, 0).clamp(0, 1).numpy()[..., ::-1] * 255).astype(np.uint8)
if __name__ == '__main__':
    D = sys.argv[3]; P = json.load(open(f'{D}/heads.json')); h = Head(cv2.imread(f'{D}/green.png')); os.makedirs(f'{D}/head', exist_ok=True); t = time.time()
    todo = [int(f) for f in (sys.argv[4].split(',') if len(sys.argv) > 4 else P)]; todo = [f for f in todo if not os.path.exists(f'{D}/head/{f:04}.jpg')]
    with torch.autocast('cpu', dtype=torch.bfloat16, enabled='avx512_bf16' in open('/proc/cpuinfo').read()):
        for f in todo: cv2.imwrite(f'{D}/head/{f:04}.jpg', h.draw(**P[str(f)]), [1, 96])
    print(len(todo), 'heads', round((time.time() - t) / max(len(todo), 1), 2), 's each')
