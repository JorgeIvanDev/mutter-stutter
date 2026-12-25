# V0.12.0 for independent review

## New in this version: star bubbles, a star total and stickers

The owner's son enjoys the app. The owner asked for "a little sound or stars or something that pops up", then for stars or stickers that add up, and settled on bubbles.

| What he sees | When |
|---|---|
| A star in a bubble rises in front of the mouth picture with a few plain bubbles and a soft chime. He can pop them with a finger. The star flies to his total | After every practice try that counts: Next repetition, Finish set, or Said it without recording. Never after Skip rep |
| A sticker bubble joins them | Every tenth star |
| Plain bubbles and a short tune, then his total and any new sticker | On the finish screen |
| My stickers: 48 picture words. Tapping one says its name | From Home, at any time |

- **Stars count tries, never accuracy.** The rating has no effect. A test gives each of the four answers and compares the whole result. Sound checks show plain bubbles and give no stars, because those tries were never part of the practice total.
- **Nothing new is saved about him.** The total is counted from the practice tries already in `mutter-v1`, so earlier practice counts and a backup carries it. The one new stored item is `mutter-quiet`, the setting of the sound button (🔔 on the practice card).
- **His voice comes first.** Record removes the bubbles and stops any sound. Nothing sounds while he records, while a recording plays back, or while Hear it is talking.
- **Nothing waits for the bubbles.** A bubble he leaves alone pops by itself, without a sound.
- **With Reduce Motion on,** bubbles stand still and fade, and nothing flies.

**The page also moves in three places now.** Before, it stayed wherever the last tap left it.

| When | What it does |
|---|---|
| A new word, or the finish | Scrolls up only if its top is off the screen. The cheer used to open partly hidden |
| After a try | Slides the mouth picture back into view if it was scrolled away, but never so far that the next buttons leave the screen |
| Any other screen | Opens at its top |

**Look hardest at these two:**

1. **`launch()` and `burst()`.** Bubbles sit in a layer over the page. A tap on a bubble must never reach the button behind it, and a tap anywhere else must reach the page. Tests cover quick taps and a long press.
2. **Sound on a real iPhone.** The sounds are worked out in the page as short WAV clips and played by ordinary audio players, because Web Audio goes quiet with the iPhone's silent switch ([WebKit 237322](https://bugs.webkit.org/show_bug.cgi?id=237322)). Safari lets a page start a player only from a finished tap, and a pop starts when the finger lands. So the pop players are prepared inside the tap on the practice button, which lifts that rule for each player ([WebKit 134925](https://bugs.webkit.org/show_bug.cgi?id=134925)). If Safari still refuses, the pop sounds when the finger lifts. **Nobody has heard this on a phone yet.**

`tools/mouth/fun.py` draws the star and the bubble. The stickers are the phone's own emoji with a white edge, so they look a little different on each make of phone.

## Better on a real phone (V0.11.0)

The owner asked what would make the app better, and to build and merge it. These came first because they affect every session on an iPhone.

| Problem | What the app does now |
|---|---|
| Safari can erase a site's saved data after seven days of use without a visit. A week off could lose his progress | The app can go on the Home Screen, where that rule does not apply. After three tries, an iPhone parent sees one short notice with the steps. "Not now" hides it for good, and Progress & backup keeps the link |
| A Home Screen app starts with its own empty storage | The steps begin with Export progress file and end with importing it |
| iPhones list robot and joke voices to web pages, and "Hear it" took the first American voice | `bestVoice()` picks a natural American voice. Robots are the last resort, and joke voices are never used |
| The phone dims and locks while he watches the mouth | The screen stays on during practice and sound checks only |
| Each new card waited for its animation | The next card's animation is fetched while he works on this one |
| Nothing opened without a signal | `sw.js` keeps the page and every animation already seen. On the Home Screen, every picture is saved once, about 8 MB |

Finishing a session now shows the character, a star for each try, any new milestone, and one next step. After two Clear ratings in a row for a sound in single words, that step is silly phrases for the same sound. Stars count tries, never accuracy. With Reduce Motion on, nothing moves.

Silly phrases lists his focus sounds first.

**Recording, reps, ratings, daily training and the saved data are unchanged.** The 43-step comparison with V0.9.1 still matches, leaving out what is marked `data-new`.

**Look hardest at `sw.js`.** A mistake there could pin an old version on a phone. It always asks the network for the page first and uses the saved copy only if the network or server fails, or takes over four seconds. Tests cover all three, and check that a new version on the server shows on the next visit.

## Silly phrases (V0.10.0)

The owner also asked for phrases that practice one sound, such as "My shoe is in the shower." Home now has a **Silly phrases** button. Pick one of the 30 sounds and three phrases open, one at a time, on the ordinary practice card: same mouth loop, three reps, recording, playback and parent rating. The target letters are green and underlined. There are 120 phrases, four for each sound, and each visit starts with the ones not said for longest. `docs/PHRASES.md` has the full list.

| Rule for every phrase | How it is checked |
|---|---|
| It holds its sound at least twice, and every one is marked | By pronunciation, not spelling. `tools/phrases.py` uses the CMU Pronouncing Dictionary |
| It never holds the sound a child is most likely to say instead, such as S in an SH phrase or W in an R phrase | Same tool. As a test of the tool, 53 swap sounds were put in on purpose and all were caught |
| It takes three lines at most, with nothing off screen | All 120 drawn at five widths, from 320 px |

**Saved data.** Reps and ratings are saved under the sound's own ID, with the phrase as the word. Totals, streaks and backups work as before, and a backup made here still imports into V0.9.1.

**Daily training ignores phrase records**, so a hard phrase cannot send a child back to syllables. Without that filter, 115 of 200 random histories would have got different daily cards.

**What changed in `index.html`:** the `PHRASES` table, `silly()`, `promptHTML()`, the Home button and the new screen. The Mouth coach grid moved into `soundGrid()` so both screens share it. `observations()` and `planWorkout()` each gained one filter. In My Words, anything over 20 characters now uses the smaller text.

**Not checked:** Claude wrote the phrases, not a speech-language pathologist. The swap sounds follow ASHA's common patterns plus a few close pairs (`docs/SOURCES.md`), so a child with a different pattern may need other phrases.

## Changes made after the first review (V0.9.3)

| Point raised | Result |
|---|---|
| A wrong value in saved data crashes the app | Fixed. See "Storage protection" |
| Is the V0.9.1 baseline genuine? | Settled by the reviewer: it matches the deployed V0.9.1 apart from a trailing newline |
| iPhone microphone, camera and playback | Still open. Needs a person with the phone |
| Tongue placement | Still open. Needs a speech-language pathologist |

One small extra: Mouth coach now has its own button for AH, EE, OO and each blend. Before, OO could only be reached by going through AH and EE.

## Storage protection

V0.9.1 and V0.9.2 had two problems. A wrong value in `mutter-v1` could blank a screen. Worse, the app saved over the stored data as soon as it opened, so anything it could not read was gone for good.

Now `readSaved()` checks each entry on its own:

- Usable entries are kept exactly as stored.
- If only the date of an entry is unreadable, the practice still counts and takes its neighbour's date.
- Entries that would break a screen are left out.
- If anything had to change, the untouched original is first copied to `mutter-v1-damaged-<time>`. The parent sees a short notice, and Progress & backup offers "Save as file" and "Remove".
- If there is no room for that copy, the app does not save at all until the original is removed or a backup is imported, and it says so.
- Sound names this version does not know are kept, so going back a version does not lose newer progress.

Evidence:

| Test | Result |
|---|---|
| 19 kinds of damage, each opened as a real page load, then every screen and a full practice round | No errors. Good entries intact. Original byte for byte |
| 500 rounds of random damage | No crash, no undamaged entry lost, no rep lost while the event list was readable, and a second load finds nothing to repair |
| 300 random healthy histories | Loaded exactly as stored. No copy, no notice |
| Data in the exact form the live V0.4 app writes, read from its source | Loaded untouched, every rep counted, backup can be restored |
| No room for the copy | Original never overwritten |

The damage and no-room tests fail on V0.9.2, as they should.

## Status

| Item | State |
|---|---|
| Painted loops for every supported sound | Done: 27 loops, all animated, none static |
| Built into the real practice card | Done. No play buttons, popups or extra screens |
| Drawn (vector) faces | Removed from every screen |
| Tests on the real app | 47 of 47 passed in Chromium (`docs/test-results.txt`) |
| Production (`mutter-stutter.vercel.app`) | Not touched |
| Separate Vercel preview | Link and deployment ID are in the pull request |
| Production builds from this repository | Switched off by `ignoreCommand` in `vercel.json`. Vercel labels a new project's first build Production, and the guard skipped it, so `mutter-stutter-preview` has no production deployment |
| Safari's engine | The suite passes in WebKit on GitHub, apart from tests that need a pretend microphone |
| iPhone Safari, simulated (iPhone 16 on iOS 26.2, iPhone 17 on iOS 26.5) | V0.12.0 passes on both: opens, natural voice, every screen fits, all mouth pictures load, mouths move, the finish, star bubbles rise and pop where he sees them, the star reaches the total, the chime plays (tested silent), works with the server off, no script errors. Recording and camera could not be tested there |
| A real iPhone | **Not checked here.** The owner's son uses the app and enjoys it. Recording, listening back, the new sounds and the Home Screen steps still need a person with the phone to confirm them |
| Speech-language pathologist review | **Not done** |

## Check these first

1. **`readSaved()` in `index.html`.** It decides what happens to a child's real progress.
2. **`mutter-m-loop.webp` (5.66 kB) could be viewed but not downloaded.** It does animate in the live V0.9.1 page. V0.9.2 no longer uses it.
3. **The mouth positions.** Each has a source in `docs/SOURCES.md`. L, N, T, D and R are worth the closest look.

## What changed in the app

`tools/integrate.py` lists every edit up to V0.9.2. Later edits are in the commit history. In plain terms:

| Change | Why |
|---|---|
| `inlineCoach()` shows a painted loop, chosen by sound | The assignment |
| R and blends show loops above the existing parent advice | R shows its two common shapes. "stop" shows S, then T |
| AH, EE and OO each have their own mouth | EE used the S mouth before |
| Mouth coach has its own button for AH, EE, OO and each blend | Only AH and "play" were reachable there |
| Saved data is checked entry by entry when the app opens | See "Storage protection" |
| Home screen uses the painted boy | It was a drawn face |
| Switching away from the app no longer clears a half-typed word | Bug in V0.9.1, confirmed by a test |
| Home title fits phones 320 to 375 px wide | It ran up to 30 px off the screen in V0.9.1 |
| Unused drawing code and old prototype styles removed | They were no longer used |

Not edited: recording, playback, rep counting, ratings, targets, daily planner, progress totals, import rules, sync lab, and the `mutter-v1` data format. Export has one addition: it warns if this version could not import the file again.

## Evidence that the workflow is unchanged

- The same 43-step visit was run in V0.9.1 and V0.9.2. Saved data, screen text and status messages were identical at every step.
- Cues, parent cues, example words and buttons were compared on all 145 sound and word cards. They match, except that R and Blends each gained one sentence for the parent.
- The daily planner picked the same cards in both versions for 200 random histories.

## Found in V0.9.1 and left alone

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

Every sound on its own card, seven screen widths and landscape, three recorded reps with playback, the 12-second limit, refused microphone and camera, mirror, sound check and targets, My Words with unsafe text, milestones, star bubbles, the star total, stickers, sounds on and off, backup and restore with bad files, sync lab, reduced motion, older, damaged and unreadable saved data, a full store, slow and failed downloads, and a check that nothing is sent anywhere. All data was synthetic. The microphone and camera were Chromium's built-in fakes.
