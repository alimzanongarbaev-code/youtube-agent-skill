#!/usr/bin/env python3
"""voice.py - Kazakh speech from text, in a stock voice or in the user's own.

    python3 voice.py setup                             # once per machine: packages and models
    python3 voice.py save recording.m4a                # keep the user's voice sample
    python3 voice.py say "Сәлем, достар!" --out a.mp3  # their voice if one is saved, else a stock one
    python3 voice.py say --file script.txt --out a.mp3 --voice 1 --speed 1.1

    --voice me|0..5    me is the saved sample. 0 and 1 are male, 2 to 5 are female.
    --speed N          1.0 is normal, 1.2 is faster
    --out FILE         .mp3, .m4a or .wav

HOW IT WORKS. Piper reads the text in Kazakh, then OpenVoice V2 moves that speech to the tone of the
saved sample. It carries the tone of a voice, not its accent or its habits: the rhythm stays Piper's.
Everything runs on this machine, on the CPU. No recording is uploaded to a speech service.

LICENCES. OpenVoice V2 is MIT. The Kazakh voices are trained on ISSAI KazakhTTS, CC BY 4.0, so credit
"ISSAI KazakhTTS" in the description of a video that uses this.

THE SAMPLE is stored with the memory (see yt-memory), in the user's private repo, never here.
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "yt-memory"))
import memory  # noqa: E402

HOME = Path(os.environ.get("YT_VOICE_HOME", "~/.cache/yt-voice")).expanduser()
PY = HOME / "venv/bin/python"
OPENVOICE = HOME / "OpenVoice"
OPENVOICE_COMMIT = "74a1d147b17a8c3092dd5430504bd83ef6c7eb23"
PACKAGES = ["piper-tts==1.9.2", "torch==2.16.0", "librosa==1.0.1", "soundfile==0.14.0"]
HF = "https://huggingface.co"
PIPER = f"{HF}/rhasspy/piper-voices/resolve/main/kk/kk_KZ/issai/high/kk_KZ-issai-high.onnx"
CONVERTER = f"{HF}/myshell-ai/OpenVoiceV2/resolve/main/converter"
MODELS = {
    "kk.onnx": (PIPER, "4dee767c893e8535da821447d12cb030e3569e11254c14030a1da5d8b2222c16"),
    "kk.onnx.json": (PIPER + ".json", "eb145ac8712b87beda9f0266e95b98cad76acce89d4626cd8b1408234e9842f0"),
    "converter.json": (f"{CONVERTER}/config.json", "9dfff60350b8c63f2c664efd92a61b2516efb22671466960f0e5dfebd881fa47"),
    "converter.pth": (f"{CONVERTER}/checkpoint.pth", "9652c27e92b6b2a91632590ac9962ef7ae2b712e5c5b7f4c34ec55ee2b37ab9e"),
}
# Median pitch of each stock voice in Hz. The one nearest the user's own is converted.
PITCH = [148, 121, 220, 214, 222, 180]
SAMPLE = "voice/sample.wav"
MIN_SECONDS, MAX_SECONDS = 10, 180


def run(*cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{Path(str(cmd[0])).name} failed: {(r.stderr or r.stdout).strip()[-600:]}")
    return r.stdout


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def setup():
    for tool in ("uv", "git", "curl", "ffmpeg"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is not installed")
    HOME.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in MODELS.items():
        path = HOME / name
        if path.exists() and sha256(path) == digest:
            continue
        print("downloading", name, flush=True)
        part = HOME / (name + ".part")
        run("curl", "-fsSL", "--retry", "3", "-o", part, url)
        if sha256(part) != digest:
            sys.exit(f"{name} is not the file this was tested with; not using it")
        part.replace(path)
    if not OPENVOICE.exists():
        run("git", "clone", "-q", "https://github.com/myshell-ai/OpenVoice", OPENVOICE)
    run("git", "-C", OPENVOICE, "checkout", "-q", OPENVOICE_COMMIT)
    print("installing packages (several GB, a few minutes the first time)", flush=True)
    if not PY.exists():
        run("uv", "venv", "-q", "--python", "3.12", HOME / "venv")
    run("uv", "pip", "install", "-q", "--python", PY, *PACKAGES)
    print("ready")


def pitch(path):
    import librosa, numpy as np
    y, sr = librosa.load(path, sr=16000)
    f0, voiced, _ = librosa.pyin(y, fmin=60, fmax=400, sr=sr)
    return float(np.median(f0[voiced])) if voiced.any() else 0.0


class Converter:
    """OpenVoice V2's tone converter, loaded without the language packages its own API pulls in."""

    def __init__(self):
        import torch
        # OpenVoice decorates one helper with torch.jit.script, which newer torch has removed.
        if not hasattr(torch.jit, "script"):
            torch.jit.script = lambda f: f
        sys.path.insert(0, str(OPENVOICE))
        from openvoice import utils
        from openvoice.mel_processing import spectrogram_torch
        from openvoice.models import SynthesizerTrn
        self.torch, self.spectrogram = torch, spectrogram_torch
        h = utils.get_hparams_from_file(str(HOME / "converter.json"))
        self.d = h.data
        self.net = SynthesizerTrn(0, self.d.filter_length // 2 + 1, n_speakers=self.d.n_speakers, **h.model).eval()
        self.net.load_state_dict(torch.load(HOME / "converter.pth", map_location="cpu", weights_only=True)["model"])

    def spec(self, path):
        import librosa
        y = self.torch.FloatTensor(librosa.load(path, sr=self.d.sampling_rate)[0])[None]
        return self.spectrogram(y, self.d.filter_length, self.d.sampling_rate, self.d.hop_length,
                                self.d.win_length, center=False)

    def tone(self, path):
        with self.torch.no_grad():
            return self.net.ref_enc(self.spec(path).transpose(1, 2)).unsqueeze(-1)

    def convert(self, path, source, target):
        with self.torch.no_grad():
            s = self.spec(path)
            n = self.torch.LongTensor([s.size(-1)])
            return self.net.voice_conversion(s, n, sid_src=source, sid_tgt=target, tau=0.3)[0][0, 0].numpy()


def save(source):
    if not Path(source).is_file():
        sys.exit(f"no such file: {source}")
    store = memory.store()
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "sample.wav"
        # Level the loudness first, or a quiet phone recording is all trimmed away as silence.
        trim = "silenceremove=start_periods=1:start_threshold=-45dB"
        run("ffmpeg", "-v", "error", "-y", "-i", source, "-vn", "-t", MAX_SECONDS, "-af",
            f"loudnorm,{trim},areverse,{trim},areverse", "-ac", 1, "-ar", 24000, wav)
        import soundfile
        seconds = soundfile.info(wav).duration
        if seconds < MIN_SECONDS:
            sys.exit(f"only {seconds:.0f} s of sound; {MIN_SECONDS} s is the least that works, 30 to 60 s is better")
        hz = pitch(wav)
        if not hz:
            sys.exit("no speech found in this recording")
        dest = store / SAMPLE
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(wav, dest)
    print(f"voice saved: {seconds:.0f} s, median pitch {hz:.0f} Hz")
    memory.sync(store, [SAMPLE], "Update voice sample")


def say(text, out, voice, speed):
    import numpy as np, soundfile, wave
    from piper import PiperVoice, SynthesisConfig
    sample = memory.store() / SAMPLE
    if voice is None:
        voice = "me" if sample.exists() else "1"
    if voice == "me":
        if not sample.exists():
            sys.exit("no saved voice yet: run save with a recording first")
        hz = pitch(sample)
        base = min(range(len(PITCH)), key=lambda i: abs(np.log(PITCH[i] / hz)))
        converter = Converter()
        target = converter.tone(sample)
    else:
        base = int(voice)
    piper = PiperVoice.load(str(HOME / "kk.onnx"))
    config = SynthesisConfig(speaker_id=base, length_scale=1 / speed)
    parts, rate = [], piper.config.sample_rate
    with tempfile.TemporaryDirectory() as tmp:
        for paragraph in filter(None, (p.strip() for p in re.split(r"\n\s*\n", text))):
            wav = Path(tmp) / f"{len(parts)}.wav"
            with wave.open(str(wav), "wb") as w:
                piper.synthesize_wav(re.sub(r"\s+", " ", paragraph), w, syn_config=config)
            if voice == "me":
                parts.append(converter.convert(wav, converter.tone(wav), target))
                rate = converter.d.sampling_rate
            else:
                parts.append(soundfile.read(wav, dtype="float32")[0])
            parts.append(np.zeros(int(rate * 0.45), dtype="float32"))
        joined = Path(tmp) / "joined.wav"
        soundfile.write(joined, np.concatenate(parts[:-1]), rate)
        Path(out).resolve().parent.mkdir(parents=True, exist_ok=True)
        run("ffmpeg", "-v", "error", "-y", "-i", joined, "-af", "loudnorm=I=-16:TP=-1.5", "-ar", 44100, out)
    seconds = soundfile.info(out).duration if out.endswith((".wav", ".mp3")) else sum(map(len, parts)) / rate
    print(f"{out}: {seconds:.1f} s, voice {voice}" + (f" (over stock voice {base})" if voice == "me" else ""))


def option(a, name, default=None):
    if name not in a:
        return default
    i = a.index(name)
    if i + 1 >= len(a):
        sys.exit(f"{name} needs a value")
    value = a[i + 1]
    del a[i:i + 2]
    return value


def main():
    a = sys.argv[1:]
    if a == ["setup"]:
        return setup()
    if not a or a[0] not in ("save", "say"):
        print(__doc__)
        sys.exit(1)
    # Everything past here needs the packages, which live in their own environment.
    if Path(sys.prefix).resolve() != (HOME / "venv").resolve():
        if not PY.exists() or not all((HOME / m).exists() for m in MODELS):
            sys.exit("not set up on this machine yet: run  python3 voice.py setup")
        os.execv(PY, [str(PY), "-W", "ignore", str(Path(__file__).resolve()), *a])
    if a[0] == "save" and len(a) == 2:
        return save(a[1])
    if a[0] == "say":
        source, out = option(a, "--file"), option(a, "--out", "voice.mp3")
        voice, speed = option(a, "--voice"), option(a, "--speed", "1.0")
        if voice not in (None, "me", *map(str, range(len(PITCH)))):
            sys.exit(f"--voice takes me or 0 to {len(PITCH) - 1}")
        if not re.fullmatch(r"\d+(\.\d+)?", speed) or not 0.5 <= float(speed) <= 2:
            sys.exit("--speed takes 0.5 to 2")
        if not out.endswith((".mp3", ".m4a", ".wav")):
            sys.exit("--out must end in .mp3, .m4a or .wav")
        if (source is None) == (len(a) == 1):
            sys.exit("give the text, or --file, one of the two")
        text = Path(source).read_text(encoding="utf-8") if source else " ".join(a[1:])
        if not text.strip():
            sys.exit("nothing to say")
        return say(text, out, voice, float(speed))
    print(__doc__)
    sys.exit(1)


if __name__ == "__main__":
    main()
