"""python -m unittest discover -s tests      (needs ffmpeg, makes its own small clips)"""
import json, os, subprocess, sys, tempfile, time, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path[:0] = [ROOT + "/skills/mash-ai-micro-video-creator/scripts", ROOT + "/demo"]
import micro as m, make_demo as demo

SRT = ROOT + "/skills/mash-ai-micro-video-creator/examples/tomar-pashe.srt"


def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
def clip(f, hue, sec=8, size="640x360", freq=300): ff("-f", "lavfi", "-i", f"color=c={hue}:s={size}:r=24:d={sec}", "-f", "lavfi", "-i", f"sine=f={freq}:d={sec}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", f)


class Words(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(m.timed("1\n00:00:01,500 --> 00:00:03,000\nhello <i>you</i>\n"), [(1.5, 3.0, "hello you")])
        self.assertEqual(m.timed("[00:10.50]one\n[00:14.00]two"), [(10.5, 14.0, "one"), (14.0, 19.0, "two")])
        self.assertEqual(m.timed("[Verse]\nno times"), [])
        r = m.rough("[Verse]\nশহর জুড়ে\n\nsecond line", 60); self.assertEqual(len(r), 2); self.assertTrue(0 < r[0][0] < r[0][1] <= r[1][0] < r[1][1] < 60)

    def test_no_holes(self):
        for lines, dur in (([(5.5, 9, "a"), (10, 14, "b"), (40, 44, "c")], 60), ([], 33.3), ([(i * 1.5, i * 1.5 + 1.4, "x") for i in range(40)], 62), ([(1, 2, "a")], 3)):
            for most in (9.4, 6):
                s = m.slots(lines, dur, most); self.assertEqual(s[0][0], 0); self.assertAlmostEqual(s[-1][1], dur, 2)
                for (a, b), (c, _) in zip(s, s[1:]): self.assertEqual(b, c)
                self.assertTrue(all(0 < b - a <= most + .01 for a, b in s), s)

    def test_word_times(self):
        w = m.word_times("[00:05.00]<00:05.00>one <00:05.50>two <00:07.00>\n[00:09.00]plain"); self.assertEqual(w, {5.0: [(5.0, "one"), (5.5, "two"), (7.0, "")]})

    def test_marker_only_on_songs(self):
        import numpy as np, words
        L = [dict(start=4, end=7, text="চলো হাঁটি নদীর ধারে"), dict(start=7.5, end=10, text="হাতে রেখে হাত")]; gold = lambda g: int(((g[..., 2] > 235) & (g[..., 1] > 190) & (g[..., 0] < 100)).sum())
        for W, H in ((1920, 1080), (1080, 1920), (960, 540)):
            a = np.zeros((H, W, 3), "u1"); b = a.copy(); words.Words(W, H, L, "mark", duration=20).draw(a, 5.5); words.Words(W, H, L, "plain", duration=20).draw(b, 5.5)
            self.assertGreater(gold(a), 100); self.assertEqual(gold(b), 0); self.assertGreater(int(b.max()), 200)
        t = words.Words(1920, 1080, L, "mark", duration=20); self.assertLess(t.blocks[0]["a"], 4 - 4 * words.BEAT)      # room for the count-in

    def test_refrain(self): self.assertEqual(m.refrains(["a b c", "x y z", "A b  c!"]), [0, None, 0])


class Film(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.d = self.t.name; self.P = self.d + "/my film"
    def tearDown(self): self.t.cleanup()
    def J(self): return json.load(open(self.P + "/film.json", encoding="utf8"))

    def test_song(self):
        ff("-f", "lavfi", "-i", "aevalsrc='0.2*sin(1500*t)*(0.3+0.7*gt(mod(t,14),7))':d=44", self.d + "/s.mp3")
        m.main(["new", "-p", self.P, "--lyrics", SRT, "--song", self.d + "/s.mp3", "--title", "তোমার পাশে", "--people", "Bangladeshi", "--tall"])
        with self.assertRaises(SystemExit): m.main(["check", "-p", self.P])            # an empty plan is refused
        with self.assertRaises(SystemExit): m.main(["desk", "-p", self.P])
        J = self.J(); demo.fill(J); m.save(J, self.P + "/film.json")
        with self.assertRaises(SystemExit) as e: m.main(["check", "-p", self.P])
        self.assertEqual(e.exception.code, 0)
        m.main(["budget", "-p", self.P, "--days", "1"]); J = self.J(); self.assertEqual(sum(s["make"] == "clip" for s in J["shots"]), 5); self.assertEqual(m.check(J), [])
        m.main(["desk", "-p", self.P]); page = open(self.P + "/desk.html", encoding="utf8").read(); self.assertNotIn("/*DATA*/null", page); self.assertIn("Keep exactly the face", page)
        dl = self.d + "/dl"; os.mkdir(dl); clip(dl + "/older.mp4", "red"); os.utime(dl + "/older.mp4", (1, 1)); n = [s["n"] for s in J["shots"] if s["make"] == "clip"]
        for i, h in enumerate(["blue", "green", "teal", "navy", "purple"]): f = f"{dl}/z{9 - i}.mp4"; clip(f, h, size="360x640"); os.utime(f, (time.time() + i + 5,) * 2)
        m.main(["collect", "-p", self.P, "--from", dl]); led = json.load(open(self.P + "/collected.json")); self.assertEqual([led[k] for k in sorted(led, reverse=True)], [f"clips/{x:03d}" for x in n])
        with self.assertRaises(SystemExit): m.main(["collect", "-p", self.P, "--from", dl])       # nothing is taken twice
        rest = [s["n"] for s in J["shots"] if s["make"] == "still"]
        if rest:
            with self.assertRaises(SystemExit): m.main(["join", "-p", self.P])          # a hole is never hidden
        m.main(["join", "-p", self.P, "--draft", "--brand", "TEST NAME"]); r = m.probe(self.P + "/out/draft.mp4"); self.assertEqual((r["w"], r["h"]), (540, 960)); self.assertAlmostEqual(r["seconds"], J["duration"], delta=.12); self.assertTrue(r["sound"])
        a, b = n[:2]; x = open(f"{self.P}/clips/{a:03d}.mp4", "rb").read(); m.main(["swap", "-p", self.P, str(a), str(b)]); self.assertEqual(x, open(f"{self.P}/clips/{b:03d}.mp4", "rb").read())

    def test_drama(self):
        m.main(["new", "-p", self.P, "--idea", "a letter comes late", "--length", "24", "--drama", "--language", "Bangla"]); J = self.J(); self.assertEqual(len(J["shots"]), 3); demo.fill(J, []); m.save(J, self.P + "/film.json")
        J["shots"][0]["say"] = [dict(who="maya", text="তুমি এত দেরি করলে কেন?", how="quietly")]; J["shots"][1]["say"] = [dict(who="arif", text="word " * 30)]; self.assertTrue(any("spoken words" in x[1] for x in m.check(J)))
        J["shots"][1]["say"] = [dict(who="arif", text="চিঠিটা আজ পেয়েছি।")]; m.save(J, self.P + "/film.json"); self.assertIn('Maya says in Bangla, quietly: "তুমি', m.prompt(J, "clip", J["shots"][0]))
        for i, s in enumerate((8, 8, 6)): clip(f"{self.P}/clips/{i + 1:03d}.mp4", "navy", s, freq=300 + 200 * i)
        ff("-f", "lavfi", "-i", "sine=f=90:d=5", self.P + "/song.mp3"); J["song"] = "song.mp3"; m.save(J, self.P + "/film.json")
        with self.assertRaises(SystemExit): m.main(["join", "-p", self.P, "--draft", "--words", "mark"])      # never on a drama
        m.main(["join", "-p", self.P, "--draft", "--teaser", "2"]); self.assertAlmostEqual(m.probe(self.P + "/out/draft.mp4")["seconds"], 24.8, delta=.25)
        m.main(["join", "-p", self.P, "--draft", "--subs"]); r = m.probe(self.P + "/out/draft.mp4"); self.assertAlmostEqual(r["seconds"], 21.8, delta=.25); self.assertIn("চিঠিটা", open(self.P + "/out/draft.srt", encoding="utf8").read())

    def test_continue_redo_episode(self):
        m.main(["new", "-p", self.P, "--idea", "a letter comes late", "--length", "24", "--drama"]); J = self.J(); demo.fill(J, []); J["cast"][0]["outfits"] = {"work": "a grey cotton apron over a white blouse"}; J["props"] = [dict(id="letter", name="Letter", look="a yellowed envelope with a blue wax seal")]
        S = J["shots"]; S[1].update(after=1, props=["letter"], wear={"maya": "work"}); self.assertTrue(any("no state" in x[1] for x in m.check(J))); S[1]["state"] = "Maya kneels by the door, the letter in her left hand, she looks at Arif"
        S[2]["beats"] = [dict(size="close", action="Maya reads the letter with wide eyes", say=[dict(who="maya", text="Ten years?")]), dict(size="medium", action="Arif turns to the window, silent and pale")]; self.assertFalse([x for x in m.check(J) if x[0] == "FIX "]); m.save(J, self.P + "/film.json")
        t = m.prompt(J, "clip", S[1]); self.assertIn("grey cotton apron", t); self.assertIn("frame of shot 1", t); t = m.prompt(J, "clip", S[2]); self.assertIn("2 camera shots", t); self.assertIn('"Ten years?"', t); self.assertIn("mid-grey", m.prompt(J, "cast", J["cast"][0]))
        self.assertEqual(m.carried(self.P, S[1]), []); clip(self.P + "/clips/001.mp4", "blue"); m.main(["desk", "-p", self.P]); self.assertIn("carry/001-last.jpg", open(self.P + "/desk.html", encoding="utf8").read())
        m.main(["frame", "-p", self.P, "1", "--at", "3", "6"]); self.assertEqual(len(m.carried(self.P, S[1])), 2)
        m.main(["redo", "-p", self.P, "1", "--why", "changed"]); self.assertFalse(os.path.exists(self.P + "/clips/001.mp4")); self.assertIn("exactly, from the first frame", open(self.P + "/prompts.md", encoding="utf8").read())
        clip(self.P + "/cast/maya.mp4", "red", 1); m.main(["new", "-p", self.d + "/ep2", "--idea", "the answer", "--drama", "--same-as", self.P]); self.assertEqual(json.load(open(self.d + "/ep2/film.json", encoding="utf8"))["cast"], J["cast"]); self.assertTrue(os.path.exists(self.d + "/ep2/cast/maya.mp4"))


if __name__ == "__main__": unittest.main()
