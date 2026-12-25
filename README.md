# Mutter Stutter

Parent-guided speech practice for ages 4 to 5. One static page: no build step, no server, no accounts, no uploads.

| Path | What it is |
|---|---|
| `index.html` | The whole app (V0.12.0) |
| `sw.js`, `manifest.webmanifest`, `icons/` | Opening without a signal, and the Home Screen app |
| `mouth/v1/` | 27 looping mouth animations, a still for each, the home character, `manifest.json` |
| `fun/v1/` | The star and the bubble for the rewards |
| `docs/REVIEW.md` | What changed since V0.9.1, test results, known gaps |
| `docs/SOURCES.md` | Source for every mouth shape and for the phrase rules |
| `docs/PHRASES.md` | All 120 silly phrases, for people to read through |
| `tools/test_app.py` | End-to-end tests against the real app |
| `tools/test_iphone.py` | The same app in real iPhone Safari on a simulated iPhone. GitHub runs it on every change |
| `tools/phrases.py` | Checks every silly phrase by how it is pronounced |
| `tools/mouth/` | The art pipeline that makes `mouth/v1/` from the five artwork sheets |
| `tools/integrate.py` | A record: the exact edits that turned V0.9.1 into V0.9.2. Later changes are ordinary commits |

## Run it

    python3 -m http.server 8000      # then open http://localhost:8000

## Test it

Needs Python 3, Pillow, and Playwright with Chromium. The comparison tests need the V0.9.1 folder.

    git worktree add ../v0.9.1 01cedef
    python3 tools/test_app.py . ../v0.9.1

## Change a phrase

Edit `PHRASES` in `index.html`, with the target letters in [brackets], then check it and refresh the list:

    git clone --depth 1 https://github.com/cmusphinx/cmudict ../cmudict
    python3 tools/phrases.py --words ../cmudict/cmudict.dict --list

## Rebuild the art

Needs OpenCV, NumPy, SciPy and Pillow, plus the folder with `sheet-1.png` to `sheet-5.png` from the handoff package.

    cd tools/mouth
    python3 panels.py /path/to/artwork
    python3 render.py                # all sounds, about 6 minutes on 2 cores
    python3 hero.py /path/to/artwork/sheet-1.png out/hero.webp
    python3 fun.py ../../fun/v1      # the star and the bubble; needs no artwork

## Publishing rules

- This repository deploys to its own Vercel project, `mutter-stutter-preview`. Do not connect it to `mutter-stutter`, the live app.
- `ignoreCommand` in `vercel.json` makes Vercel skip production builds, so merging to `main` releases nothing. Remove that line when you want to release from Git.
- Files in `mouth/v1/` and `fun/v1/` are cached for a year, and `sw.js` keeps its own copy. Put changed art in `mouth/v2/` or `fun/v2/`.
- One preview link never changes and always shows the newest `main`. GitHub updates it after every merge (`latest.yml`): https://mutter-stutter-preview-git-latest-jorgeivandevs-projects.vercel.app
