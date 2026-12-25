# Voices the dialogue. Usage: python speak.py <voice model .onnx> <out dir>
import sys, json, wave, subprocess, numpy as np
from piper import PiperVoice, SynthesisConfig
model, out = sys.argv[1], sys.argv[2]
v = PiperVoice.load(model)
SPEAKER = {'H': 1, 'C': 3}          # H: male (M1 Iseke), C: female (F1 Raya)
SAY = {'AI-МЕН': 'эй ай мен', 'AI-дың': 'эй айдың', 'AI-ды': 'эй айды', 'AI-ға': 'эй айға', 'AI': 'эй ай', 'Claude-пын': 'Клодпын', 'Claude': 'Клод', 'Anthropic': 'Антропик'}
def deepen(x, sr):
    # host: lower and heavier (about 2 semitones down), warm lows, softened highs
    f = (f'asetrate={int(sr * .885)},aresample={sr},atempo=1.06,highpass=f=55,equalizer=f=130:t=q:w=1:g=4,'
         'equalizer=f=3200:t=q:w=1:g=-2.5,treble=g=-4:f=6000,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120')
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af', f, '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()
t, lines, chapters, track, sr, ch, n = 0.0, [], [], [], 22050, '', 0
for row in open('dialog.txt', encoding='utf8').read().strip().split('\n'):
    if row.startswith('#'):
        ch = row[2:].replace('САЛЕМ', 'СҰХБАТ'); chapters.append([t, ch]); t += 1.6; continue
    who, text = row.split('|'); spoken = text
    for k, s in SAY.items(): spoken = spoken.replace(k, s)
    parts = list(v.synthesize(spoken, SynthesisConfig(speaker_id=SPEAKER[who], length_scale=1.08)))
    sr = parts[0].sample_rate
    x = np.concatenate([np.concatenate([p.audio_float_array, np.zeros(int(sr * .18), np.float32)]) for p in parts])
    if who == 'H': x = deepen(x, sr)
    x = x / max(np.abs(x).max(), 1e-6) * .85
    lead = .7 if who == 'C' else .25
    start = t + lead
    step = sr // 20                                  # mouth envelope, 20 values a second
    env = [float(np.sqrt(np.mean(x[i:i + step] ** 2))) for i in range(0, len(x), step)]
    top = np.percentile(env, 95)
    lines.append(dict(who=who, text=text, ch=ch, chFrom=chapters[-1][0], **{'from': t}, start=start, end=start + len(x) / sr, env=[round(min(1, e / top), 2) for e in env]))
    track.append((start, x)); t = start + len(x) / sr + .3
total = t + 2
mix = np.zeros(int(total * sr), np.float32)
for s, x in track: mix[int(s * sr):int(s * sr) + len(x)] += x
rng = np.random.default_rng(1)
for s, _ in chapters:                                # soft whoosh on each chapter card
    m = int(.55 * sr); noise = np.convolve(rng.standard_normal(m), np.ones(12) / 12, 'same')
    i = int(s * sr); mix[i:i + m] += (noise * np.sin(np.linspace(0, np.pi, m)) ** 2 * .18).astype(np.float32)
with wave.open(f'{out}/voice.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump(dict(total=total, lines=lines, chapters=chapters), open(f'{out}/timing.json', 'w'), ensure_ascii=False)
print('seconds', round(total), {c: round(s) for s, c in chapters})
