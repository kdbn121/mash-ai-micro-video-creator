---
name: mash-ai-micro-video-creator
description: "Turns an idea, lyrics or an .srt file into one long AI music video or micro drama. Reads the words first: meaning, feeling, story, people, places. Then writes a prompt for every shot for Google Flow, plans the 50 free credits a day, sorts the downloaded clips and joins them into one finished film with the song, or with speaking people, and lyrics that fill with gold. Use for /mash-ai-micro-video-creator, 'make a music video from these lyrics', 'video from my .srt', 'AI micro drama', 'short drama', 'story video from an idea', 'Google Flow video', 'free Veo video', 'long AI video from short clips', 'join my AI clips into one film', 'Flow prompts for my song'. Bangla first, every language works. Not for karaoke with the singer taken out (mash-tube-video-skill)."
---

# MASH AI Micro Video Creator

Idea, lyrics or .srt in. One long film out. By MASHWOOD CREATIONS. MIT.

**You understand and direct. The engine counts, checks, sorts and joins.** `M` below is `python <this folder>/scripts/micro.py`, `P` is the project folder.

First time: `M doctor`, then `pip install -r requirements.txt` and ffmpeg if something is missing.

## What the user gives
| They give | You run |
|---|---|
| .srt, .vtt or .lrc and the song | `M new -p P --lyrics song.srt --song song.mp3 --title "..."` |
| Lyrics without times and the song | the same with the .txt. The times are ROUGH: say so, and make an .srt first when `mash-tube-video-skill` or `mash-lyrics-grabber` is installed |
| Only an .srt | without `--song`: a film with the exact times and no sound |
| An idea for a film with music | `M new -p P --idea "..." --length 64 [--song music.mp3]` |
| An idea for a micro drama, people speak | `M new -p P --idea "..." --length 64 --drama --language Bangla` |

Add `--tall` for TikTok, Reels and Shorts, `--people "Bangladeshi"`, `--look drama|painting|donghua|film`. `--lively` cuts every 4 to 6 seconds: richer, but more clips and more free days. Without it one clip fills up to 9.4 seconds. Ask one question at most: wide or tall, if it is not clear.

## The run
1. **Understand.** Read `references/director.md`. Fill `P/film.json`: meaning and feeling of every line, story, cast, places, one action for each shot. `M check -p P` until no `FIX` is left.
2. **Count the free days.** `M budget -p P` shows all models. `M budget -p P --days 2` fits the film into two days: the strongest shots stay clips, a returning refrain shows its clip again, quiet shots become pictures with a slow camera.
3. **Show the story on one page**, with the free days. Wait for a yes.
4. **The desk.** `M desk -p P` writes `P/desk.html`: every prompt with a copy button, day by day. Give the user the file and these steps: open it, copy, paste in Google Flow, download, press "Mark as made". Read `references/google-flow.md` before you answer questions about Flow.
5. **Collect.** `M collect -p P --what pictures --from "C:/Users/NAME/Downloads"`, look at the faces, run `desk` again so that it shows them. Each day: `M collect -p P --from ...`. Files are sorted by download time. **Open `P/sheet.jpg` and compare every picture with its action.** Wrong place: `M swap -p P 3 5`. Make one again: `M collect -p P --only 7`.
6. **Draft early.** `M join -p P --draft` shows the whole film with empty places from day one.
7. **Join.** `M join -p P --brand "NAME" [--logo L.png]` gives `P/out/film.mp4` (1920x1080 or 1080x1920, -14 LUFS) and `film.srt`. Drama: `--subs` shows the spoken words. The soft sounds of the clips under the song: `--clip-sound`.
8. **Look before you hand it over.** Take five stills from the film, one at the first lyric line, one at a dissolve, one at the end. Lyrics readable, faces the same, nothing cut off.

No shell on this machine? Write `film.json` and the prompts from step 1 by hand with `references/director.md`, and give the user the commands.

## House rules
- People: `kit/house.json`. Invented grown-ups only, never a real person. The user asks for another skin tone or build: write it in `people_look` of the film.
- Never sindoor. Look at the hair parting of every finished picture, and have it made again when there is red.
- Calm camera: no shake, no fast zoom, no flash. Lyrics straight on the picture, no box, no neon or glass letters. In Bangla a music break is "মিউজিক".
- No second accounts for more free credits. No generating in the user's browser without their yes to the number of credits.
- Never put one user's channel name or logo into another user's film.

## Say it honestly
- The engine makes no clips. Google Flow does, with the user's account and by the user's hand.
- Faces from Flow can still drift. Pictures as Ingredients help, they do not promise.
- You cannot hear. Ask the user to listen to the first chorus.
- The user needs the right to the song and the lyrics. Say it once when they are someone else's.

## When something goes wrong
| You see | Do |
|---|---|
| `Nothing new to collect` | Wrong folder, or the files are older than the desk: `--all` |
| A clip is in the wrong shot | `swap`, or `collect --only 7` with only that file in the folder |
| Flow says no credits | Tomorrow. The first clip of a day starts the next 24 hours |
| Flow refuses a prompt | Take out the words about age, body or a real place name, keep the action |
| Another price in Flow | Change it in `kit/flow.json`, then `budget` and `desk` again |
| The words come too early | Correct `start` and `end` of the lines in `film.json`, then `join`. No new clips needed |
