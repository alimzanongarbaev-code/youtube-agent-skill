#!/usr/bin/env python3
"""title.py - lint a YouTube title and thumbnail pairing before you publish it.

    python3 title.py --title "..." --thumb "AI RAN IT"
    python3 title.py titles.txt            # one per line, ranked
    python3 title.py --title "..." --json

The pairing is the unit, not the title. A title that repeats the thumbnail text wastes half the
click surface, and that is the single most common mistake this checks for.

Length: YouTube truncates around 60 characters on desktop search and around 40 on a mobile home
feed. Both limits are reported because they are different failures - a desktop truncation loses the
tail, a mobile one can lose the subject.

Works on any alphabet. Kazakh gets its own filler and vague lists, and its case, plural and
possessive endings are looked through, so "видео" on the thumbnail matches "видеоны" in the title.
"""
import json, re, sys, os, unicodedata

DESKTOP, MOBILE, HARD = 60, 40, 100
VAGUE = {"amazing","incredible","insane","crazy","huge","massive","ultimate","best","powerful",
         "secret","revolutionary","mindblowing","epic","perfect","complete","everything",
         "керемет","ғажап","таңғажайып","тамаша","үздік","мықты","құпия","бәрі","барлығы"}
STOP = {"the","a","an","of","for","to","in","on","and","or","is","are","with","your","you","my","i",
        "this","that","it","how","what","why",
        "және","мен","бен","пен","немесе","бірақ","үшін","туралы","бұл","осы","сол","ол","бір","ғана",
        "өте","да","де","та","те","ма","ме","ба","бе","па","пе","сен","сіз","біз","менің","сенің",
        "сіздің","біздің","қалай","не","неге","қандай","қашан","қайда","кім"}

# Kazakh noun endings: plural, then possessive, then case. Only stems of four letters or more are
# cut, because below that the endings collide with real words (бал "honey" / бала "child").
PLURAL = "(?:лар|лер|дар|дер|тар|тер)"
POSS = "(?:ымыз|іміз|мыз|міз|ыңыз|іңіз|ңыз|ңіз|сы|сі|ым|ім|ың|ің|ы|і|м|ң)"
CASE = ("(?:ның|нің|дың|дің|тың|тің|ға|ге|қа|ке|ны|ні|ды|ді|ты|ті|дағы|дегі|тағы|тегі|да|де|та|те|"
        "дан|ден|тан|тен|нан|нен|мен|бен|пен)")
CASE_AFTER_POSS = f"(?:{CASE}|ндағы|ндегі|нда|нде|на|не|а|е|н)"
ENDING = re.compile(f"{PLURAL}?(?:{POSS}{CASE_AFTER_POSS}?|{CASE})?")
SOFTENED = {"б": "п", "г": "к", "ғ": "қ"}   # кітап -> кітабы

def words(t):
    return re.findall(r"(?:[^\W_]|')+", unicodedata.normalize("NFC", t).lower())

def stems(w):
    """The word itself plus every stem left by cutting a Kazakh ending off it."""
    out = {w}
    if re.fullmatch("[а-яёәғқңөұүһі]+", w):
        for i in range(4, len(w)):
            if ENDING.fullmatch(w, i):
                out.add(w[:i])
                out.add(w[:i-1] + SOFTENED.get(w[i-1], w[i-1]))
    return out

def check(title, thumb=None):
    t = unicodedata.normalize("NFC", title.strip())
    n = len(t)
    issues, good = [], []
    if n > HARD: issues.append(("length", f"{n} characters - YouTube's hard limit is {HARD}"))
    elif n > DESKTOP: issues.append(("length", f"{n} characters - desktop search cuts near {DESKTOP}"))
    else: good.append(f"{n} characters, inside the {DESKTOP}-character desktop cut")
    if n > MOBILE:
        head = t[:MOBILE].rsplit(" ", 1)[0]
        issues.append(("mobile", f'a mobile feed shows about "{head}..." - check the subject survives'))
    caps = [w for w in t.split() if len(w) > 2 and w.isupper()]
    if len(caps) > 2: issues.append(("shouting", f"{len(caps)} all-caps words - two is the ceiling before it reads as spam"))
    elif caps: good.append(f"{len(caps)} all-caps word for emphasis")
    v = [w for w in words(t) if stems(w) & VAGUE]
    if v: issues.append(("vague", f"{', '.join(sorted(set(v)))} - swap for a number, a name or a date"))
    nums = re.findall(r"\d[\d,.]*%?", t)
    if nums: good.append(f"carries a concrete figure ({', '.join(nums[:3])})")
    else: issues.append(("no-number", "no number, date or name - the most reliable single fix"))
    if t.endswith("?"): good.append("open question in the title")
    front = [w for w in words(t)[:3] if w not in STOP]
    if not front: issues.append(("front-load", "the first three words are all filler - move the subject forward"))
    if thumb:
        tw, hw = set(words(t)) - STOP, set(words(thumb)) - STOP
        on_thumb = set().union(*map(stems, hw))
        shared = {w for w in tw if stems(w) & on_thumb}
        if shared:
            issues.append(("duplicate", f"thumbnail repeats the title on {', '.join(sorted(shared))} - "
                                        "the thumbnail should say what the title does not"))
        else:
            good.append("thumbnail and title carry different words")
        if len(words(thumb)) > 4:
            issues.append(("thumb-length", f"{len(words(thumb))} words on the thumbnail - three is the ceiling at feed size"))
    score = max(0, min(100, 100 - 14 * len(issues) + 4 * len(good)))
    return {"title": t, "chars": n, "score": score, "issues": issues, "good": good}

def show(r):
    print(f'\n  "{r["title"]}"')
    print(f"  {r['chars']} chars   score {r['score']}/100")
    for k, m in r["issues"]: print(f"    x  {k:<12} {m}")
    for m in r["good"]:      print(f"    ok              {m}")

def main():
    a = sys.argv[1:]
    as_json = "--json" in a; a = [x for x in a if x != "--json"]
    thumb = a[a.index("--thumb") + 1] if "--thumb" in a else None
    if "--title" in a:
        rows = [check(a[a.index("--title") + 1], thumb)]
    elif a and os.path.exists(a[0]):
        rows = [check(l, thumb) for l in open(a[0], encoding="utf-8-sig").read().splitlines() if l.strip()]
    else:
        print(__doc__); sys.exit(1)
    rows.sort(key=lambda r: -r["score"])
    if as_json: print(json.dumps(rows, indent=1)); return
    for r in rows: show(r)
    print()

if __name__ == "__main__":
    main()
