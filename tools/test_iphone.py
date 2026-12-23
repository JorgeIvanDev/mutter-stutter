#!/usr/bin/env python3
"""Opens the app in the real iPhone Safari, on a simulated iPhone, and checks what Chromium cannot.

usage, on a Mac with Xcode:  sudo safaridriver --enable;  python3 tools/test_iphone.py APP_DIR [SHOT_DIR]
Safari gives automated pages a pretend microphone and camera, so nothing real is recorded. Needs only Python itself.
A simulated iPhone runs Apple's own Safari, but it is not a phone: real microphone quality, loudness and touch still need a person."""
import base64
import functools
import http.server
import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

APP = Path(sys.argv[1]).resolve()
SHOTS = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
DRIVER = 'http://127.0.0.1:4455'
FAILED = []


class Files(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.webp': 'image/webp', '.webmanifest': 'application/manifest+json', '.js': 'text/javascript'}

    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def handle_error(self, *a):
        pass


def serve(port=0):
    s = Server(('127.0.0.1', port), functools.partial(Files, directory=str(APP)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def call(method, path, body=None, timeout=120):
    r = urllib.request.Request(DRIVER + path, method=method, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as f:
            return json.loads(f.read())['value']
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{method} {path}: {e.read().decode(errors="replace")[:600]}') from None


def simulator():
    """the newest iPhone this Mac can simulate, started and ready"""
    found = json.loads(subprocess.run(['xcrun', 'simctl', 'list', 'devices', 'available', '-j'], capture_output=True, text=True, check=True).stdout)['devices']
    phones = [(tuple(int(x) for x in k.split('iOS-')[1].split('-')), d) for k, v in found.items() if 'iOS-' in k for d in v if d['name'].startswith('iPhone')]
    newest = max(v for v, _ in phones)
    pick = sorted((d for v, d in phones if v == newest), key=lambda d: ('Pro' in d['name'], 'Max' in d['name'], 'Plus' in d['name'], d['name']))[0]
    print(f"{pick['name']}, iOS {'.'.join(map(str, newest))}")
    subprocess.run(['xcrun', 'simctl', 'boot', pick['udid']], capture_output=True)
    subprocess.run(['xcrun', 'simctl', 'bootstatus', pick['udid'], '-b'], capture_output=True, timeout=600)
    return pick['udid']


class Phone:
    def __init__(self, udid):
        self.driver = subprocess.Popen(['safaridriver', '-p', '4455'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        want = {'capabilities': {'alwaysMatch': {'browserName': 'Safari', 'platformName': 'iOS', 'safari:useSimulator': True, 'safari:deviceUDID': udid}}}
        for left in range(5, -1, -1):
            time.sleep(4)
            try:
                got = call('POST', '/session', want, 300)
                break
            except Exception as e:
                print('session not ready:', str(e)[:300])
                if not left:
                    raise
        self.id = got['sessionId']
        caps = got['capabilities']
        print('Safari', caps.get('browserVersion'), '· iOS', caps.get('safari:platformVersion'), caps.get('safari:platformBuildVersion'))

    def s(self, method, path, body=None):
        return call(method, f'/session/{self.id}{path}', body)

    def open(self, url):
        self.s('POST', '/url', {'url': url})
        self.js('window.__bad=[];addEventListener("error",e=>__bad.push(String(e.message)));addEventListener("unhandledrejection",e=>__bad.push("promise: "+(e.reason&&e.reason.message||e.reason)))')

    def js(self, code, *args):
        return self.s('POST', '/execute/sync', {'script': code, 'args': list(args)})

    def wait(self, code, seconds=15, what=''):
        end = time.time() + seconds
        while time.time() < end:
            if self.js('return !!(' + code + ')'):
                return
            time.sleep(.2)
        raise AssertionError(f'{what or code} did not happen in {seconds} s')

    def find(self, css):
        return next(iter(self.s('POST', '/element', {'using': 'css selector', 'value': css}).values()))

    def tap(self, css):
        self.s('POST', f'/element/{self.find(css)}/click', {})

    def picture(self, css):
        return base64.b64decode(self.s('GET', f'/element/{self.find(css)}/screenshot'))

    def shot(self, name):
        if SHOTS:
            SHOTS.mkdir(parents=True, exist_ok=True)
            (SHOTS / (name + '.png')).write_bytes(base64.b64decode(self.s('GET', '/screenshot')))


def check(name):
    def run(f):
        t = time.time()
        try:
            note, good = f(), True
        except Exception as e:
            note, good = f'{type(e).__name__}: {str(e)[:500]}', False
            FAILED.append(name)
        print(('PASS ' if good else 'FAIL ') + name + (f'  [{note}]' if note else '') + f'  {time.time() - t:.1f}s', flush=True)
    return run


def ok(c, m):
    if not c:
        raise AssertionError(m)


web = serve()
URL = f'http://127.0.0.1:{web.server_port}/'
p = Phone(simulator())
p.open(URL)
ALL = json.loads(p.js("return JSON.stringify(D.flatMap(d=>d.id==='vowels'||d.id==='blends'?d.syll.map(x=>[d.id,x]):[[d.id,d.syll[0]]]))"))


@check('Opens, and every screen fits the phone')
def _():
    wide = []
    for m in ('home', 'phrases', 'bank', 'checks', 'coach', 'results', 'history', 'keep'):
        p.js(f"nav('{m}')")
        if p.js('return document.documentElement.scrollWidth>innerWidth'):
            wide.append(m)
        if m in ('home', 'phrases', 'history', 'keep'):
            p.shot(m)
    ok(not wide, f'too wide: {wide}')
    ok(p.js("return document.querySelector('header small').textContent").startswith('AGES'), 'header')
    return p.js("return innerWidth+' x '+innerHeight+' points, '+navigator.userAgent.split(') ').pop()")


@check('Voices this iPhone offers to web pages')
def _():
    p.js('speechSynthesis.getVoices()')
    time.sleep(1.5)
    v = json.loads(p.js("return JSON.stringify(speechSynthesis.getVoices().filter(v=>/^en/i.test(v.lang)).map(v=>[v.name,v.lang,v.localService,v.default,v.voiceURI]))"))
    for x in v:
        print('     ', x)
    old = p.js("var v=speechSynthesis.getVoices().find(v=>v.localService&&/^en[-_]US/i.test(v.lang));return v?v.name+' '+v.voiceURI:'none'")
    new = p.js("return typeof bestVoice==='function'?((v=>v?v.name+' '+v.voiceURI:'none')(bestVoice(speechSynthesis.getVoices()))):'(no bestVoice in this version)'")
    return f'{len(v)} English voices; first one listed: {old}; the app uses: {new}'


@check('Every mouth animation moves in Safari')
def _():
    still, seen = [], 0
    for id_, x in ALL:
        p.js(f"explore('{id_}','{x}')")
        p.wait("[...document.querySelectorAll('#models img')].length&&[...document.querySelectorAll('#models img')].every(i=>i.complete&&i.naturalWidth)", 20, id_ + ' loading')
        for n in range(p.js("return document.querySelectorAll('#models img').length")):
            p.js(f"document.querySelectorAll('#models img').forEach((i,n)=>i.id='loop'+n);document.getElementById('loop{n}').scrollIntoView({{block:'center'}})")
            pics = set()
            for _ in range(6):
                pics.add(p.picture(f'#loop{n}'))
                if len(pics) > 1:
                    break
                time.sleep(.45)
            seen += 1
            if len(pics) < 2:
                still.append(f'{id_} {x} {n}')
    ok(not still, f'not moving: {still}')
    return f'{seen} loops seen moving'


@check('Record, listen back and move on, three times, with the pretend microphone')
def _():
    p.js("silly('sh','shah')")
    p.shot('phrase')
    kinds, sizes = set(), []
    for n in range(3):
        p.js("document.getElementById('record').scrollIntoView({block:'center'})")
        p.tap('#record')
        p.wait("document.getElementById('record').classList.contains('recording')", 15, f'recording {n + 1}')
        time.sleep(1.5)
        p.tap('#record')
        p.wait("!document.getElementById('play').disabled", 15, f'clip {n + 1}')
        kinds.add(p.js('return blob.type'))
        sizes.append(p.js('return blob.size'))
        p.tap('#play')
        p.wait("document.getElementById('audio').currentTime>0", 15, f'playback {n + 1}')
        p.shot(f'recorded-{n + 1}')
        p.tap('#advance .primary')
    p.wait("document.querySelectorAll('.rep.done').length===3", 5, 'three reps')
    ok(min(sizes) > 1000, f'clip sizes {sizes}')
    return f'{", ".join(kinds)}, {min(sizes)} to {max(sizes)} bytes; status: ' + p.js("return document.getElementById('status').textContent")


@check('Mirror shows the pretend camera and lets go of it')
def _():
    p.js("explore('m','ma')")
    p.tap('#mb')
    p.wait("document.getElementById('video').videoWidth>0", 15, 'camera picture')
    p.shot('mirror')
    p.js('window.__t=cam.getTracks()[0]')
    p.tap('#mb')
    p.wait("__t.readyState==='ended'", 5, 'camera off')


@check('Hear it really speaks')
def _():
    p.js("silly('sh','shah')")
    p.js("document.querySelector('[onclick=\"listen()\"]').id='hear'")
    p.tap('#hear')
    p.wait('speechSynthesis.speaking||speechSynthesis.pending', 5, 'speech')
    return p.js("return document.getElementById('status').textContent||'no message'")


@check('The screen stays on during practice')
def _():
    p.js("explore('m','ma')")
    p.wait("awake!==null", 3, 'lock asked for')
    got = p.s('POST', '/execute/async', {'script': "const done=arguments[0];Promise.resolve(awake).then(l=>done(l?(l.released?'released':'held'):'refused'))", 'args': []})
    p.js("nav('home')")
    ok(p.js('return awake===null'), 'still held on Home')
    ok(got == 'held', got)


@check('The finish: stars, the boy and one next step')
def _():
    p.js("silly('sh','')")
    for _ in range(3):
        p.js("for(let k=0;k<3;k++)advanceRep('manual');next('clear')")
    p.wait("document.querySelector('.cheer').complete&&document.querySelectorAll('.stars span').length===9", 10, 'nine stars')
    time.sleep(.8)
    p.shot('finish')
    p.js("nav('home')")
    ok('Keep his progress safe' in p.js("return document.getElementById('app').textContent"), 'the Home Screen advice shows on an iPhone')
    p.shot('home-advice')


@check('Progress is still there after closing and opening the page')
def _():
    before = p.js("return JSON.parse(localStorage.getItem('mutter-v1')).events.length")
    ok(before >= 3, f'{before} records')
    p.open(URL)
    ok(p.js("return JSON.parse(localStorage.getItem('mutter-v1')).events.length") == before, 'records changed')
    return f'{before} records'


@check('Opens and practices with the server switched off')
def _():
    p.wait("navigator.serviceWorker.controller", 15, 'offline helper in charge')
    p.js("explore('sh','shah')")
    p.wait("[...document.querySelectorAll('#models img')].every(i=>i.complete&&i.naturalWidth)", 20, 'SH')
    time.sleep(1.5)
    port = web.server_port
    web.shutdown()
    web.server_close()
    p.open(URL)
    ok('Train your' in p.js("return document.getElementById('app').textContent"), 'did not open')
    p.js("explore('sh','shah')")
    p.wait("[...document.querySelectorAll('#models img')].every(i=>i.complete&&i.naturalWidth)", 10, 'SH offline')
    p.js("advanceRep('manual')")
    p.shot('offline')
    globals()['web'] = serve(port)
    return 'the page, the SH animation and saving all worked'


@check('What this Safari supports')
def _():
    return p.js("return JSON.stringify({wakeLock:'wakeLock' in navigator,serviceWorker:'serviceWorker' in navigator,secure:isSecureContext,standalone:navigator.standalone,persist:!!(navigator.storage&&navigator.storage.persist),balance:CSS.supports('text-wrap','balance'),mp4:MediaRecorder.isTypeSupported('audio/mp4'),share:'share' in navigator})")


@check('No script errors along the way')
def _():
    bad = p.js('return __bad')
    ok(not bad, bad)


try:
    p.s('DELETE', '')
finally:
    p.driver.terminate()
print(f'\n{"FAILED: " + ", ".join(FAILED) if FAILED else "all passed"}')
sys.exit(bool(FAILED))
