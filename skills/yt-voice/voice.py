#!/usr/bin/env python3
"""voice.py - Kazakh speech from text, in a stock voice or in the user's own.

    python3 voice.py setup                             # once per machine: packages and models
    python3 voice.py save rec.m4a --to 9.6 --text "..."  # keep the user's voice, see below
    python3 voice.py say "Сәлем, достар!" --out a.mp3  # their voice if one is saved, else a stock one
    python3 voice.py say --file script.txt --out a.mp3 --voice 1 --speed 1.1

    --voice me|0..5    me is the saved voice. 0 and 1 are male, 2 to 5 are female.
    --speed N          1.0 is normal, 1.2 is faster
    --out FILE         .mp3, .m4a or .wav

TWO ENGINES. The stock voices are Piper: fast, and fine for a video that earns money. The user's own
voice is OmniVoice, which copies tone and manner from a few seconds of speech. Its model is licensed
CC BY-NC 4.0: NOT for a monetised video, an ad or client work. say prints which one was used.

SAVING. OmniVoice listens to a clip of 3 to 12 s and must know exactly what is said in it. --text is
the words from the start of the recording up to --to, which has to fall in a pause. Leave --to out on
a long recording and save lists the pauses. The full recording is kept too.

Everything runs on this machine, on the CPU. No recording is uploaded to a speech service. The voice
is stored with the memory (see yt-memory), in the user's private repo, never here.

The stock voices are trained on ISSAI KazakhTTS, CC BY 4.0: credit it in the video's description.
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "yt-memory"))
import memory  # noqa: E402

HOME = Path(os.environ.get("YT_VOICE_HOME", "~/.cache/yt-voice")).expanduser()
PY = HOME / "venv/bin/python"
PACKAGES = ["piper-tts==1.9.2", "omnivoice==0.2.1", "torch==2.16.0", "torchaudio==2.11.1",
            "transformers==5.27.1", "librosa==1.0.1", "soundfile==0.14.0"]
OMNIVOICE, OMNIVOICE_COMMIT = "k2-fsa/OmniVoice", "3fc979d1cd72492cd679c5ac2611e0d7ac047ba1"
HF = "https://huggingface.co"
PIPER = f"{HF}/rhasspy/piper-voices/resolve/main/kk/kk_KZ/issai/high/kk_KZ-issai-high.onnx"
MODELS = {
    "kk.onnx": (PIPER, "4dee767c893e8535da821447d12cb030e3569e11254c14030a1da5d8b2222c16"),
    "kk.onnx.json": (PIPER + ".json", "eb145ac8712b87beda9f0266e95b98cad76acce89d4626cd8b1408234e9842f0"),
}
STOCK = 6
FULL, CLIP, WORDS = "voice/sample.wav", "voice/clip.wav", "voice/clip.txt"
MIN_CLIP, MAX_CLIP = 3, 12
# Diffusion steps. More is slower. This is the count the user approved by ear.
STEPS = 24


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
    for tool in ("uv", "curl", "ffmpeg"):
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
    print("installing packages (several GB, a few minutes the first time)", flush=True)
    if not PY.exists():
        run("uv", "venv", "-q", "--python", "3.12", HOME / "venv")
    run("uv", "pip", "install", "-q", "--python", PY, *PACKAGES)
    print("downloading OmniVoice (3 GB)", flush=True)
    # The default Xet transfer uses a host that cloud sessions often block; plain HTTPS works.
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    run(PY, "-c", "import sys; from huggingface_hub import snapshot_download as d; "
        "d(sys.argv[1], revision=sys.argv[2], local_dir=sys.argv[3])", OMNIVOICE, OMNIVOICE_COMMIT, HOME / "omnivoice")
    print("ready")


def pauses(path):
    """The middle of each pause of 0.3 s or more, in seconds."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "silencedetect=n=-35dB:d=0.3",
                        "-f", "null", "-"], capture_output=True, text=True)
    ends = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", r.stderr)
    return [round(float(end) - float(length) / 2, 1) for end, length in ends]


def save(source, text, to):
    if not Path(source).is_file():
        sys.exit(f"no such file: {source}")
    store = memory.store()
    import soundfile
    with tempfile.TemporaryDirectory() as tmp:
        full, clip = Path(tmp) / "full.wav", Path(tmp) / "clip.wav"
        # Level the loudness first, or a quiet phone recording is all trimmed away as silence.
        trim = "silenceremove=start_periods=1:start_threshold=-45dB"
        run("ffmpeg", "-v", "error", "-y", "-i", source, "-vn", "-af",
            f"loudnorm,{trim},areverse,{trim},areverse", "-ac", 1, "-ar", 24000, full)
        seconds = soundfile.info(full).duration
        end = min(to or seconds, seconds)
        if not MIN_CLIP <= end <= MAX_CLIP:
            spots = [p for p in pauses(full) if MIN_CLIP <= p <= MAX_CLIP]
            sys.exit(f"the clip would be {end:.1f} s; it has to be {MIN_CLIP} to {MAX_CLIP} s. "
                     f"Pauses to cut at with --to: {', '.join(map(str, spots)) or 'none found'}")
        if not text:
            sys.exit(f"--text is needed: the exact words said in the first {end:.1f} s")
        run("ffmpeg", "-v", "error", "-y", "-i", full, "-t", end, clip)
        (store / CLIP).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(full, store / FULL)
        shutil.copyfile(clip, store / CLIP)
        (store / WORDS).write_text(re.sub(r"\s+", " ", text).strip() + "\n", encoding="utf-8")
    print(f"voice saved: a {end:.1f} s clip of a {seconds:.0f} s recording")
    memory.sync(store, [FULL, CLIP, WORDS], "Update voice")


def pieces(paragraph, limit=180):
    """Whole sentences, joined up to the limit: short enough to be steady, long enough to flow."""
    out = []
    for sentence in re.split(r"(?<=[.!?…])\s+", paragraph):
        if out and len(out[-1]) + len(sentence) < limit:
            out[-1] += " " + sentence
        else:
            out.append(sentence)
    return out


def own_voice(store, paragraphs, speed):
    """Yields the audio of each paragraph, at 24 kHz."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    import numpy as np, torch
    from omnivoice import OmniVoice
    # bf16 is several times faster, but only on a processor that has it.
    cpu = Path("/proc/cpuinfo")
    fast = cpu.exists() and "avx512_bf16" in cpu.read_text()
    model = OmniVoice.from_pretrained(str(HOME / "omnivoice"), device_map="cpu",
                                      dtype=torch.bfloat16 if fast else torch.float32)
    words = (store / WORDS).read_text(encoding="utf-8").strip()
    prompt = model.create_voice_clone_prompt(ref_audio=str(store / CLIP), ref_text=words)
    total, done = sum(len(pieces(p)) for p in paragraphs), 0
    for paragraph in paragraphs:
        parts = []
        for piece in pieces(paragraph):
            torch.manual_seed(7)
            audio = model.generate(text=piece, voice_clone_prompt=prompt, language="kk", num_step=STEPS, speed=speed)[0]
            parts += [audio, np.zeros(4800, dtype=audio.dtype)]
            done += 1
            print(f"{done}/{total}", flush=True)
        yield np.concatenate(parts[:-1])


def stock_voice(speaker, paragraphs, speed, tmp):
    import soundfile, wave
    from piper import PiperVoice, SynthesisConfig
    piper = PiperVoice.load(str(HOME / "kk.onnx"))
    for paragraph in paragraphs:
        wav = Path(tmp) / "piece.wav"
        with wave.open(str(wav), "wb") as w:
            piper.synthesize_wav(paragraph, w, syn_config=SynthesisConfig(speaker_id=speaker, length_scale=1 / speed))
        yield soundfile.read(wav, dtype="float32")[0]


def say(text, out, voice, speed):
    import numpy as np, soundfile
    store = memory.store()
    saved = (store / CLIP).exists() and (store / WORDS).exists()
    voice = voice or ("me" if saved else "1")
    paragraphs = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if voice == "me":
        if not saved:
            sys.exit("no saved voice yet: run save with a recording first")
        if found := re.findall(r"\S*[\d%$₸€№]\S*", text):
            sys.exit(f"write these out in words, this voice misreads them: {', '.join(found)}")
    with tempfile.TemporaryDirectory() as tmp:
        rate = 24000 if voice == "me" else 22050
        audio = own_voice(store, paragraphs, speed) if voice == "me" else stock_voice(int(voice), paragraphs, speed, tmp)
        parts = []
        for paragraph in audio:
            parts += [paragraph, np.zeros(int(rate * 0.45), dtype="float32")]
        joined = np.concatenate(parts[:-1])
        soundfile.write(Path(tmp) / "joined.wav", joined, rate)
        Path(out).resolve().parent.mkdir(parents=True, exist_ok=True)
        run("ffmpeg", "-v", "error", "-y", "-i", Path(tmp) / "joined.wav", "-af", "loudnorm=I=-16:TP=-1.5", "-ar", 44100, out)
    print(f"{out}: {len(joined) / rate:.1f} s, voice {voice}")
    print("LICENCE: " + ("CC BY-NC, not for a monetised video" if voice == "me" else "credit ISSAI KazakhTTS, CC BY 4.0"))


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
        if not PY.exists() or not all((HOME / m).exists() for m in (*MODELS, "omnivoice/config.json")):
            sys.exit("not set up on this machine yet: run  python3 voice.py setup")
        os.execv(PY, [str(PY), "-W", "ignore", str(Path(__file__).resolve()), *a])
    if a[0] == "save":
        text, to = option(a, "--text"), option(a, "--to")
        if to and not re.fullmatch(r"\d+(\.\d+)?", to):
            sys.exit("--to takes seconds, such as 9.6")
        if len(a) == 2:
            return save(a[1], text, float(to) if to else None)
    if a[0] == "say":
        source, out = option(a, "--file"), option(a, "--out", "voice.mp3")
        voice, speed = option(a, "--voice"), option(a, "--speed", "1.0")
        if voice not in (None, "me", *map(str, range(STOCK))):
            sys.exit(f"--voice takes me or 0 to {STOCK - 1}")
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
