"""Lively voices for one Short. python speak_short.py <voice.onnx> <script.txt> <out dir>
Script rows: shot|H or C|text. Host: low, warm, wide intonation. Claude: high, quick, cartoon-like."""
import sys, json, re, wave, subprocess, numpy as np, pyworld as pw
from piper import PiperVoice, SynthesisConfig
model, script, out = sys.argv[1:4]
v = PiperVoice.load(model); SR = v.config.sample_rate
#        speaker, target mean Hz, intonation range, formant shift, pace, filter
CAST = {'H': (1, 115, 1.3, .95, .95, 'highpass=f=60,equalizer=f=140:t=q:w=1:g=3.5,equalizer=f=3000:t=q:w=1:g=1,treble=g=-2:f=7000,acompressor=threshold=-20dB:ratio=3:attack=6:release=90'),
        'C': (3, 262, 1.40, 1.13, .84, 'highpass=f=140,equalizer=f=2600:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80')}
def act(x, mean, rng, form):
    x = x.astype(np.float64); f0, t = pw.harvest(x, SR, f0_floor=60, f0_ceil=500); sp = pw.cheaptrick(x, f0, t, SR); ap = pw.d4c(x, f0, t, SR)
    on = f0 > 0; lf = np.log(np.where(on, f0, 1)); m = lf[on].mean(); f0 = np.where(on, np.exp(np.log(mean) + (lf - m) * rng), 0)
    n = sp.shape[1]; src = np.clip(np.arange(n) / form, 0, n - 1); i = src.astype(int); w = src - i; j = np.minimum(i + 1, n - 1)
    warp = lambda a: np.ascontiguousarray(a[:, i] * (1 - w) + a[:, j] * w)
    return pw.synthesize(f0, warp(sp), warp(ap), SR).astype(np.float32)
def trim(x):
    e = np.convolve(np.abs(x), np.ones(200) / 200, 'same'); k = np.where(e > .012)[0]; return x[max(0, k[0] - 300):k[-1] + 900]
def filt(x, f):
    a = ['-f', 'f32le', '-ar', str(SR), '-ac', '1']; r = subprocess.run(['ffmpeg', '-loglevel', 'error', *a, '-i', '-', '-af', f, *a, '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()
t, lines, track = 0., [], []
for row in open(script, encoding='utf8').read().strip().split('\n'):
    shot, who, text = row.split('|'); sp, mean, rng, form, pace, f = CAST[who]; frm = t; t += .12 if lines else .3; says = []
    if shot.startswith('screen') and not lines[-1]['shot'].startswith('screen'): t += .45      # room for the jump in
    for p in re.findall(r'[^.!?:]+[.!?:]*', text):
        p = p.strip(); x = np.concatenate([c.audio_float_array for c in v.synthesize(p.replace('AI', 'эй ай'), SynthesisConfig(speaker_id=sp, length_scale=pace))])
        x = filt(act(trim(x), mean, rng, form), f); x = x / np.abs(x).max() * .85
        says.append(dict(text=p, start=t, end=t + len(x) / SR)); track.append((t, x)); t += len(x) / SR + .13
    lines.append(dict(shot=shot, who=who, text=text, start=says[0]['start'], end=says[-1]['end'], says=says, **{'from': frm})); t += .1
total = t + .9; mix = np.zeros(int(total * SR) + 1, np.float32)
for a, x in track: i = int(a * SR); mix[i:i + len(x)] += x
with wave.open(f'{out}/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump(dict(total=total, lines=lines, chapters=[[-1.4, 'SHORT']]), open(f'{out}/timing.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['from']:5.1f} {l['end']:5.1f} {l['shot']:13} {l['text']}")
print('total', round(total, 1))
