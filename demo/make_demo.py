"""Builds the demo of this repo: an invented song text, a finished story plan, and stand-in clips.

  python demo/make_demo.py OUT --pictures PICTURE.jpg --music MUSIC.mp3

The stand-in clips are painted pictures with a slow camera. They take the place of clips from Google Flow, so that the whole
engine can be shown and tested without spending anybody's credits. PICTURE is one sheet of 3 x 3 wide pictures.
"""
import argparse, json, os, subprocess, sys
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.join(HERE, "..", "skills", "mash-ai-micro-video-creator"); MICRO = os.path.join(SKILL, "scripts", "micro.py")
WORDS = [(5.5, 9.5, "শহর জুড়ে আলো জ্বলে তোমার চোখের পাশে", "All the lights of the city are only the frame, your eyes are what I look at", "wonder"),
         (10, 14, "একটি ফুলে কথা বলে মন যে কাছে আসে", "One small flower says what neither of us dares to say", "shy hope"),
         (14.6, 18.6, "চলো হাঁটি নদীর ধারে হাতে রেখে হাত", "Come, let us walk on together, slowly, not letting go", "trust"),
         (19, 23, "তারার আলোয় ফুরিয়ে যাক আজকে সারা রাত", "Let this night never need to end", "longing"),
         (27.5, 31.5, "বৃষ্টি এলে এক ছাতাতে দুজন ভিজে যাই", "When hard days come we share the little shelter we have", "closeness"),
         (32, 36, "চাঁদের নিচে দোলনা দোলে আর তো কিছু নাই", "The two of us and the moon, nothing more is needed", "peace"),
         (36.5, 40.5, "চলো হাঁটি নদীর ধারে হাতে রেখে হাত", "The same walk again, now as a promise for life", "certainty")]
PLACES = {"balcony": "a rooftop balcony with palms in clay pots and small warm lamps on the rail, the night city far behind, dark blue sky",
          "garden": "an open garden cafe under hanging plants, a small wooden table, woven lamps, blue night behind",
          "river": "a stone path beside a wide city river, an arched bridge with lamps, still water, blue dusk",
          "field": "a dark open meadow between trees with small lights, a sky full of stars above",
          "hill": "a wooden bench on a hill above slow morning mist, violet sky before sunrise",
          "street": "a narrow old street in soft rain, wet stones, warm lamps out of focus",
          "lake": "a wooden swing under a big tree beside a still lake, a full moon on the water",
          "sea": "a wide quiet beach at sunset, long low waves, violet and gold clouds"}
#        picture, size, place, time, action, motion, why
SHOTS = [(0, "wide", "balcony", "night, warm lamps", "Maya and Arif stand by the rail holding hands for the first time and forget the city behind them", "Her scarf lifts in the wind, his thumb moves over her hand", "we meet them and the wish: to stay like this"),
         (0, "medium", "balcony", "night, warm lamps", "Maya looks up at Arif, a small smile begins and she does not look away", "She breathes in and smiles, lamps glow softly behind", "the lights are only the frame for her eyes"),
         (1, "close", "garden", "night, woven lamps", "Arif holds out a white flower and Maya takes the stem with careful fingers", "Her fingers close around the stem, leaves move a little", "the flower speaks for him"),
         (3, "medium", "river", "blue dusk", "They walk along the river path hand in hand, he slows down to keep her step", "Two slow steps, light trembles on the water", "the walk that comes back at the end"),
         (7, "far", "field", "deep night, stars", "Small under the great sky, the two stand still and look up together", "Her dress and hair move in the night wind, stars twinkle", "a night that should not end"),
         (4, "medium", "hill", "before sunrise", "Maya rests her head on his shoulder while the mist climbs the valley", "Mist drifts slowly, she closes her eyes", "the music breathes, the night became morning"),
         (8, "over", "street", "rain at dusk", "Seen from behind, they share one clear umbrella and he tilts it to her side", "Rain runs down the umbrella, one slow step", "shelter shared in hard days"),
         (6, "wide", "lake", "full moon", "On the old swing they sit close without a word and watch the moon on the water", "The swing moves a hand's width, fireflies drift", "nothing more is needed"),
         (5, "medium", "sea", "sunset", "By the sea they walk hand in hand as on the first evening, now without shyness", "Waves roll in slowly, her scarf flies behind her", "the same walk, now a promise"),
         (2, "close", "balcony", "night, warm lamps", "Forehead to forehead on the balcony where it began, both with closed eyes", "She puts her hand on his heart, both breathe slowly", "the circle closes")]


def stamp(s): m = round(s * 1000); return f"{m // 3600000:02d}:{m // 60000 % 60:02d}:{m // 1000 % 60:02d},{m % 1000:03d}"


def fill(J, lines=WORDS):
    J["story"] = dict(theme="Love is not a moment, it is a walk that goes on", logline="A shy young woman and a quiet young man want one evening to last, and learn to carry it through ordinary days", want="to hold on to the first evening", obstacle="every night ends, and neither says the words", turn="the rain: he gives her his side of the umbrella", ending="the same balcony, this time without fear", thread="their joined hands")
    J["cast"] = [dict(id="maya", name="Maya", sex="woman", age=24, look="Bangladeshi, soft oval face, large dark eyes, long wavy black hair, small gold earrings", clothes="a teal cotton kameez with a light scarf"), dict(id="arif", name="Arif", sex="man", age=27, look="Bangladeshi, calm square face, dark eyes, short wavy black hair, trimmed beard", clothes="a dark blue jacket over a white shirt")]
    J["places"] = [dict(id=k, name=k.capitalize(), look=v) for k, v in PLACES.items()]
    for l, w in zip(J["lines"], lines): l["means"], l["feels"] = w[3], w[4]
    pick = list(range(len(SHOTS))); n = len(J["shots"]); order = [round(i * (len(pick) - 1) / max(1, n - 1)) for i in range(n)]
    for s, k in zip(J["shots"], order): p, s["size"], s["place"], s["time"], s["action"], s["motion"], s["why"] = SHOTS[k]; s["cast"] = ["maya", "arif"]; s["move"] = ["still", "in"][s["n"] % 2]
    return order


def clip(im, out, seconds=8, n=0):
    h, w = im.shape[:2]; p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1280x720", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(seconds * 24):
        t = i / (seconds * 24); z = 1.05 + .07 * t; k = 1280 / w * z; x = (w - w / z) * (.5 + (.35 if n % 2 else -.35) * (t - .5)); y = (h - h / z) * .4; p.stdin.write(cv2.warpAffine(im, np.float32([[k, 0, -x * k], [0, k, -y * k]]), (1280, 720), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).tobytes())
    p.stdin.close(); p.wait()


def main():
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--pictures", required=True); a.add_argument("--music", required=True); a = a.parse_args(); os.makedirs(a.out + "/downloads", exist_ok=True)
    srt = os.path.join(SKILL, "examples", "tomar-pashe.srt"); open(srt, "w", encoding="utf8").write("\n".join(f"{i + 1}\n{stamp(w[0])} --> {stamp(w[1])}\n{w[2]}\n" for i, w in enumerate(WORDS)))
    run = lambda *x: subprocess.run([sys.executable, MICRO, *x], check=True); P = a.out + "/film"; run("new", "-p", P, "--lyrics", srt, "--song", a.music, "--title", "তোমার পাশে", "--people", "Bangladeshi", "--look", "painting", "--lively", "--again")
    J = json.load(open(P + "/film.json", encoding="utf8")); order = fill(J); json.dump(J, open(P + "/film.json", "w", encoding="utf8"), ensure_ascii=False, indent=1); run("check", "-p", P); run("budget", "-p", P); run("desk", "-p", P)
    B = cv2.imread(a.pictures); h, w = B.shape[0] // 3, B.shape[1] // 3; tile = [B[r * h + 2:(r + 1) * h - 2, c * w + 2:(c + 1) * w - 2] for r in range(3) for c in range(3)]
    for i, k in enumerate(order): f = f"{a.out}/downloads/Flow_{chr(122 - i)}_clip.mp4"; clip(tile[SHOTS[k][0]], f, n=i); t = os.path.getmtime(P + "/desk-time.json") + 60 * (i + 1); os.utime(f, (t, t))
    run("collect", "-p", P, "--from", a.out + "/downloads")


if __name__ == "__main__": main()
