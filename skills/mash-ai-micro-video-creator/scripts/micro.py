#!/usr/bin/env python3
"""AI micro video creator. An idea, lyrics or an .srt in, one long finished film out. MASHWOOD CREATIONS, MIT.

The agent reads the words and writes the story. This engine does the rest: exact times, checks, prompts for
Google Flow, the free credits day by day, sorting the downloaded clips, and joining them into one film.

  micro.py doctor                                       what is missing on this computer
  micro.py new     -p P --lyrics song.srt --song song.mp3 [--people "Bangladeshi"] [--look drama] [--tall] [--lively]
  micro.py new     -p P --idea "a boatman finds a letter" --length 64 [--drama] [--song music.mp3]
  micro.py check   -p P                                 is every line understood, is the story whole
  micro.py budget  -p P [--days 3] [--model veo-lite]   how many free days it takes, or fit it into N days
  micro.py desk    -p P                                 desk.html: every prompt with a copy button, day by day
  micro.py collect -p P --from DOWNLOADS [--what clips|pictures] [--only 3,4]
  micro.py swap    -p P 3 5                             two clips landed in each other's place
  micro.py sheet   -p P                                 all shots on one picture, to look at
  micro.py join    -p P [--draft] [--brand "NAME"] [--logo L.png] [--no-lyrics]    the one long film
"""
import argparse, datetime, difflib, json, math, os, re, shutil, subprocess, sys, unicodedata

VERSION = "1.0.0"
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.join(HERE, "..", "kit"); FONTS = os.path.abspath(os.path.join(HERE, "..", "fonts"))
FPS, MELT, SLOW = 24, .6, 1.25          # frames a second, dissolve, how far a clip may be slowed and still look natural
SIZES = {"far": "Extreme wide shot, the place fills the picture, people are small", "wide": "Wide shot, whole bodies and the place", "medium": "Medium shot from the waist up", "close": "Close-up of the face, eyes in the upper third", "detail": "Extreme close detail of hands or an object", "over": "Over-the-shoulder shot, one person soft in front, the other in focus"}
MOVES = {"still": "The camera stands still", "in": "The camera moves in very slowly", "side": "The camera glides very slowly sideways", "up": "The camera rises very slowly", "follow": "The camera follows at an even, slow pace"}
WILD = r"\b(shak(e|es|y|ing)|whip|strobe|flash(es|ing)?|crash zoom|fast zoom|glitch|neon|spin(s|ning)?)\b"
VIDEO, PICTURE = (".mp4", ".mov", ".webm", ".m4v"), (".png", ".jpg", ".jpeg", ".webp")
STORY = ("theme", "logline", "want", "obstacle", "turn", "ending", "thread")


def say(*a): print(*a, flush=True)
def load(p): return json.load(open(p, encoding="utf8"))
def save(x, p):
    json.dump(x, open(p + ".tmp", "w", encoding="utf8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)
def norm(s): return " ".join(re.sub(r"[^\w\u0900-\u0dff]+", " ", unicodedata.normalize("NFC", s).lower()).split())
def bangla(s): return bool(re.search(r"[\u0980-\u09ff]", s or ""))
def woman(c): return c.get("sex", "").lower().startswith(("w", "f", "g"))
def plan_of(P):
    if not os.path.exists(P + "/film.json"): raise SystemExit(f"There is no film in {P}. Start with: micro.py new -p {P} ...")
    return load(P + "/film.json")


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", f], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f"This file cannot be read: {f}\n{r.stderr.strip()[:300]}")
    j = json.loads(r.stdout); v = next((s for s in j.get("streams", []) if s["codec_type"] == "video"), {})
    return dict(seconds=float(j.get("format", {}).get("duration", 0) or 0), w=v.get("width"), h=v.get("height"), sound=any(s["codec_type"] == "audio" for s in j.get("streams", [])))


# ---------------------------------------------------------------- reading the words
def clock(s): return sum(float(x) * 60 ** i for i, x in enumerate(reversed(s.replace(",", ".").split(":"))))


def timed(t):
    """[(start, end, text)] from .srt, .vtt or .lrc. Empty when the text has no times."""
    out = []
    if "-->" in t:
        for b in re.split(r"\n\s*\n", t):
            m = re.search(r"([\d:.,]+)\s*-->\s*([\d:.,]+)[^\n]*\n(.+)", b, re.S)
            if m and (x := re.sub(r"<[^>]+>", "", " ".join(m[3].split()))): out.append((clock(m[1]), clock(m[2]), x))
        return sorted(out)
    for l in t.split("\n"):
        s = re.findall(r"\[(\d+:\d+(?:[.:]\d+)?)\]", l); x = " ".join(re.sub(r"[\[<][\d:.]+[\]>]", "", l).split())
        if x: out += [(clock(a), x) for a in s]
    out.sort(); return [(a, min(a + 6, out[i + 1][0]) if i + 1 < len(out) else a + 5, x) for i, (a, x) in enumerate(out)]


def rough(t, seconds):
    """Lyrics without times: spread over the song by length. Section tags are not sung. An empty line is a breath."""
    rows = [l.strip() for l in t.strip().split("\n")]; rows = [r for r in rows if not re.fullmatch(r"[\[(].*[\])]", r)]
    a, b = seconds * .07, seconds * .95; w = [max(6, len(r)) if r else 8 for r in rows]; k = (b - a) / max(1, sum(w)); out = []; at = a
    for r, n in zip(rows, w):
        if r: out.append((round(at, 2), round(at + n * k * .93, 2), r))
        at += n * k
    return out


def refrains(texts):
    ids, seen = [], []
    for t in map(norm, texts):
        k = next((i for i, s in enumerate(seen) if difflib.SequenceMatcher(None, s, t).ratio() > .84), None)
        if k is None: seen.append(t); k = len(seen) - 1
        ids.append(k)
    return [k if ids.count(k) > 1 else None for k in ids]


def longest(m): return m["seconds"][-1] * SLOW - MELT


def slots(lines, duration, most):
    """Shots without a hole from the first to the last second. A cut comes just before a line starts, and one clip fills as
    much of the film as it can: every clip costs credits."""
    at = sorted({round(max(0, a - .12), 3) for a, _, _ in lines}); cuts = [0.0]
    while duration - cuts[-1] > most + 1e-6:
        near = [c for c in at if cuts[-1] + most * .45 <= c <= cuts[-1] + most]; left = duration - cuts[-1]
        if near: cuts.append(near[-1]); continue
        ahead = min([c for c in at if c > cuts[-1] + most] + [duration]); n = math.ceil((ahead - cuts[-1]) / most - 1e-6); cuts.append(cuts[-1] + min((ahead - cuts[-1]) / n, left))
    if len(cuts) > 1 and duration - cuts[-1] < 1.8: cuts[-1] = (cuts[-2] + duration) / 2
    cuts.append(duration); return [(round(a, 3), round(b, 3)) for a, b in zip(cuts, cuts[1:])]


def loudness(song, spans):
    import numpy as np
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", song, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout, "<i2").astype("f4")
    r = [float(np.sqrt((x[int(a * 8000):int(b * 8000)] ** 2).mean() + 1)) if int(a * 8000) < len(x) - 1 else 1. for a, b in spans]; lo, hi = min(r), max(r)
    return [round((v - lo) / max(1e-6, hi - lo), 2) for v in r]


# ---------------------------------------------------------------- the plan
def new(a, P):
    if os.path.exists(P + "/film.json"):
        if not a.again: raise SystemExit(f"{P}/film.json is already there. Add --again to start over (the old one is kept as film-old.json).")
        os.replace(P + "/film.json", P + "/film-old.json")
    if bool(a.lyrics) == bool(a.idea): raise SystemExit('Give one of them: --lyrics song.srt, or --idea "what the film is about"')
    if a.drama and a.lyrics: raise SystemExit("--drama is a spoken story, it goes with --idea")
    flow = load(KIT + "/flow.json"); model = a.model or flow["default"]; m = flow["models"][model]; note = ""
    for d in ("cast", "places", "stills", "clips", "out"): os.makedirs(f"{P}/{d}", exist_ok=True)
    song = None
    if a.song: song = "song" + os.path.splitext(a.song)[1].lower(); (os.path.abspath(a.song) != os.path.abspath(f"{P}/{song}")) and shutil.copy(a.song, f"{P}/{song}")
    sec = probe(f"{P}/{song}")["seconds"] if song else None; lines = []
    if a.lyrics:
        t = open(a.lyrics, encoding="utf-8-sig").read().replace("\r", ""); lines = timed(t)
        if not lines:
            if not sec: raise SystemExit("These lyrics have no times. Give the song too (--song), or make an .srt first.")
            lines = rough(t, sec); note = "ROUGH"
        if not lines: raise SystemExit("No words found in " + a.lyrics)
        if sec and lines[-1][1] > sec + .5: raise SystemExit(f"The lyrics end at {lines[-1][1]:.1f} s, the song at {sec:.1f} s. They do not belong together.")
    if a.drama: n = max(1, round(a.length / m["seconds"][-1])); step = m["seconds"][-1]; dur = n * step; sl = [(i * step, (i + 1) * step) for i in range(n)]
    else: dur = sec or (lines[-1][1] + 4 if lines else a.length); sl = slots(lines, dur, min(longest(m), 6) if a.lively else longest(m))
    e = loudness(f"{P}/{song}", sl) if song and not a.drama else [.5] * len(sl); rf = refrains([l[2] for l in lines])
    L = [dict(n=i + 1, start=round(x, 3), end=round(y, 3), text=t, refrain=rf[i], means="", feels="") for i, (x, y, t) in enumerate(lines)]
    S = [dict(n=i + 1, start=x, end=y, lines=[l["n"] for l in L if min(y, l["end"]) - max(x, l["start"]) > .35 or x - .2 <= l["start"] < y - .2], energy=e[i], size="", move="", place="", time="", cast=[], action="", motion="", why="", make="clip", **({"say": []} if a.drama else {})) for i, (x, y) in enumerate(sl)]
    J = dict(engine=VERSION, title=a.title or "", kind="song" if lines else "drama" if a.drama else "idea", idea=a.idea or "", language=a.language or ("Bangla" if any(bangla(l[2]) for l in lines) else ""), song=song, times=note or "exact", duration=round(dur, 3), tall=a.tall, model=model, people=a.people or "", people_look=load(KIT + "/house.json")["people"], style=load(KIT + "/looks.json")[a.look], story={k: "" for k in STORY}, cast=[], places=[], lines=L, shots=S)
    save(J, P + "/film.json"); say(f"{len(L)} lines, {len(S)} shots, {dur:.1f} s -> {P}/film.json")
    if note: say("ROUGH times: these lyrics had none, so they were spread by length. Correct them against the song before the last join, or give an .srt.")
    say("Next: read references/director.md, understand every line, fill film.json, then: check")


def check(J):
    out = []; fix = lambda w, h: out.append(("FIX ", w, h)); look = lambda w, h: out.append(("LOOK", w, h)); most = longest(load(KIT + "/flow.json")["models"][J["model"]])
    S, C, Q = J["shots"], {c["id"]: c for c in J["cast"]}, {p["id"]: p for p in J["places"]}
    for k in STORY:
        if not J["story"].get(k, "").strip(): fix(f"story.{k} is empty", "understand all the words first, then write it")
    if not C: fix("no cast", "at least one person: id, name, sex, age, look, clothes")
    for i in list(C) + list(Q):
        if not re.fullmatch(r"[a-z0-9_-]+", i): fix(f"id '{i}'", "small letters, digits, - and _ only: it becomes a file name")
    for c in C.values():
        if len((c.get("look", "") + " " + c.get("clothes", "")).split()) < 14: fix(f"cast {c['id']} is thin", "face shape, eyes, hair; clothes with colour and cloth. The same words go into every prompt")
        if J["people"] and not any(x in c.get("look", "").lower() for x in J["people"].lower().split()): fix(f"cast {c['id']} does not say {J['people']}", "write it in look, the user asked for it")
        if not c.get("sex"): fix(f"cast {c['id']} has no sex", "woman or man")
        if not str(c.get("age", "")).isdigit(): fix(f"cast {c['id']} has no age", "a number")
    for p in Q.values():
        if len(p.get("look", "").split()) < 8: fix(f"place {p['id']} is thin", "what stands where, where the light comes from, season")
    for l in J["lines"]:
        if len(l["means"].split()) < 3: fix(f"line {l['n']} is not understood yet: {l['text']}", "means: what is really said here, idioms explained")
        if not l["feels"]: fix(f"line {l['n']} has no feeling", "one or two words")
        if not any(l["n"] in s["lines"] for s in S): fix(f"line {l['n']} has no shot", "add its number to the shot that plays there")
    if J["times"] == "ROUGH": look("the times of the words are only a guess", "make an .srt from the song, or correct start and end by ear")
    if S and (abs(S[0]["start"]) > .01 or abs(S[-1]["end"] - J["duration"]) > .05): fix("the shots do not cover the whole film", "first start 0, last end = duration")
    if [s["n"] for s in S] != list(range(1, len(S) + 1)): fix("shot numbers", "1, 2, 3 ... without a gap")
    prev, seen, run = None, [], 1
    for s in S:
        n = f"shot {s['n']} ({s['start']:.1f} s)"; d = s["end"] - s["start"]
        if prev and abs(prev["end"] - s["start"]) > .02: fix(f"hole or overlap before {n}", "start = end of the shot before")
        if s["make"] == "clip" and d > most + .05 and J["kind"] != "drama": fix(f"{n} is {d:.1f} s", f"one clip fills {most:.1f} s at most: split it")
        if d < 1.2: look(f"{n} is only {d:.1f} s", "join it with a neighbour, it costs a whole clip")
        if s["size"] not in SIZES: fix(f"{n} size '{s['size']}'", " ".join(SIZES))
        if s["move"] not in MOVES: fix(f"{n} move '{s['move']}'", " ".join(MOVES))
        if s["place"] not in Q: fix(f"{n} place '{s['place']}'", "use an id from places")
        for c in s["cast"]:
            if c not in C: fix(f"{n} cast '{c}'", "use ids from cast")
        if len(s["cast"]) > 2: fix(f"{n} has {len(s['cast'])} named people", "two at most, faces mix up above that")
        if len(s["action"].split()) < 8: fix(f"{n} action is empty or thin", "one visible thing that happens, with face and hands")
        if len(s["motion"].split()) < 4: fix(f"{n} motion is empty or thin", "one small act, plus wind, water, cloth or light")
        if not s["why"].strip(): fix(f"{n} has no why", "how it shows the line, or moves the story")
        if m := re.search(WILD, s["action"] + " " + s["motion"], re.I): fix(f"{n}: '{m[0]}'", "house style is calm: no shake, whip, flash or neon")
        if re.search(r"sindoor|vermil+ion|সিঁদুর", s["action"] + s["motion"], re.I): fix(f"{n} has sindoor", "never in this house, take it out")
        r = re.fullmatch(r"reuse:(\d+)", s["make"])
        if s["make"] not in ("clip", "still") and not r: fix(f"{n} make '{s['make']}'", "clip, still, or reuse:NUMBER")
        if r and not any(x["n"] == int(r[1]) and x["make"] == "clip" for x in S): fix(f"{n} reuses shot {r[1]}", "that shot is not a clip")
        words = sum(len(x["text"].split()) for x in s.get("say", []))
        if words > d * 2.1: fix(f"{n} has {words} spoken words", f"{int(d * 2.1)} at most, the rest is cut off")
        for x in s.get("say", []):
            if x["who"] not in s["cast"]: fix(f"{n}: {x['who']} speaks but is not in the shot", "add the id to cast")
        k = norm(s["action"]); near = next((x for x in seen if difflib.SequenceMatcher(None, x[1], k).ratio() > .82), None)
        if k and near and not r: look(f"{n} nearly repeats shot {near[0]}", "change something, or save credits with reuse:" + str(near[0]))
        seen.append((s["n"], k)); run = run + 1 if prev and prev["size"] == s["size"] else 1
        if run == 3 and s["size"]: look(f"three '{s['size']}' shots in a row at {n}", "change one")
        prev = s
    if J["kind"] == "drama" and S and not any(s.get("say") for s in S): look("nobody speaks in this drama", 'say: [{"who": "id", "text": "..."}]')
    if len(S) > 3 and any(s["cast"] for s in S) and not any(s["size"] == "close" for s in S): look("no close-up in the whole film", "feeling lives in faces")
    if len(S) > 3 and not any(s["size"] in ("far", "wide") for s in S[:3]): look("the first shots never show where we are", "one wide shot early")
    return out


def report(r):
    for k, w, h in r: say(f"{k}  {w}\n        {h}")
    n = sum(x[0] == "FIX " for x in r); say(f"{n} to fix, {len(r) - n} to look at" if r else "Everything is fine."); return n


# ---------------------------------------------------------------- free credits
def price(m): return m.get("per_clip") or m["per_second"] * m["seconds"][-1]


def fit(J, room):
    """Keep the shots that matter most as clips. The others show a clip of the same refrain again, or a picture with a slow camera."""
    S = J["shots"]; ref = {l["n"]: l["refrain"] for l in J["lines"]}; ids = lambda s: {ref[n] for n in s["lines"] if ref.get(n) is not None}; seen = set(); score = {}
    for s in S:
        again = ids(s) and ids(s) <= seen; seen |= ids(s)
        score[s["n"]] = s["energy"] + (.6 if s["n"] in (1, len(S)) else 0) + (.35 if s["cast"] else 0) + (.2 if s["size"] in ("close", "far", "wide") else 0) - (.8 if again else 0) + (5 if s.get("say") else 0)
    keep = set(sorted(score, key=lambda n: (-score[n], n))[:room]); last = None
    for s in S:
        if s["n"] in keep: s["make"] = "clip"; last = s["n"]; continue
        same = [x["n"] for x in S if x["n"] in keep and ids(x) & ids(s) and x["n"] != last and x["n"] != s["n"] + 1]
        s["make"] = f"reuse:{same[0]}" if same else "still"; last = same[0] if same else None


def budget(a, J, P):
    flow = load(KIT + "/flow.json")
    if a.model: J["model"] = a.model
    m = flow["models"][J["model"]]; cost = price(m); a_day = flow["free_credits_a_day"] // cost; S = J["shots"]
    if a.all: [s.update(make="clip") for s in S]
    if a.days: fit(J, max(1, a.days * a_day))
    save(J, P + "/film.json"); c = [s for s in S if s["make"] == "clip"]; r = sum(s["make"].startswith("reuse") for s in S); st = sum(s["make"] == "still" for s in S); days = math.ceil(len(c) / a_day)
    say(f"{m['name']}: {cost} credits a clip, {a_day} clips a day with {flow['free_credits_a_day']} free credits")
    say(f"{len(S)} shots, {J['duration']:.0f} s: {len(c)} new clips, {r} shown again, {st} pictures with a slow camera")
    say(f"{len(c) * cost} credits = {days} free day{'s' * (days != 1)}, when no clip has to be made twice. Prices checked {flow['checked']}: look at the price in Flow before you generate.")
    if a.days and J["kind"] == "drama" and len(c) < len(S): say("LOOK  some spoken shots may now be silent pictures: read film.json again")
    for k, x in flow["models"].items(): n = flow["free_credits_a_day"] // price(x); say(f"  {k:<11} {price(x):>3} credits, {n} clips and {n * x['seconds'][-1]:>2} s a day, {math.ceil(len(c) / n)} days   {x['note']}")


# ---------------------------------------------------------------- prompts for Flow
def person(c, J):
    h = load(KIT + "/house.json"); skin = J["people_look"] if woman(c) else J["people_look"].replace("beautiful", "handsome")
    return f"{c['name']}, a {c['age']}-year-old {c['sex']}: {skin}, {c['look']}, wearing {c['clothes']}" + (f", {h['hair']}" if woman(c) else "")


def prompt(J, kind, x):
    h = load(KIT + "/house.json"); st = f"{J['style']}. {h['grade']}"; shape = "Tall 9:16 picture" if J["tall"] else "Wide 16:9 picture"
    if kind == "cast": return f"Character picture of one invented person, front view from the knees up, calm natural face, both eyes visible, empty hands, plain dark backdrop, {h['light']}. {person(x, J)}. {st}. No text."
    if kind == "place": return f"{shape} of an empty place without people: {x['look']}. {st}. No text."
    C = {c["id"]: c for c in J["cast"]}; p = next(q for q in J["places"] if q["id"] == x["place"]); who = [C[i] for i in x["cast"]]
    r = f"{shape}, one single shot without a cut. {SIZES[x['size']]}. {x['action'].rstrip('.')}. Place: {p['look'].rstrip('.')}, {x['time'] or 'same light'}. "
    if who: r += "Keep exactly the face, hair and clothes of the reference pictures. " + ". ".join(person(c, J) for c in who) + f". {h['light']}. "
    room = "Faces and hands in the upper half, the lower third calm and darker. " if J["kind"] == "song" else ""
    if kind == "still": return r + f"{st}. {room}No text."
    r += f"Movement: {x['motion'].rstrip('.')}. {MOVES[x['move']]}. {h['calm']}. {st}. {room}"
    if x.get("say"): r += " ".join(f"{C[s['who']]['name']} says{' in ' + J['language'] if J['language'] else ''}" + (f", {s['how']}" if s.get("how") else "") + f': "{s["text"]}"' for s in x["say"]) + " Clear natural voice, lips match the words. Only soft room sound, no music. "
    else: r += "Nobody speaks, lips stay closed. Only soft natural sound, no music. "
    return r + "No subtitles, no text, no logo."


def days_of(J):
    flow = load(KIT + "/flow.json"); n = flow["free_credits_a_day"] // price(flow["models"][J["model"]]); c = [s for s in J["shots"] if s["make"] == "clip"]; return [c[i:i + n] for i in range(0, len(c), n)]


def desk(J, P):
    bad = check(J)
    if any(x[0] == "FIX " for x in bad): report(bad); raise SystemExit("Fix the FIX lines first.")
    flow = load(KIT + "/flow.json"); m = flow["models"][J["model"]]; have = lambda d, i: next((f"{d}/{i}{e}" for e in PICTURE + VIDEO if os.path.exists(f"{P}/{d}/{i}{e}")), None)
    pics = [dict(name=c["name"], file=f"cast/{c['id']}", text=prompt(J, "cast", c), done=have("cast", c["id"])) for c in J["cast"]] + [dict(name=p.get("name", p["id"]), file=f"places/{p['id']}", text=prompt(J, "place", p), done=have("places", p["id"])) for p in J["places"]]
    item = lambda s, d, k: dict(name=f"Shot {s['n']}", file=f"{d}/{s['n']:03d}", text=prompt(J, k, s), attach=[f"cast/{i}" for i in s["cast"]] + [f"places/{s['place']}"], why=s["why"], at=s["start"], done=have(d, f"{s['n']:03d}"))
    D = dict(title=J["title"] or "My film", version=VERSION, tall=J["tall"], model=m["name"], seconds=m["seconds"][-1], cost=price(m), free=flow["free_credits_a_day"], busy=flow["busy_hours_utc"], address=flow["address"], pictures=pics, stills=[item(s, "stills", "still") for s in J["shots"] if s["make"] == "still"], days=[[item(s, "clips", "clip") for s in d] for d in days_of(J)])
    page = open(KIT + "/desk.html", encoding="utf8").read().replace("/*DATA*/null", json.dumps(D, ensure_ascii=False).replace("</", "<\\/")); open(P + "/desk.html", "w", encoding="utf8").write(page)
    T = [f"# Prompts: {D['title']}", "", f"{m['name']}, {m['seconds'][-1]} seconds, {'9:16' if J['tall'] else '16:9'}, 1 result each.", ""]
    for head, group in [("Pictures first", pics), ("Pictures for the quiet shots", D["stills"])] + [(f"Day {i + 1}", d) for i, d in enumerate(D["days"])]:
        if group: T += [f"## {head}", ""] + [f"### {x['name']} -> {x['file']}\n" + (f"Attach: {', '.join(x['attach'])}\n" if x.get("attach") else "") + f"\n```\n{x['text']}\n```\n" for x in group]
    open(P + "/prompts.md", "w", encoding="utf8").write("\n".join(T)); save(dict(made=datetime.datetime.now().timestamp()), P + "/desk-time.json")
    say(f"{P}/desk.html: {len(pics)} pictures, {len(D['stills'])} quiet shots, {sum(map(len, D['days']))} clips over {len(D['days'])} days. The same as text: prompts.md")


# ---------------------------------------------------------------- downloads and looking
def wanted(J, what):
    if what == "clips": return [("clips", f"{s['n']:03d}") for d in days_of(J) for s in d]
    return [("cast", c["id"]) for c in J["cast"]] + [("places", p["id"]) for p in J["places"]] + [("stills", f"{s['n']:03d}") for s in J["shots"] if s["make"] == "still"]


def find(P, d, i): return next((f"{P}/{d}/{i}{e}" for e in VIDEO + PICTURE if os.path.exists(f"{P}/{d}/{i}{e}")), None)


def collect(a, J, P):
    kind = VIDEO if a.what == "clips" else PICTURE; src = os.path.expanduser(a.source); W = wanted(J, a.what); led = P + "/collected.json"; old = load(led) if os.path.exists(led) else {}
    since = 0 if a.all else (load(P + "/desk-time.json")["made"] if os.path.exists(P + "/desk-time.json") else 0)
    if not os.path.isdir(src): raise SystemExit(f"No such folder: {src}")
    key = lambda f: f"{os.path.basename(f)}|{os.path.getsize(f)}"
    F = [os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(kind)]; F = sorted((f for f in F if os.path.getmtime(f) >= since and key(f) not in old), key=lambda f: (os.path.getmtime(f), f))
    if a.only: W = [w for w in W if w[1] in {x.zfill(3) if x.isdigit() else x for x in a.only.split(",")}]; free = list(W)
    else: free = [w for w in W if not find(P, *w)]
    pairs = []; rest = []
    for f in F:                                                        # a file that already carries its name goes there
        b = os.path.splitext(os.path.basename(f))[0].lower(); w = next((w for w in free if b == w[1] or re.match(rf"(shot[ _-]*)?0*{re.escape(w[1].lstrip('0') or '0')}(?!\d)", b) and w[1].isdigit() and len(b) < 14), None)
        if w: pairs.append((f, w)); free.remove(w)
        else: rest.append(f)
    pairs += list(zip(rest, free)); left = rest[len(free):]
    if not pairs: raise SystemExit("Nothing new to collect." + (" Every place is filled. To make one again: --only NUMBER" if not free else f" No new {a.what} in {src}. Older files: add --all."))
    for f, (d, i) in pairs:
        if (x := find(P, d, i)): os.makedirs(P + "/old", exist_ok=True); os.replace(x, f"{P}/old/{i}-{int(os.path.getmtime(x))}{os.path.splitext(x)[1]}")
        shutil.copy2(f, f"{P}/{d}/{i}{os.path.splitext(f)[1].lower()}"); old[key(f)] = f"{d}/{i}"; say(f"  {os.path.basename(f)[:60]}  ->  {d}/{i}")
    save(old, led); miss = [f"{d}/{i}" for d, i in wanted(J, a.what) if not find(P, d, i)]
    say(f"{len(pairs)} collected in the order they were downloaded, {len(miss)} still to make" + (": " + ", ".join(miss[:12]) if miss else "")); left and say(f"{len(left)} more files had no free place")
    if a.what == "clips": sheet(J, P)
    say("The originals stay where they were. Look at the sheet: is every clip in the right place? Wrong ones: swap -p P 3 5")


def swap(J, P, x, y):
    for a, b, t in ((x, "swap", 0), (y, x, 1), ("swap", y, 2)):
        a, b = (v if v == "swap" else f"{int(v):03d}" for v in (a, b)); f = find(P, "clips", a)
        if f: os.replace(f, f"{P}/clips/{b}{os.path.splitext(f)[1]}")
    say(f"Clips {x} and {y} changed places"); sheet(J, P)


def frame(f, at=None):
    import cv2, numpy as np
    if f.lower().endswith(PICTURE): return cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR)
    t = probe(f)["seconds"] * .5 if at is None else at; b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR) if b else None


def cover_fit(im, w, h):
    import cv2
    k = max(w / im.shape[1], h / im.shape[0]); im = cv2.resize(im, (math.ceil(im.shape[1] * k), math.ceil(im.shape[0] * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4); y, x = (im.shape[0] - h) // 2, (im.shape[1] - w) // 2; return im[y:y + h, x:x + w].copy()


def source(J, P, s):
    """(kind, file) that plays in this shot. A shot without its clip falls back to a picture."""
    r = re.fullmatch(r"reuse:(\d+)", s["make"]); n = int(r[1]) if r else s["n"]; c = next((f"{P}/clips/{n:03d}{e}" for e in VIDEO if os.path.exists(f"{P}/clips/{n:03d}{e}")), None)
    if c and s["make"] != "still": return "clip", c
    t = find(P, "stills", f"{s['n']:03d}"); return ("still", t) if t else (None, None)


def sheet(J, P):
    import cv2, numpy as np
    from PIL import Image, ImageDraw, ImageFont
    w, h = (180, 320) if J["tall"] else (400, 225); col = 8 if J["tall"] else 4; S = J["shots"]; rows = math.ceil(len(S) / col); im = Image.new("RGB", (col * (w + 12) + 12, rows * (h + 58) + 12), (12, 18, 28)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONTS + "/BalooDa2.ttf", 17)
    for i, s in enumerate(S):
        x, y = 12 + i % col * (w + 12), 12 + i // col * (h + 58); k, p = source(J, P, s); g = frame(p) if p else None
        if g is not None: im.paste(Image.fromarray(cv2.cvtColor(cover_fit(g, w, h), cv2.COLOR_BGR2RGB)), (x, y))
        else: d.rectangle((x, y, x + w, y + h), fill=(24, 40, 58)); d.text((x + 12, y + 10), "not made yet", font=f, fill=(120, 150, 180))
        t = s["action"]; d.text((x, y + h + 2), f"{s['n']}  {s['start']:.0f} s  {s['make']}", font=f, fill=(90, 220, 200)); d.text((x, y + h + 24), t[:w // 9] + ("..." if len(t) > w // 9 else ""), font=f, fill=(225, 235, 245))
    im.save(P + "/sheet.jpg", quality=90); say(f"Look at {P}/sheet.jpg")


# ---------------------------------------------------------------- the words on the picture
def stamp(t): t = max(0, t); c = int(round(t * 100)); return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"
def srt_time(t): m = int(round(max(0, t) * 1000)); return f"{m // 3600000:02d}:{m // 60000 % 60:02d}:{m // 1000 % 60:02d},{m % 1000:03d}"


def text_width(t, size, font="BalooDa2.ttf"):
    from PIL import ImageFont
    return ImageFont.truetype(f"{FONTS}/{font}", size).getlength(t)


def fits(t, size, room, font="BalooDa2.ttf"): return max(20, min(size, int(size * room / max(1, text_width(t, size, font)))))


def words_file(J, P, W, H, brand, lyrics, subs, spans=None):
    """Subtitles in .ass: three lines, the first one fills with gold word by word. No box behind them."""
    tall = H > W; u = W / 1080 if tall else H / 1080; big, mid, small = (int(x * u) for x in ((84, 54, 42) if tall else (104, 62, 48))); y1, y2, y3 = ((.66, .725, .77) if tall else (.77, .875, .945)); room = W * .88; bn = any(bangla(x) for x in [J["title"], *[l["text"] for l in J["lines"]]]) or J["language"] == "Bangla"; E = []
    esc = lambda t: t.replace("\\", "").replace("{", "(").replace("}", ")"); put = lambda a, b, style, t, lay=0: b - a > .05 and E.append(f"Dialogue: {lay},{stamp(a)},{stamp(b)},{style},,0,0,0,,{t}")
    L, dur = J["lines"], J["duration"]; quiet = []
    if lyrics and L:
        last = 0.0
        for i, l in enumerate(L):
            a = max(last, l["start"] - 2.2); ws = l["text"].split(); n = [max(1, len(re.sub(r"[\u0981-\u0983\u09bc-\u09cd\u09d7]", "", w))) for w in ws]; k = (l["end"] - l["start"]) * 100 / sum(n); s = fits(l["text"], big, room)
            put(a, l["end"], "Lyric", f"{{\\an5\\pos({W // 2},{int(H * y1)})\\fs{s}\\fad(180,120)\\k{int(max(0, l['start'] - a) * 100)}}}" + " ".join(f"{{\\kf{max(1, round(c * k))}}}{esc(w)}" for w, c in zip(ws, n)), 2)
            for m, (y, z, al) in enumerate(((y2, mid, "50"), (y3, small, "90")), 1):
                if i + m < len(L) and L[i + m]["start"] - L[i + m - 1]["end"] < 6: put(a, l["end"], "Wait", f"{{\\an5\\pos({W // 2},{int(H * y)})\\fs{fits(L[i + m]['text'], z, room)}\\alpha&H{al}&\\fad(180,120)}}{esc(L[i + m]['text'])}", 1)
                else: break
            if a - last > 5: quiet.append((last, a))
            last = l["end"]
        for a, b in quiet:
            if a > 1: put(a + .4, b - .3, "Wait", f"{{\\an5\\pos({W // 2},{int(H * y1)})\\fs{mid}\\alpha&H60&\\fad(400,400)}}♪ {'মিউজিক' if bn else 'Music'} ♪")
        if J["title"] and (first := L[0]["start"] - 2.4) > 2.4: put(.5, min(first, 6.5), "Title", f"{{\\an5\\pos({W // 2},{int(H * .74)})\\fs{fits(J['title'], int(190 * u), room, 'Galada-Regular.ttf')}\\fad(700,600)}}{esc(J['title'])}")
        if dur - last > 3.2:
            put(last + .8, dur, "Title", f"{{\\an5\\pos({W // 2},{int(H * .72)})\\fs{int(150 * u)}\\fad(700,500)}}{'ধন্যবাদ' if bn else 'Thank you'}")
            if brand: put(last + 1.2, dur, "Wait", f"{{\\an5\\pos({W // 2},{int(H * .86)})\\fs{mid}\\fad(700,500)}}{esc(brand)}")
    elif J["title"]: put(.4, min(4, dur * .4), "Title", f"{{\\an5\\pos({W // 2},{int(H * .74)})\\fs{fits(J['title'], int(170 * u), room, 'Galada-Regular.ttf')}\\fad(500,500)}}{esc(J['title'])}")
    said = []
    if spans:
        for s, (a, b) in zip(J["shots"], spans):
            say_ = s.get("say", []); tot = sum(len(x["text"]) for x in say_) or 1; at = a + .4
            for x in say_: e = at + (b - a - .7) * len(x["text"]) / tot; said.append((at, e, x["text"])); at = e
        if subs:
            for a, b, t in said: put(a, b, "Wait", f"{{\\an5\\pos({W // 2},{int(H * (.74 if tall else .9))})\\fs{fits(t, mid, room)}}}{esc(t)}")
    head = f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
    st = lambda n, f, p, q, o, sh: f"Style: {n},{f},{mid},{p},{q},&H00140C06,&H78000000,{-1 if n == 'Lyric' else 0},0,0,0,100,100,0,0,1,{o * u:.1f},{sh * u:.1f},5,0,0,0,1\n"
    ass = P + "/words.ass"; open(ass, "w", encoding="utf8").write(head + st("Lyric", "Baloo Da 2", "&H004FC8FF", "&H00FFFFFF", 3.2, 2.5) + st("Wait", "Baloo Da 2", "&H00FFFFFF", "&H00FFFFFF", 2.4, 2) + st("Title", "Galada", "&H0052C4FA", "&H0052C4FA", 3, 4) + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(E) + "\n")
    rows = [(l["start"], l["end"], l["text"]) for l in L] or said
    return ass, "\n".join(f"{i + 1}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(rows))


def corner(W, H, brand, logo):
    """Channel logo and name, top left, one column of one width, 60% see-through."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    if not brand and not logo: return None
    u = min(W, H) / 1080; w = int(150 * u); im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im); x, y = int(48 * u), int((48 if W > H else 190) * u)
    if logo: g = Image.open(logo).convert("RGBA"); g.thumbnail((w, w)); im.alpha_composite(g, (x + (w - g.width) // 2, y)); y += g.height + int(8 * u)
    for t in (brand or "").split()[:3]:
        s = int(40 * w / max(1, text_width(t, 40))); s = min(s, int(60 * u)); f = ImageFont.truetype(FONTS + "/BalooDa2.ttf", s); b = d.textbbox((x + w / 2, y), t, font=f, anchor="mt"); d.text((x + w / 2, y), t, font=f, anchor="mt", fill="white", stroke_width=1, stroke_fill=(10, 14, 20)); y = b[3] + int(8 * u)
    a = np.asarray(im).astype("f4"); box = im.getbbox(); a = a[box[1]:box[3], box[0]:box[2]]; return box[0], box[1], a[..., 2::-1].copy(), a[..., 3:] / 255 * .4


# ---------------------------------------------------------------- one long film
def clip_frames(f, seconds, W, H, start, slow):
    import numpy as np
    vf = (f"setpts={slow:.5f}*PTS," if slow > 1.002 else "") + (f"minterpolate=fps={FPS}:mi_mode=blend" if slow > 1.002 else f"fps={FPS}") + f",scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,tpad=stop_mode=clone:stop_duration={seconds:.2f}"
    n = round(seconds * FPS); p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", f, "-an", "-vf", vf, "-frames:v", str(n), "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE); z = W * H * 3
    try:
        for _ in range(n):
            b = p.stdout.read(z)
            if len(b) < z: raise SystemExit(f"{f} could not be read to the end. Download it again.")
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally: p.kill(); p.stdout.close(); p.wait()


def still_frames(im, seconds, W, H):
    """One slow push-in with sub-pixel steps, so nothing trembles."""
    import cv2, numpy as np
    big = cover_fit(im, int(W * 1.12), int(H * 1.12)); n = round(seconds * FPS); bh, bw = big.shape[:2]
    for i in range(n):
        t = i / max(1, n - 1); z = 1 + .07 * t; w, h = bw / z, bh / z; k = W / w; x, y = (bw - w) / 2, (bh - h) * .42; yield cv2.warpAffine(big, np.float32([[k, 0, -x * k], [0, H / h, -y * H / h]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def voices(J, P, src, spans, out):
    """The sound of the clips one after the other, with tiny fades so that no cut clicks."""
    import numpy as np, wave
    R = 48000; T = np.zeros((round(spans[-1][1] * R) + R, 2), "f4"); f = np.linspace(0, 1, 960)[:, None]
    for (k, p), (a, b) in zip(src, spans):
        if k != "clip" or not probe(p)["sound"]: continue
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "2", "-ar", str(R), "-t", f"{b - a:.3f}", "-f", "f32le", "-"], capture_output=True, check=True).stdout, "<f4").reshape(-1, 2).copy()
        if len(x) > 2000: x[:960] *= f; x[-960:] *= f[::-1]; i = round(a * R); T[i:i + len(x)] += x[:len(T) - i]
    with wave.open(out, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(T[:round(spans[-1][1] * R)], -1, 1) * 32767).astype("<i2").tobytes())


def join(a, J, P):
    import cv2, numpy as np
    if not J["shots"]: raise SystemExit("No shots.")
    W, H = (1080, 1920) if J["tall"] else (1920, 1080); drama = J["kind"] == "drama"; S = J["shots"]; melt = 0 if drama else MELT
    if a.draft: W, H = W // 2, H // 2
    src = [source(J, P, s) for s in S]; miss = [s["n"] for s, (k, _) in zip(S, src) if not k]
    if miss and not a.draft: raise SystemExit(f"Not made yet: shot {', '.join(map(str, miss))}. Make them, or use --draft to see the film with empty places.")
    if a.logo and not os.path.exists(a.logo): raise SystemExit(f"No such picture: {a.logo}")
    info = [probe(p) if k == "clip" else None for k, p in src]
    if drama:                                                          # speech keeps its own speed: the clips decide the length
        t = 0; spans = []
        for s, i in zip(S, info): d = max(1, round(((i["seconds"] - .08) if i else s["end"] - s["start"]) * FPS)) / FPS; spans.append((t, t + d)); t += d
        J = dict(J, duration=t)
    else: spans = [(s["start"], s["end"]) for s in S]
    total = round(J["duration"] * FPS); ass, srt = words_file(J, P, W, H, a.brand, not a.no_lyrics, a.subs, spans if drama else None); os.makedirs(P + "/out", exist_ok=True); name = "draft" if a.draft else "film"; out = f"{P}/out/{name}.mp4"; quiet = f"{P}/out/{name}-silent.mp4"
    mark = corner(W, H, a.brand, a.logo); shade = None
    if J["lines"] and not a.no_lyrics: y = np.linspace(0, 1, H); lo = .52 if J["tall"] else .58; k = np.clip((y - lo) / .22, 0, 1); shade = (256 * (1 - .5 * k * k * (3 - 2 * k))).astype(np.uint16)[:, None, None]
    q = lambda p: os.path.relpath(p, P).replace("\\", "/")
    cwd = os.path.abspath(P); fd = P + "/fonts"; os.makedirs(fd, exist_ok=True); [shutil.copy(f"{FONTS}/{f}", fd) for f in ("BalooDa2.ttf", "Galada-Regular.ttf")]
    grade = "" if a.no_grade else "curves=all='0/0.006 0.12/0.1 0.28/0.285 0.5/0.52 0.75/0.79 1/0.99',vibrance=intensity=0.08,"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", f"{grade}ass={q(ass)}:fontsdir=fonts,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast" if a.draft else "medium", "-crf", "24" if a.draft else "18", "-movflags", "+faststart", os.path.abspath(quiet)], stdin=subprocess.PIPE, cwd=cwd)
    def play(i):
        """Frames of shot i, with a tail that melts into the next one."""
        d = spans[i][1] - spans[i][0] + (melt if i + 1 < len(S) else 0) + 2 / FPS; k, p = src[i]
        if k == "clip":
            have = info[i]["seconds"]; slow = 1 if drama else min(SLOW, max(1, d / max(.1, have - .05))); spare = max(0, have - d / slow - .05); return clip_frames(p, d, W, H, 0 if drama else min(spare * .5, .5), slow)
        if k == "still": return still_frames(frame(p), d, W, H)
        im = np.zeros((H, W, 3), np.uint8); im[:] = (58, 40, 24); cv2.putText(im, f"Shot {S[i]['n']}", (W // 12, H // 5), cv2.FONT_HERSHEY_SIMPLEX, H / 500, (200, 170, 120), 2, cv2.LINE_AA); return still_frames(im, d, W, H)
    edge = [round(x[0] * FPS) for x in spans] + [total]; old = None; tail = round(melt * FPS); done = 0
    try:
        for i in range(len(S)):
            now = play(i)
            for j in range(edge[i + 1] - edge[i]):
                g = next(now)
                if old is not None and j < tail:
                    u = (j + 1) / (tail + 1); u = u * u * (3 - 2 * u); o = next(old, None)
                    if o is not None: g = cv2.addWeighted(o, 1 - u, g, u, 0)
                g = (g.astype(np.uint16) * shade >> 8).astype(np.uint8) if shade is not None else g.copy()
                left = min(done, total - 1 - done) / (FPS * .8)
                if mark: x, y, c, al = mark; h, w = c.shape[:2]; r = g[y:y + h, x:x + w]; r[:] = (r * (1 - al) + c * al).astype(np.uint8)
                if left < 1: g = (g * left).astype(np.uint8)
                enc.stdin.write(g.tobytes()); done += 1
            if old is not None: old.close()
            old = now
            if i % 5 == 4 or i + 1 == len(S): say(f"  shot {i + 1} of {len(S)}")
    except BrokenPipeError: pass
    enc.stdin.close()
    if enc.wait(): raise SystemExit("ffmpeg stopped, see the lines above. Is this ffmpeg built with libass?")
    song = f"{P}/{J['song']}" if J["song"] else None; dur = total / FPS; loud = f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st={max(0, dur - 1.2):.2f}:d=1.2"; cmd = ["ffmpeg", "-v", "error", "-y", "-i", quiet]; wav = P + "/out/voices.wav"
    if song and not drama and not a.clip_sound: cmd += ["-i", song, "-filter_complex", f"[1:a]{loud}[s]"]
    elif drama or not song or a.clip_sound:
        voices(J, P, src, spans, wav); cmd += ["-i", wav]
        if song: v = .22 if drama else 1; cmd += ["-stream_loop", "-1" if drama else "0", "-i", song, "-filter_complex", (f"[1:a]asplit[a][k];[2:a]aresample=48000,volume={v}[m];[m][k]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[d];[a][d]amix=inputs=2:normalize=0,{loud}[s]" if drama else f"[1:a]volume=0.25[a];[2:a]aresample=48000[m];[a][m]amix=inputs=2:normalize=0,{loud}[s]")]
        else: cmd += ["-filter_complex", f"[1:a]{loud}[s]"]
    subprocess.run(cmd + ["-map", "0:v", "-map", "[s]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.3f}", "-movflags", "+faststart", out], check=True)
    os.remove(quiet); os.path.exists(wav) and os.remove(wav)
    if srt.strip(): open(f"{P}/out/{name}.srt", "w", encoding="utf8").write(srt)
    r = probe(out); say(f"{out}: {r['w']}x{r['h']}, {r['seconds']:.1f} s, {sum(k == 'clip' for k, _ in src)} moving shots, {sum(k == 'still' for k, _ in src)} pictures" + (f", {len(miss)} empty places" if miss else ""))
    if abs(r["seconds"] - dur) > .15: say(f"LOOK  it should be {dur:.1f} s long")
    small = [s["n"] for s, i in zip(S, info) if i and min(i["w"], i["h"]) < 700]
    if small and not a.draft: say(f"LOOK  shots {', '.join(map(str, small))} are smaller than 720p and look soft")


def doctor():
    ok = True
    for n, h in (("ffmpeg", "Windows: winget install Gyan.FFmpeg   Mac: brew install ffmpeg   Linux: sudo apt install ffmpeg"), ("ffprobe", "comes with ffmpeg")):
        f = shutil.which(n); ok &= bool(f); say(f"{'ok     ' if f else 'MISSING'} {n}" + ("" if f else f"   {h}"))
    if shutil.which("ffmpeg"):
        x = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        for n in (" ass ", " minterpolate ", " loudnorm "): ok &= n in x; say(f"{'ok     ' if n in x else 'MISSING'} ffmpeg filter{n}")
    for n, p in (("numpy", "numpy"), ("cv2", "opencv-python-headless"), ("PIL", "pillow")):
        try: __import__(n); say(f"ok      {p}")
        except ImportError: ok = False; say(f"MISSING {p}   pip install {p}")
    say("READY" if ok else "Install what is MISSING, then run doctor again."); return ok


def main(argv=None):
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace"); sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError: pass
    models = list(load(KIT + "/flow.json")["models"]); looks = [k for k in load(KIT + "/looks.json") if k[0] != "_"]
    p = argparse.ArgumentParser(prog="micro.py", formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("--version", action="version", version=VERSION); sub = p.add_subparsers(dest="do", required=True); C = {}
    for n in "doctor new check budget desk collect swap sheet join".split():
        C[n] = sub.add_parser(n)
        if n != "doctor": C[n].add_argument("-p", "--project", default="my-film")
    g = C["new"].add_argument; g("--lyrics", help=".srt .vtt .lrc with times, or .txt with --song"); g("--song"); g("--idea"); g("--length", type=float, default=64); g("--drama", action="store_true", help="people speak, the clips keep their own sound"); g("--title"); g("--people"); g("--language"); g("--look", choices=looks, default="drama"); g("--tall", action="store_true"); g("--model", choices=models); g("--lively", action="store_true", help="a cut every 4 to 6 seconds: looks richer, needs more clips"); g("--again", action="store_true")
    g = C["budget"].add_argument; g("--days", type=int); g("--model", choices=models); g("--all", action="store_true", help="every shot is a new clip again")
    g = C["collect"].add_argument; g("--from", dest="source", default="~/Downloads"); g("--what", choices=["clips", "pictures"], default="clips"); g("--only"); g("--all", action="store_true", help="also files older than the desk")
    C["swap"].add_argument("a", type=int); C["swap"].add_argument("b", type=int)
    g = C["join"].add_argument; g("--draft", action="store_true"); g("--brand", default=""); g("--logo"); g("--no-lyrics", action="store_true"); g("--no-grade", action="store_true"); g("--subs", action="store_true", help="show the spoken words of a drama"); g("--clip-sound", action="store_true", help="mix the soft sounds of the clips under the song")
    a = p.parse_args(argv)
    if a.do == "doctor": raise SystemExit(0 if doctor() else 1)
    P = a.project.rstrip("/\\")
    if a.do == "new": return new(a, P)
    J = plan_of(P)
    if a.do == "check": raise SystemExit(1 if report(check(J)) else 0)
    {"budget": lambda: budget(a, J, P), "desk": lambda: desk(J, P), "collect": lambda: collect(a, J, P), "swap": lambda: swap(J, P, a.a, a.b), "sheet": lambda: sheet(J, P), "join": lambda: join(a, J, P)}[a.do]()


if __name__ == "__main__": main()
