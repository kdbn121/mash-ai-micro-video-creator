<div align="center">

# MASH AI Micro Video Creator

**An idea, lyrics or an .srt goes in. One long film comes out.**
গানের কথা দিন, পুরো মিউজিক ভিডিও নিন।

![A music video made from Bangla lyrics: a couple under the stars and in the rain, words filling with gold](docs/media/film.webp)

[Watch](#see-it-in-glass) · [Download first](#download-these-first) · [Install](#install) · [Use](#use) · [Free limits](#free-every-day) · [Questions](#good-to-know)

</div>

`/mash-ai-micro-video-creator` is a skill for Claude and other agents that read `SKILL.md`. Your agent reads the words, finds the meaning and the feeling, and writes a story with people and places. The engine turns it into prompts for Google Flow, counts your free credits, sorts the clips you download and joins them into one film.

## See it in glass

![One song in, one film out, in blue and orange glass](docs/media/open.webp)

[Watch the film, 36 seconds, with sound](docs/media/glass-film.mp4) · [Watch the whole example, 44 seconds](docs/media/tomar-pashe.mp4)

**About the example:** the words and the people are invented. Its clips are stand-ins, painted pictures with a slow camera, so that everything here could be built without using anybody's credits. The timing, the joining and the golden lyrics are the real engine. `demo/make_demo.py` makes it again.

## New in 1.1

| | |
|---|---|
| **Songs get the karaoke marker** | Gold fills each word, a gold dot hops over the word being sung, four dots count in. Dramas, films and shorts get quiet subtitles instead, never the marker |
| **Faces that stay** | Character sheets with three views, extra outfits, and pictures of the things that matter |
| **Rooms that stay** | A shot can go on from the one before: its last frame is on the desk, ready to attach |
| **Better second tries** | `redo 7 --why changed` adds the right sentence to the prompt |
| **More film for a clip** | Two or three camera shots inside one clip |
| **Series** | `--same-as EP1` takes people, places and look into the next episode |

## What you give, what you get

![Idea, lyrics, .srt or drama](docs/media/give.jpg)

## How it works

![Read, plan, prompt, collect, join](docs/media/steps.jpg)

**The desk.** One page with every prompt, a copy button, the pictures to add, and the clips for each free day.

![The desk page: copy a prompt, mark it as made](docs/media/desk.webp)

**The sheet.** After each day you see all shots at once and what should happen in them. A clip in the wrong place is swapped with one line.

![All ten shots of the example on one sheet](docs/media/sheet.jpg)

## Free, every day

![50 credits a day, 10 credits a clip, 5 clips a day](docs/media/free.jpg)

Flow has no long free clips. A long film is many short clips joined well, over a few days. `budget --days 2` fits your film into the days you have: the strongest shots stay clips, a returning refrain shows its clip again, quiet shots become pictures with a slow camera.

From Google's own pages: [credits](https://support.google.com/flow/answer/16526234), [models](https://support.google.com/flow/answer/16352836). The numbers are in [`kit/flow.json`](skills/mash-ai-micro-video-creator/kit/flow.json): change one there and everything follows.

## Download these first

| Get this | Why | How |
|---|---|---|
| **Python 3.10 or newer** | runs the engine | [python.org/downloads](https://www.python.org/downloads/). On Windows tick **Add Python to PATH** |
| **ffmpeg** | joins sound and video | Windows: `winget install Gyan.FFmpeg`. Mac: `brew install ffmpeg`. Linux: `sudo apt install ffmpeg` |
| **A Google account** | makes the clips | open [flow.google.com](https://flow.google.com/). You must be 18 or older, in a country where Flow works |

## Install

**Claude Code**
```
/plugin marketplace add kdbn121/mash-ai-micro-video-creator
/plugin install mash-ai-micro-video-creator@mashwood-micro
```

**Claude app and other agents:** [download the `.skill` file](https://github.com/kdbn121/mash-ai-micro-video-creator/raw/main/download/mash-ai-micro-video-creator.skill) and add it as a skill.

Then once:
```
pip install -r requirements.txt
python skills/mash-ai-micro-video-creator/scripts/micro.py doctor
```

## Use

Ask your agent:
```
/mash-ai-micro-video-creator make a music video from song.mp3 and lyrics.srt, Bangladeshi people
/mash-ai-micro-video-creator micro drama: a letter arrives ten years late. One minute, tall, in Bangla
```

Or run it yourself:

| Step | Command |
|---|---|
| 1. Start | `micro.py new -p my-film --lyrics song.srt --song song.mp3 --title "তোমার পাশে"` |
| 2. Fill `film.json` with your story | [the director's guide](skills/mash-ai-micro-video-creator/references/director.md) shows how, [here is a finished one](skills/mash-ai-micro-video-creator/examples/tomar-pashe.film.json) |
| 3. Check it | `micro.py check -p my-film` |
| 4. Count the days | `micro.py budget -p my-film --days 2` |
| 5. Make the desk | `micro.py desk -p my-film`, open `desk.html`, copy, paste in Flow, download |
| 6. Collect | `micro.py collect -p my-film --from ~/Downloads` |
| 7. Join | `micro.py join -p my-film --brand "MY CHANNEL"` |

| Option | What it does |
|---|---|
| `--tall` | 1080x1920 for TikTok, Reels and Shorts |
| `--drama` | people speak, the clips keep their own sound |
| `--lively` | a cut every 4 to 6 seconds, needs more clips |
| `--look drama` | also `painting`, `donghua`, `film` |
| `join --draft` | the whole film from day one, with empty places |
| `join --words mark` | the karaoke marker, songs only (by itself when there are lyrics) |
| `join --words plain` | quiet subtitles |
| `join --subs` | the spoken words of a drama on the picture |
| `join --teaser 5,8` | three seconds of the strongest shots before a drama |

## Good to know

- **It does not make the clips.** Google Flow does, with your account and by your hand. Any other `.mp4` works too: save it as `clips/007.mp4`.
- **No tricks with second accounts.** Google can close them. Use fewer clips, more days or a paid plan.
- **Lyrics without times** are spread by length, and that is only a guess. An `.srt` is much better, and an `.lrc` with a time for every word puts the gold dot exactly on the voice. [MASH Tube Video Skill](https://github.com/kdbn121/mash-tube-video-music-lyrics-skill) makes one from your song.
- **Your own look.** Skin, light and colour of invented people are in [`kit/house.json`](skills/mash-ai-micro-video-creator/kit/house.json). Change them for all films, or in `film.json` for one.
- **Use songs, lyrics and faces you may use.** On YouTube, mark the video as altered or synthetic when it looks real.

## Licence

[MIT](LICENSE). MASHWOOD CREATIONS. The two fonts have the SIL Open Font License, its texts are beside them. The music in the example films is by MASHWOOD CREATIONS and is not part of the MIT licence.
