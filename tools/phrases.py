"""Checks the silly phrases by how they sound, not how they are spelled.

    python3 tools/phrases.py                       check the phrases in index.html
    python3 tools/phrases.py --words CMUDICT       rebuild tools/phrases-words.txt from a copy of cmudict.dict
    python3 tools/phrases.py --list                write docs/PHRASES.md, the list for people to review

Every phrase must
  * be 2 to 7 words and at most 45 characters (saved records allow 60);
  * hold its sound at least twice, with every one of them marked in [brackets] and nothing else marked;
  * not hold the sound a child is most likely to say instead (SWAPS below).
Pronunciations come from CMUdict (see tools/phrases-words.txt), first listed American pronunciation.
"""
import os
import re
import sys
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = os.path.join(ROOT, 'tools', 'phrases-words.txt')

# group in index.html -> (name, target sound or cluster)
SOUNDS = {
    'm': ('M', 'M'), 'p': ('P', 'P'), 'b': ('B', 'B'), 'n': ('N', 'N'), 't': ('T', 'T'), 'd': ('D', 'D'), 'k': ('K', 'K'), 'g': ('G', 'G'),
    'f': ('F', 'F'), 'h': ('H', 'HH'), 'w': ('W', 'W'), 'y': ('Y', 'Y'), 'ng': ('NG', 'NG'), 'l': ('L', 'L'), 's': ('S', 'S'), 'z': ('Z', 'Z'),
    'sh': ('SH', 'SH'), 'ch': ('CH', 'CH'), 'j': ('J', 'JH'), 'v': ('V', 'V'), 'r': ('R', 'R'), 'th': ('TH', 'TH'), 'dh': ('TH voiced', 'DH'),
    'zh': ('ZH', 'ZH'), 'play': ('PL', 'P L'), 'stop': ('ST', 'S T'), 'flag': ('FL', 'F L'), 'ah': ('AH', 'AA'), 'ee': ('EE', 'IY'), 'oo': ('OO', 'UW')}

# What a child is most likely to say instead. Fronting, stopping and gliding follow ASHA's list of common patterns (docs/SOURCES.md);
# the voice partner (p/b, s/z ...) and the look-alike pairs (th/f, s/th, s/sh, ch/sh, ng/n) are added so two close sounds never compete.
SWAPS = {
    'p': 'B', 'b': 'P', 't': 'K G D', 'd': 'G K T', 'k': 'T D G', 'g': 'D T K', 'f': 'P B TH V', 'v': 'B P F W', 's': 'T TH SH', 'z': 'D S',
    'sh': 'S T CH', 'ch': 'T SH', 'j': 'D CH', 'th': 'T D F S', 'dh': 'D V', 'zh': 'Z JH SH D', 'l': 'W Y R', 'r': 'W L', 'y': 'L', 'ng': 'N',
    'play': 'W', 'flag': 'W'}
VOWEL = re.compile(r'^[A-Z]{2}[012]$')


def groups(html):
    """the PHRASES table, exactly as the app holds it"""
    block = re.search(r'const PHRASES=\{(.*?)\n\};', html, re.S)[1]
    return {k: v.split('|') for k, v in re.findall(r"^(\w+):'((?:[^'\\]|\\.)*)'", block.replace("\\'", '’'), re.M)}


def dictionary():
    out = {}
    for line in Path(WORDS).read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.startswith('#'):
            w, *p = line.split()
            out[w] = p
    return out


def spoken(phrase):
    return re.findall(r"[a-z']+", phrase.replace('[', '').replace(']', '').replace('’', "'").lower())


def hits(phones, target):
    """how many times the target is heard. Not counted: the quick American flap in 'water', the vowel of 'car', and unstressed vowels"""
    t, n = target.split(), 0
    for i in range(len(phones)):
        bare = [re.sub(r'\d', '', x) for x in phones[i:i + len(t)]]
        if bare != t:
            continue
        before, after = phones[i - 1] if i else '', phones[i + len(t)] if i + len(t) < len(phones) else ''
        if t == ['T'] and (VOWEL.match(before) or before == 'R') and after.endswith('0'):
            continue
        if VOWEL.match(phones[i]) and (phones[i].endswith('0') or (t == ['AA'] and after == 'R')):
            continue
        n += 1
    return n


def check(html):
    data, words, bad, total = groups(html), dictionary(), [], 0
    if set(data) != set(SOUNDS):
        bad.append(f'groups differ: {sorted(set(data) ^ set(SOUNDS))}')
    seen = set()
    for k, phrases in data.items():
        target = SOUNDS[k][1]
        for p in phrases:
            total += 1
            plain, ws = p.replace('[', '').replace(']', ''), spoken(p)
            missing = [w for w in ws if w not in words]
            if missing:
                bad.append(f'{k}: "{plain}" not in the dictionary file: {missing}')
                continue
            heard, marked = sum(hits(words[w], target) for w in ws), p.count('[')
            swaps = [w for w in ws if {re.sub(r'\d', '', x) for x in words[w]} & set(SWAPS.get(k, '').split())]
            for wrong, why in ((heard < 2, f'sound heard only {heard}x'), (heard != marked, f'heard {heard}x but {marked} marked'),
                               (swaps, f'swap sound in {swaps}'), (len(plain) > 45, f'{len(plain)} characters'),
                               (not 2 <= len(ws) <= 7, f'{len(ws)} words'), (plain in seen, 'used twice'),
                               (not re.search(r'^[A-Z].*[.!?]$', plain), 'needs a capital and an end mark')):
                if wrong:
                    bad.append(f'{k}: "{plain}" {why}')
            # each mark must sit on a word that really holds the sound, as many times as it is heard there
            for shown, w in zip(re.findall(r"[A-Za-z'’\[\]]+", p), ws):
                if shown.count('[') != hits(words[w], target):
                    bad.append(f'{k}: "{plain}" marks in "{shown}" do not match {" ".join(words[w])}')
            seen.add(plain)
    return total, bad, data


def main():
    html = Path(ROOT, 'index.html').read_text(encoding='utf-8')
    if '--words' in sys.argv:
        src, need = {}, {w for ps in groups(html).values() for p in ps for w in spoken(p)}
        source = Path(sys.argv[sys.argv.index('--words') + 1])
        for line in source.read_text(encoding='utf-8').splitlines():
            w, *p = line.split('#')[0].split()
            src.setdefault(re.sub(r'\(\d+\)$', '', w), p)
        lost = sorted(need - set(src) - set(OWN))
        if lost:
            sys.exit(f'not in CMUdict, add to OWN: {lost}')
        terms = source.with_name('LICENSE').read_text(encoding='utf-8').strip().split('\n')
        Path(WORDS).write_text(HEADER + ''.join(f'# {x}'.rstrip() + '\n' for x in terms) + ''.join(f'{w} {" ".join(OWN.get(w) or src[w])}\n' for w in sorted(need)), encoding='utf-8')
        print(len(need), 'words written')
    total, bad, data = check(html)
    print('\n'.join(bad) or f'{total} phrases in {len(data)} groups: all good')
    if '--list' in sys.argv and not bad:
        Path(ROOT, 'docs', 'PHRASES.md').write_text(listing(data), encoding='utf-8')
    sys.exit(bool(bad))


OWN = {  # not in CMUdict
    'plonk': ['P', 'L', 'AA1', 'NG', 'K'], 'jiggles': ['JH', 'IH1', 'G', 'AH0', 'L', 'Z']}
HEADER = '''# The words used in the silly phrases, with their American pronunciation. Made by tools/phrases.py --words.
# Source: the CMU Pronouncing Dictionary, https://github.com/cmusphinx/cmudict. Its license:
#
'''


def listing(data):
    out = ['# Silly phrases\n', 'Every phrase in the app, for people to read through. **Bold** marks where the sound is. Made by `python3 tools/phrases.py --list`; '
           'edit the phrases in `index.html`, not here.\n']
    for k, phrases in data.items():
        out.append(f'\n**{SOUNDS[k][0]}**\n\n' + ''.join('- ' + p.replace('[', '**').replace(']', '**') + '\n' for p in phrases))
    return '\n'.join(out[:2]) + ''.join(out[2:])


if __name__ == '__main__':
    main()
