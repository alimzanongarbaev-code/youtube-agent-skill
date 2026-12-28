"""Natural voices for one Short, plus the real time of every word for the lips.
python speak_short.py <voice.onnx> <vosk kazakh model dir> <script.txt> <out dir> [recording.wav takes.txt [studio]]
With a recording, takes.txt gives the seconds of each phrase in it; Claude's lines become a cartoon voice.
studio: the recording is already clean (a synthetic narrator), so it keeps its own sound and pace.
Script rows: shot|H or C|text."""
import sys, json, re, wave, subprocess, numpy as np, vosk
from difflib import SequenceMatcher
from piper import PiperVoice, SynthesisConfig
model, asr, script, out = sys.argv[1:5]
v = PiperVoice.load(model); SR = v.config.sample_rate; vosk.SetLogLevel(-1); ASR = vosk.Model(asr)
#        speaker, pace, filter. Host: M2, two semitones down and warm. Claude: F2, left as recorded.
CAST = {'H': (0, .92, f'asetrate={int(SR * .89)},aresample={SR},atempo=1.04,highpass=f=55,equalizer=f=130:t=q:w=1:g=3,equalizer=f=3400:t=q:w=1:g=-1.5,acompressor=threshold=-20dB:ratio=2.2:attack=8:release=120'),
        'C': (5, .92, 'highpass=f=90,equalizer=f=220:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=2:attack=8:release=120')}
norm = lambda s: re.sub(r'[^а-яәіңғүұқөһё]', '', s.lower())
def align(x, text):                               # word times from speech recognition, gaps filled by letter count
    ws = text.split(); pad = SR // 3; k = vosk.KaldiRecognizer(ASR, SR); k.SetWords(True); k.AcceptWaveform((np.concatenate([np.zeros(pad), x, np.zeros(SR // 2)]) * 32000).astype(np.int16).tobytes())
    hs = json.loads(k.FinalResult()).get('result', []); ref = ''.join(norm(w) for w in ws); hyp = ''.join(norm(h['word']) for h in hs); ht = []
    for h in hs:
        n = len(norm(h['word'])); ht += [h['start'] + (h['end'] - h['start']) * i / n - pad / SR for i in range(n)]
    dur = len(x) / SR; pts = [(0, 0.)] + [(m.a + i, ht[m.b + i]) for m in SequenceMatcher(None, ref, hyp, False).get_matching_blocks() for i in range(m.size)] + [(len(ref), max([h['end'] - pad / SR for h in hs] + [dur * .5]) if hs else dur)]
    pts = sorted(dict(pts).items()); xs, ys = [p[0] for p in pts], np.maximum.accumulate([min(max(p[1], 0), dur) for p in pts]); q = 0; res = []
    for w in ws: n = len(norm(w)); a, b = np.interp([q, q + n], xs, ys); res.append([w, float(a), float(b)]); q += n
    for i in range(len(res) - 1):                 # a pause belongs to nobody: end a word where its sound ends
        e = [h['end'] - pad / SR for h in hs if res[i][1] < h['end'] - pad / SR <= res[i + 1][1] + .02]
        if e: res[i][2] = min(res[i][2], max(e))
    return res, SequenceMatcher(None, ref, hyp).ratio()
REC = None
if len(sys.argv) > 6:
    import soundfile as sf, pyworld as pw
    REC, SR = sf.read(sys.argv[5]); TAKES = iter(open(sys.argv[6]).read().split())
    CAST = {'H': (0, 1.05, 'highpass=f=65,afftdn=nr=10:nf=-45,equalizer=f=125:t=q:w=1:g=3,equalizer=f=350:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1:g=1.5,acompressor=threshold=-22dB:ratio=3:attack=6:release=110,atempo=1.05'),
            'C': (0, 1.1, 'highpass=f=110,equalizer=f=2800:t=q:w=1:g=2,acompressor=threshold=-22dB:ratio=2.5:attack=6:release=100,atempo=1.1')}
    if 'studio' in sys.argv[7:]: CAST = {'H': (0, 1, 'highpass=f=60,acompressor=threshold=-20dB:ratio=1.8:attack=8:release=120'), 'C': (0, 1.05, 'highpass=f=110,equalizer=f=2800:t=q:w=1:g=2,acompressor=threshold=-22dB:ratio=2.5:attack=6:release=100,atempo=1.05')}
    def cut(span):                                # joins the good parts, each edge moved to the quietest spot nearby
        o = []
        for a, b in (map(float, z.split('-')) for z in span.split('+')):
            def q(c): i = int((c - .06) * SR); e = np.convolve(REC[i:i + int(.12 * SR)] ** 2, np.ones(400) / 400, 'same'); return i + int(e[200:-200].argmin()) + 200
            y = REC[q(a):q(b)].copy(); k = np.linspace(0, 1, SR // 125); y[:len(k)] *= k; y[-len(k):] *= k[::-1]; o.append(y)
        return np.concatenate(o)
    def cartoon(x, pitch=2.05, form=1.30):
        x = x.astype(np.float64); f0, tt = pw.harvest(x, SR, f0_floor=60, f0_ceil=350); sp = pw.cheaptrick(x, f0, tt, SR); ap = pw.d4c(x, f0, tt, SR); m = np.exp(np.log(f0[f0 > 0]).mean()); f0 = np.where(f0 > 0, m * pitch * (np.maximum(f0, 1) / m) ** 1.15, 0)
        n = sp.shape[1]; c = np.clip(np.arange(n) / form, 0, n - 1); i = c.astype(int); w = c - i; j = np.minimum(i + 1, n - 1); g = lambda a: np.ascontiguousarray(a[:, i] * (1 - w) + a[:, j] * w); return pw.synthesize(f0, g(sp), g(ap), SR)
def trim(x):
    e = np.convolve(np.abs(x), np.ones(200) / 200, 'same'); k = np.where(e > .02 * np.abs(x).max())[0]; return x[max(0, k[0] - SR // 70):k[-1] + SR // 25]
def filt(x, f):
    a = ['-f', 'f32le', '-ar', str(SR), '-ac', '1']; r = subprocess.run(['ffmpeg', '-loglevel', 'error', *a, '-i', '-', '-af', f, *a, '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()
t, lines, track, score = 0., [], [], []
for row in open(script, encoding='utf8').read().strip().split('\n'):
    shot, who, text = row.split('|'); sp, pace, f = CAST[who]; frm = t; t += .12 if lines else .3; says = []
    if shot.startswith('screen') and not lines[-1]['shot'].startswith('screen'): t += .45      # room for the jump in
    for p in re.findall(r'[^.!?:]+[.!?:]*', text):
        p = p.strip(); x = (cartoon if who == 'C' else np.asarray)(cut(next(TAKES))) if REC is not None else np.concatenate([c.audio_float_array for c in v.synthesize(p.replace('AI', 'эй ай'), SynthesisConfig(speaker_id=sp, length_scale=pace))])
        x = filt(trim(x), f); x = x / np.abs(x).max() * .85
        ws, q = align(x, p); score.append(q); print(f'   {q:.2f} {len(x) / SR:.2f}s {p}'); n = int((ws[-1][2] + .16) * SR)
        if REC is not None and n < len(x): x = x[:n].copy(); x[-SR // 20:] *= np.linspace(1, 0, SR // 20)          # breath and room noise after the last word
        says.append(dict(text=p, start=t, end=t + len(x) / SR, words=[[w, t + a, t + b] for w, a, b in ws])); track.append((t, x)); t += len(x) / SR + .13
    lines.append(dict(shot=shot, who=who, text=text, start=says[0]['start'], end=says[-1]['end'], says=says, **{'from': frm})); t += .1
total = t + .9; mix = np.zeros(int(total * SR) + 1, np.float32)
for a, x in track: i = int(a * SR); mix[i:i + len(x)] += x
with wave.open(f'{out}/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump(dict(total=total, lines=lines, chapters=[[-1.4, 'SHORT']]), open(f'{out}/timing.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['from']:5.1f} {l['end']:5.1f} {l['shot']:13} {l['text']}")
print('total', round(total, 1), 'recognised', round(float(np.mean(score)), 3), 'lowest', round(min(score), 2))
