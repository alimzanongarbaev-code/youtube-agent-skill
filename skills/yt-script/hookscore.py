#!/usr/bin/env python3
"""hookscore.py - score a YouTube hook before you waste a take on it.

Five properties, 0-100 each, and a verdict that is 60% the mean and 40% the weakest one. The
weakest-link weighting is deliberate: a hook with four strong properties and one dead one is a hook
that leaks at the dead one, and averaging hides that.

    python3 hookscore.py hooks.txt            # one hook per line, ranked
    python3 hookscore.py --hook "one line"    # score a single hook
    python3 hookscore.py --json hooks.txt     # machine-readable

WHAT THIS CAN AND CANNOT TELL YOU. Measured against 74 real short-form hooks (first 15 seconds of
auto-captions, top-8 and bottom-8 by views across five channels): it separates deliberately bad
hooks from real ones well, and it separates a creator's own hits from their own misses barely at
all. Treat a low score as a reason to look again, never a high score as a promise.

KAZAKH. A hook written mostly in Cyrillic is read with Kazakh word lists, Kazakh verb and possessive
endings for "you", and a shorter word band. None of that has been measured against real videos: use
it to compare your own hooks with each other, not as a grade.
"""
import json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
FORMULAS = json.load(open(os.path.join(HERE, "hooks.json"), encoding="utf-8"))["hooks"]

FILLER = {"basically","actually","literally","just","really","very","so","kind","sort","like",
          "guys","hey","welcome","today","video","subscribe","channel"}
VAGUE = {"amazing","incredible","insane","crazy","huge","massive","game","changer","secret",
         "powerful","ultimate","best","revolutionary","mind","blowing","unbelievable"}
CONCRETE = re.compile(r"\b(\d[\d,.]*\s?(%|k|m|x|s|m|h)?|\$\d|\d+\s?(second|minute|hour|day|week|month|year)s?)\b", re.I)
YOU = re.compile(r"\b(you|your|you're|youre|yourself)\b", re.I)
STAKE = re.compile(r"\b(lose|lost|wasting|waste|quit|fail|broke|cost|risk|before|stop|never|die|dying|dead)\b", re.I)
CURIOSITY = re.compile(r"\b(why|how|what|which|until|before|but|nobody|almost|except|reason|actually)\b", re.I)

# Kazakh. Mostly stems matched from the front of the word, because the endings pile up behind them.
KK_FILLER = re.compile(r"\b(негізі|жалпы|жай ғана|өте|сәлем|достар|қош келді|бүгін|видео|арна|канал|жазылы[пңй]|"
                       r"подпис|короче|типа)", re.I)
KK_VAGUE = re.compile(r"\b(керемет|ғажап|таңғажайып|тамаша|үздік|мықты|құпия|сенгісіз|супер|бомба|шок)", re.I)
# "You" is usually an ending, not a word: видеоңыз, жасайсыз, арнаңды. The first lookahead drops nouns that
# only look like it (теңіз "sea"), the second the "-less" adjectives (сапасыз "low-quality").
KK_YOU = re.compile(
    r"\b(?:сен|сенің|сені|саған|сенде|сенен|сіз|сіздің|сізді|сізге|сізде|сізден|сендер\w*|сіздер\w*|өзің\w*|"
    r"(?!теңіз|маңыз|аңыз|алаң)(?:\w+ң[ыі]з|\w{3,}[аәоөеуүұ]ң)(?:ның|нің|дың|дің|ды|ді|ға|ге|да|де|дан|ден|бен|мен)?|"
    r"(?!арна|сапа|пайда|баға|қате|мағына|шара|ақша|камера|нәтиже)\w+(?:й|а|е|ған|ген|қан|кен)(?:сыз|сіз|сың|сің))\b", re.I)
KK_STAKE = re.compile(r"\b(жоғалт|жоғалд|ысырап|босқа|бекер|тоқта|қате|шығын|зиян|қауіп|қауп|тәуекел|ешқашан|"
                      r"бұрын|өліп|өледі|өлді|құла(?!қ)|сәтсіз|айырыл|жабыл|тастап|тастай|тастады)", re.I)
KK_CURIOSITY = re.compile(r"\b(неге|неліктен|қалай|не|нені|қандай|қай|қайсы\w*|қанша|дейін|бірақ|алайда|ешкім\w*|"
                          r"дерлік|(?<!, )себе[бп]\w*)\b", re.I)
KK_CLOSED = re.compile(r"\b(өйткені|сондықтан)\b|, себебі\b", re.I)

def kazakh(t):
    return len(re.findall(r"[а-яёәғқңөұүһі]", t, re.I)) > len(re.findall(r"[a-z]", t, re.I))

def words(t): return re.findall(r"(?:[^\W_]|['%$.])+", t.lower())

def specificity(t):
    w = words(t)
    if not w: return 0
    nums = len(CONCRETE.findall(t))
    vague = sum(1 for x in w if x in VAGUE)
    filler = sum(1 for x in w if x in FILLER)
    if kazakh(t):
        vague, filler = vague + len(KK_VAGUE.findall(t)), filler + len(KK_FILLER.findall(t))
    s = 34 + nums * 22 - vague * 16 - filler * 5
    # proper nouns that are not sentence-initial read as named things
    s += min(18, 6 * sum(1 for x in t.split()[1:] if x[:1].isupper()))
    return max(0, min(100, s))

def address(t):
    you = KK_YOU if kazakh(t) else YOU
    n = len(you.findall(t))
    first = 30 if you.search(" ".join(t.split()[:6])) else 0
    return max(0, min(100, 26 + n * 20 + first))

def stakes(t):
    n = len((KK_STAKE if kazakh(t) else STAKE).findall(t))
    return max(0, min(100, 22 + n * 26 + (14 if CONCRETE.search(t) else 0)))

def curiosity(t):
    n = len((KK_CURIOSITY if kazakh(t) else CURIOSITY).findall(t))
    q = 18 if t.strip().endswith("?") else 0
    # a hook that resolves itself has no gap left
    closed = -18 if re.search(r"\b(because|so that|which means)\b", t, re.I) or (kazakh(t) and KK_CLOSED.search(t)) else 0
    return max(0, min(100, 24 + n * 17 + q + closed))

def brevity(t):
    n = len(words(t))
    if n == 0: return 0
    # 9-24 words is the band a spoken hook lands in at ~150wpm inside 10 seconds
    # Kazakh words are longer and carry more each, so its band is shorter. An estimate, not a measurement.
    lo, hi = (6, 17) if kazakh(t) else (9, 24)
    if lo <= n <= hi: return 100
    if n < lo: return max(30, 100 - (lo - n) * 11)
    return max(10, 100 - (n - hi) * 7)

PROPS = [("SPECIFICITY", specificity), ("ADDRESS", address), ("STAKES", stakes),
         ("CURIOSITY", curiosity), ("BREVITY", brevity)]

def classify(t):
    best, hits = None, 0
    for f in FORMULAS:
        n = sum(1 for p in f["match"] if re.search(p, t, re.I))
        if n > hits: best, hits = f, n
    return (best["name"] if best else "Unclassified"), hits

def score(t):
    t = unicodedata.normalize("NFC", t)
    parts = {n: fn(t) for n, fn in PROPS}
    vals = list(parts.values())
    verdict = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals))
    name, hits = classify(t)
    return parts, verdict, name, hits

def band(v): return "STRONG" if v >= 72 else "WORKABLE" if v >= 55 else "WEAK"

def report(t, parts, verdict, name, hits):
    print(f"\n  {t.strip()}")
    print(f"  {'-' * min(72, max(20, len(t.strip())))}")
    for k, v in parts.items():
        print(f"    {k:<12} {v:3d}  {'#' * (v // 5)}")
    print(f"    {'VERDICT':<12} {verdict:3d}  {band(verdict)}")
    print(f"    formula      {name}" + (f"  ({hits} pattern{'s' if hits != 1 else ''} matched)" if hits else "  (no formula matched - that is usually a summary, not a hook)"))
    low = min(parts, key=parts.get)
    print(f"    weakest      {low} - {(FIX_KK if kazakh(t) else {}).get(low, FIX[low])}")

FIX = {
 "SPECIFICITY": "swap one adjective for a number, a name or a date",
 "ADDRESS": "say 'you' in the first six words",
 "STAKES": "name what it costs them to keep doing it the current way",
 "CURIOSITY": "cut the half of the sentence that answers itself",
 "BREVITY": "9 to 24 words. Read it out loud and stop where you run out of breath",
}
FIX_KK = {
 "ADDRESS": "put 'you' in the first six words: сіз / сен, or the ending (видеоңыз, жасайсыз)",
 "BREVITY": "6 to 17 words in Kazakh. Read it out loud and stop where you run out of breath",
}

def main():
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    if "--hook" in a:
        lines = [a[a.index("--hook") + 1]]
    elif a and os.path.exists(a[0]):
        lines = [l for l in open(a[0], encoding="utf-8-sig").read().splitlines() if l.strip()]
    else:
        print(__doc__); sys.exit(1 if not a else 0)
    out = []
    for t in lines:
        parts, verdict, name, hits = score(t)
        out.append({"hook": t.strip(), "properties": parts, "verdict": verdict,
                    "band": band(verdict), "formula": name, "matched": hits})
    out.sort(key=lambda r: -r["verdict"])
    if as_json:
        print(json.dumps([{k: v for k, v in r.items() if k != "matched"} for r in out], indent=1)); return
    for r in out:
        report(r["hook"], r["properties"], r["verdict"], r["formula"], r["matched"])
    if any(kazakh(r["hook"]) for r in out):
        print("\n  Kazakh scores are not calibrated on real videos. Compare hooks with each other; ignore the grade.")
    if len(out) > 1:
        print(f"\n  winner: {out[0]['hook'].strip()}  ({out[0]['verdict']}, {out[0]['band']})\n")

if __name__ == "__main__":
    main()
