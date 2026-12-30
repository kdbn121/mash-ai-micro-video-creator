# The director's guide

`new` gives an empty plan with exact times. You fill `P/film.json`. The engine cannot understand a song or a story. You can. This file is how.

## 1. Understand first, picture later
Read all the words three times.
1. **Who speaks, to whom, when, where?** Bangla hides it in the verb and in তুমি, তুই, আপনি. Say it in one sentence.
2. **`means` for each line:** what is really said, in plain words. Explain idioms, not words. "বুক ফাটে তবু মুখ ফোটে না" is a love that stays silent, not a chest that breaks. River, boat, bird, kohl and monsoon nearly always stand for a person or a wait. `feels`: one or two words.
3. **The turn.** Which line changes the story? The picture changes there too: new light, a new place, someone arrives.
4. **The refrain** (`refrain` has the same number each time): the same place and act, but time has moved. First alone, then doubtful, then answered.
5. Not sure what a line means? Ask the user. A wrong meaning ruins every picture after it.

Only an idea? Write the story first, then divide it: a quarter to meet the person and the wish, half for what stands in the way, the turn near three quarters, a quiet last picture.

## 2. The story block
`theme` one true sentence. `logline` who wants what, and what stands in the way. `want`, `obstacle`, `turn`, `ending`. `thread`: one small thing seen from start to end (a lamp, a letter, an anklet) that changes with the story. The thread turns clips into a film.

## 3. Cast and places
| Field | Write |
|---|---|
| `id` | small letters, becomes the file name: `maya` |
| `name`, `sex`, `age` | invented name, `woman` or `man`, a number. Grown-ups in every love story |
| `look` | people ("Bangladeshi"), face shape, eyes, hair. Skin and build come from `kit/house.json` by themselves |
| `clothes` | colour, cloth, how it is worn. One clear colour for each person |

At most three main people and two to four places. A place: `id`, `name`, `look` (what stands where, where the light comes from, season). Bangladeshi people live in Bangladesh: tin or thatched roofs, ghat, kash grass, tea stall, jamdani, panjabi. Do not mix countries. Never sindoor. Never a real person, actor or singer.

**The user gives a sample picture:** take light, material, lens and colour into `style`. Never the people, clothes or objects in it.

## 4. Shots
| Field | Write |
|---|---|
| `size` | `far wide medium close detail over`. Two alike in a row at most. Feeling: `close` |
| `move` | `still in side up follow`. Half of them `still` |
| `place`, `time` | an id, and the light: `blue dusk, one lamp` |
| `cast` | ids, two at most |
| `action` | one visible thing that happens now, with eyes and hands: "She shelters the flame with her palm and looks past it at the dark water", not "she is sad" |
| `motion` | one small act for eight seconds, plus wind, water, cloth or light |
| `why` | how this shows the line. If you cannot write it, the shot is wrong |
| `make` | `clip` (costs credits), `still` (a picture with a slow camera), `reuse:4` (shot 4 again). `budget --days` fills it |
| `say` | drama only: `[{"who": "maya", "text": "...", "how": "quietly"}]`. 8 seconds hold about 16 words |

Show, do not translate. "মন উড়ে যায়" can be a door left open and a curtain in the wind. No crowds, no fights with contact, no readable writing, no mirrors: video models fail there.

**Cuts that hide the seams.** Every clip is made alone, so two clips of the same view never match. Change the size or the place at each cut. Carry one thing over: the same lamp, the same direction of a look, the same wind.

## 5. Micro drama (`--drama`)
- First shot: the problem is already there. No greeting, no landscape.
- One turn every three or four shots, and the last shot of an episode opens a question.
- One speaker in a shot is safest. Two short lines at most. Then the listener's face.
- Words the people really use, in the user's language. Read them aloud.
- The voice can change from clip to clip. `omni-720` can hold one voice (Ingredients, `@Voice`), at more credits. Or let the user record the lines.

## 6. Before anything is made
Run `check` until no `FIX` is left. Then show the user the story on one page: logline, cast, one line for each shot, free days needed. **Wait for a yes.** A change costs nothing now and a day of credits later.
