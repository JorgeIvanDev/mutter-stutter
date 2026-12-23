# V0.9.2 for independent review

## Status

| Item | State |
|---|---|
| Painted loops for every supported sound | Done: 27 loops, all animated, none static |
| Built into the real practice card | Done. No play buttons, popups or extra screens |
| Drawn (vector) faces | Removed from every screen |
| Tests on the real app | 20 of 20 passed in Chromium (`docs/test-results.txt`) |
| Production (`mutter-stutter.vercel.app`) | Not touched |
| Separate Vercel preview | Link and deployment ID are in the pull request |
| Production builds from this repository | Switched off by `ignoreCommand` in `vercel.json`. Vercel labels a new project's first build Production, and the guard skipped it, so `mutter-stutter-preview` has no production deployment |
| iPhone or Safari test | **Not done.** Only Chromium was available |
| Speech-language pathologist review | **Not done** |

## Check these first

1. **The V0.9.1 source was copied from Vercel's signed-in "View code" page**, because the Vercel connection cannot see the `mutter-stutter` project. The size matches what Vercel shows (47.3 kB) and the script parses, but I could not compare checksums. Please compare yours:
   - `index.html`, 47,327 bytes, SHA-256 `47ff81d112fb6344eca67240d3d070a8f16751220952f559b7a763059ace997d`
   - `prototype-schema.sql`, 1,080 bytes, SHA-256 `c6b207ec66913b4d7ef17507e8612f41e7bed186448d888d6f804349faf19b9c`
   - If yours differs, run `python3 tools/integrate.py YOUR_V0.9.1_FOLDER mouth/v1 mouth/v1/hero.webp NEW_FOLDER`. It makes only exact, single-match edits and stops if anything is unexpected. On my copy it rebuilds this branch's `index.html` byte for byte.
2. **`mutter-m-loop.webp` (5.66 kB) could be viewed but not downloaded.** It does animate in the live V0.9.1 page. V0.9.2 no longer uses it.
3. **The mouth positions.** Each has a source in `docs/SOURCES.md`. L, N, T, D and R are worth the closest look.

## What changed in the app

`tools/integrate.py` lists every edit. In plain terms:

| Change | Why |
|---|---|
| `inlineCoach()` shows a painted loop, chosen by sound | The assignment |
| R and blends show loops above the existing parent advice | R shows its two common shapes. "stop" shows S, then T |
| AH, EE and OO each have their own mouth | EE used the S mouth before |
| Mouth coach opens three cards for Vowels and Blends | Only the first was reachable there. Other sounds still open one card |
| Home screen uses the painted boy | It was a drawn face |
| Switching away from the app no longer clears a half-typed word | Bug in V0.9.1, confirmed by a test |
| Home title fits phones 320 to 375 px wide | It ran up to 30 px off the screen in V0.9.1 |
| Unused drawing code and old prototype styles removed | `index.html` went from 47,327 to 34,876 bytes |

Not edited: recording, playback, rep counting, ratings, targets, daily planner, progress, backup and import, sync lab, and the `mutter-v1` data format.

## Evidence that the workflow is unchanged

- The same 43-step visit was run in V0.9.1 and V0.9.2. Saved data, screen text and status messages were identical at every step.
- Cues, parent cues, example words and buttons were compared on all 145 sound and word cards. They match, except that R and Blends each gained one sentence for the parent.
- The daily planner picked the same cards in both versions for 200 random histories.

## Found in V0.9.1 and left alone

- If `mutter-v1` ever holds the wrong type, the app breaks: `"targets": null` blanks the home screen, and a bad `ratings`, `history` or `bank` value breaks Results, Progress or My Words. I found no path in the app that writes such data, and import rejects it. A type check where the data loads would fix it.
- Words in My Words that are tagged Blends or Vowels show text only, because the app cannot know which mouths they need.

Escaping, backup validation, microphone release and recording cleanup held up in testing.

## How the loops are made

- **Face:** the original painted pixels from the sheets. Lips and chin are warped, upper teeth stay fixed, and the tongue is its own layer. No crossfades. The tongue comes from the TH painting. L, N, T and D use it flipped, because the sheets show it lying flat for those sounds.
- **Cut-away:** the painted head is kept. The inside of the mouth is redrawn by code in the same painted style, so that the jaw, lips, tongue and soft palate can move.
- **Marks:** three dashes mean air, two waves mean voice, and dashes at the nose mean nose air.
- One file holds both views, so they cannot drift out of step. All are 812 x 386 and loop forever.
- The source panels are about 270 px wide and were enlarged 2x, so the loops cannot be sharper than that.
- Rebuilding F, TH, R and the home character from the original sheets gave byte-identical files.

## Loops

| Sound | File | Frames | Length | Size | Shows |
|---|---|---|---|---|---|
| F | `mouth-f.webp` | 30 | 2.6 s | 257 KB | lower lip to upper teeth, air |
| L | `mouth-l.webp` | 36 | 2.8 s | 257 KB | tip to ridge, voice |
| S | `mouth-s.webp` | 30 | 2.6 s | 268 KB | teeth close, tongue near ridge, air |
| TH | `mouth-th.webp` | 36 | 2.8 s | 283 KB | tip between teeth, air |
| M | `mouth-m.webp` | 30 | 2.6 s | 271 KB | lips closed, nose air |
| P | `mouth-p.webp` | 25 | 2.6 s | 212 KB | lips closed, puff |
| B | `mouth-b.webp` | 25 | 2.6 s | 226 KB | lips closed, voiced release |
| N | `mouth-n.webp` | 30 | 2.6 s | 241 KB | tip to ridge, nose air |
| T | `mouth-t.webp` | 25 | 2.6 s | 203 KB | tip to ridge, puff |
| D | `mouth-d.webp` | 25 | 2.6 s | 206 KB | tip to ridge, voiced release |
| K | `mouth-k.webp` | 25 | 2.6 s | 254 KB | back to soft palate, puff |
| G | `mouth-g.webp` | 25 | 2.6 s | 259 KB | back to soft palate, voiced release |
| H | `mouth-h.webp` | 30 | 2.6 s | 281 KB | open mouth, air |
| W | `mouth-w.webp` | 22 | 2.2 s | 203 KB | rounded, then opens |
| Y | `mouth-y.webp` | 22 | 2.2 s | 200 KB | middle of tongue high, then opens |
| NG | `mouth-ng.webp` | 30 | 2.6 s | 279 KB | back to lowered soft palate, nose air |
| Z | `mouth-z.webp` | 30 | 2.6 s | 276 KB | as S, voice |
| SH | `mouth-sh.webp` | 30 | 2.6 s | 253 KB | rounded lips, tongue behind ridge, air |
| CH | `mouth-ch.webp` | 25 | 2.6 s | 228 KB | tongue closes, opens into SH |
| J | `mouth-j.webp` | 25 | 2.6 s | 230 KB | tongue closes, opens into ZH |
| V | `mouth-v.webp` | 30 | 2.6 s | 264 KB | lower lip to upper teeth, voice |
| R | `mouth-r.webp` | 66 | 4.8 s | 493 KB | bunched, then tip up |
| DH | `mouth-dh.webp` | 36 | 2.8 s | 295 KB | tip between teeth, voice |
| ZH | `mouth-zh.webp` | 30 | 2.6 s | 259 KB | as SH, voice |
| AH | `mouth-ah.webp` | 30 | 2.6 s | 291 KB | jaw and tongue low |
| EE | `mouth-ee.webp` | 30 | 2.6 s | 270 KB | lips spread, tongue high front |
| OO | `mouth-oo.webp` | 30 | 2.6 s | 260 KB | lips rounded, tongue high back |

Each sound also has a `-still.webp`. It appears while the loop downloads, if the download fails, and for people who turn on Reduce Motion. SHA-256 for every file is in `mouth/v1/manifest.json`.

## What the tests cover

Every sound on its own card, seven screen widths and landscape, three recorded reps with playback, the 12-second limit, refused microphone and camera, mirror, sound check and targets, My Words with unsafe text, milestones, backup and restore with bad files, sync lab, reduced motion, older and unreadable saved data, slow and failed downloads, and a check that nothing is sent anywhere. All data was synthetic. The microphone and camera were Chromium's built-in fakes.
