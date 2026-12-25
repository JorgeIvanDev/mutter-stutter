#!/usr/bin/env python3
"""Opens the app in the real iPhone Safari, on a simulated iPhone, and checks what Chromium cannot.

usage, on a Mac with Xcode:  sudo safaridriver --enable;  python3 tools/test_iphone.py APP_DIR [SHOT_DIR]      (needs Pillow)
Part 1 opens a check page in Safari that runs the app in a frame and reports back to this script. Part 2 uses Apple's remote control for
Safari, which gives the page a pretend microphone and camera. If the remote control does not connect, part 2 is skipped and says so.
A simulated iPhone runs Apple's own Safari, but it is not a phone: real microphone quality, loudness and touch still need a person."""
import base64
import functools
import http.server
import io
import json
import queue
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageChops

APP = Path(sys.argv[1]).resolve()
SHOTS = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
DRIVER = 'http://127.0.0.1:4455'
FAILED = []


class Files(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.webp': 'image/webp', '.webmanifest': 'application/manifest+json', '.js': 'text/javascript'}

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path != '/__check':
            return super().do_GET()
        page = CHECK.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):                       # the check page reports here, and waits for the answer before it goes on
        REPORTS.put(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        GO_ON.get(timeout=600)               # a simulated iPhone on a busy Mac can take minutes over a few screenshots
        self.send_response(204)
        self.end_headers()


REPORTS, GO_ON = queue.Queue(), queue.Queue()
CHECK = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>body{margin:0}iframe{border:0;width:100vw;height:100vh;display:block}</style>
<iframe id=f src=./></iframe><script>
const wait=ms=>new Promise(r=>setTimeout(r,ms)),say=(what,data)=>fetch('/__report',{method:'POST',body:JSON.stringify({what,data})}),bad=[];
f.onload=async()=>{f.onload=null;const w=f.contentWindow,run=c=>w.eval(c);w.addEventListener('error',e=>bad.push(String(e.message)));w.addEventListener('unhandledrejection',e=>bad.push('promise: '+(e.reason&&e.reason.message||e.reason)));
try{
 await say('phone',{ua:navigator.userAgent,size:innerWidth+' x '+innerHeight,secure:isSecureContext,standalone:navigator.standalone,wakeLock:'wakeLock'in navigator,serviceWorker:'serviceWorker'in navigator,persist:!!(navigator.storage&&navigator.storage.persist),balance:CSS.supports('text-wrap','balance'),microphone:!!(navigator.mediaDevices&&navigator.mediaDevices.getUserMedia),mp4:!!self.MediaRecorder&&MediaRecorder.isTypeSupported('audio/mp4'),share:'share'in navigator});
 speechSynthesis.getVoices();await wait(2500);const v=[...w.speechSynthesis.getVoices()].filter(v=>/^en/i.test(v.lang)),old=v.find(v=>v.localService&&/^en[-_]US/i.test(v.lang)),best=run('bestVoice(speechSynthesis.getVoices())');
 await say('voices',{list:v.map(v=>[v.name,v.lang,v.localService,v.default,v.voiceURI]),old:old&&old.name+' '+old.voiceURI,best:best&&best.name+' '+best.voiceURI});
 const wide=[];for(const m of ['home','phrases','bank','checks','coach','results','history','keep','stickers']){run("nav('"+m+"')");await wait(60);if(w.document.documentElement.scrollWidth>w.innerWidth)wide.push(m)}await say('screens',{wide});
 run("silly('sh','')");await wait(300);const lock=await run("Promise.resolve(awake).then(l=>l?(l.released?'released':'held'):'refused')");run("nav('home')");await say('lock',{lock,after:run('awake===null')});
 const slow=[];for(const [id,p] of run("D.flatMap(d=>d.id==='vowels'||d.id==='blends'?d.syll.map(x=>[d.id,x]):[[d.id,d.syll[0]]])")){run("explore('"+id+"','"+p+"')");let t=0;while(t++<80&&![...w.document.querySelectorAll('#models img')].every(i=>i.complete&&i.naturalWidth))await wait(100);if(t>80)slow.push(id+' '+p)}await say('art',{slow});
 for(const id of ['f','l','th','r']){run("explore('"+id+"',D.find(d=>d.id==='"+id+"').syll[0])");w.scrollTo(0,0);await wait(600);const r=w.document.querySelector('.loop-coach').getBoundingClientRect();await say('moving',{id,box:[r.left/innerWidth,r.top,r.right/innerWidth,r.bottom],w:innerWidth})}
 run("silly('sh','');for(let c=0;c<3;c++){for(let k=0;k<3;k++)advanceRep('manual');next('clear')}");w.scrollTo(0,0);await wait(900);await say('finish',{stars:w.document.querySelectorAll('.stars span').length});
 run("explore('f','fa')");w.scrollTo(0,120);run("advanceRep('manual')");await wait(1500);
 const star=()=>[...w.document.querySelectorAll('.bubble:not(.gone)')].find(e=>e.what==='star'),spot=()=>{const e=star(),r=e.getBoundingClientRect(),t=w.document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return {box:[r.left,r.top,r.right,r.bottom],hit:!!t&&t.closest('.bubble')===e}},sum=()=>w.document.querySelector('.purse').textContent;
 const first=spot();await wait(500);const still=w.document.getAnimations();still.forEach(m=>m.pause());const then=spot(),a=new w.Audio(URL.createObjectURL(run('sound(TUNES.try3)')));a.muted=true;const plays=await Promise.race([a.play().then(()=>wait(400)).then(()=>a.currentTime>0?'plays':'does not move'),wait(5000).then(()=>'no answer')]).catch(e=>e.name);
 await say('bubbles',{first,then,w:innerWidth,count:w.document.querySelectorAll('.bubble').length,sum:sum(),plays});still.forEach(m=>m.play());star().dispatchEvent(new w.PointerEvent('pointerdown',{bubbles:true,pointerType:'touch'}));await wait(1600);await say('popped',{sum:sum(),stars:run('stars()'),left:!!star()});
 run("nav('home')");await say('advice',{shown:w.document.getElementById('app').textContent.includes('Keep his progress safe')});
 const reg=await Promise.race([navigator.serviceWorker?navigator.serviceWorker.ready:null,wait(8000)]);await say('offline-ready',{ready:!!reg,records:run('s.events.length')});
 f.src='./?again';await new Promise(r=>f.onload=r);await wait(500);const w2=f.contentWindow;await say('offline',{opens:w2.document.getElementById('app')?w2.document.getElementById('app').textContent.includes('Train your'):false,records:w2.eval('s.events.length')});
}catch(e){bad.push('check page: '+e.message)}
await say('errors',bad);document.body.innerHTML='done'}
</script>"""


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


def picture(udid):
    """the whole screen, as the phone shows it"""
    out = SHOTS / 'last.png' if SHOTS else Path('/tmp/last.png')
    subprocess.run(['xcrun', 'simctl', 'io', udid, 'screenshot', str(out)], capture_output=True, check=True)
    return Image.open(io.BytesIO(out.read_bytes())).convert('RGB')


def heard(what, seconds=90):
    """the check page's next report; it waits until answer() is called"""
    got = REPORTS.get(timeout=seconds)
    if got['what'] != what:
        GO_ON.put(1)
        raise AssertionError(f"expected {what}, got {str(got)[:400]}")
    return got['data']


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
        for left in range(40, -1, -1):
            try:
                call('GET', '/status', timeout=5)
                break
            except Exception:
                time.sleep(2)
        for left in range(3, -1, -1):
            try:
                got = call('POST', '/session', want, 200)
                break
            except Exception as e:
                print('  remote control not ready:', str(e)[:260], flush=True)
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
if SHOTS:
    SHOTS.mkdir(parents=True, exist_ok=True)
udid = simulator()
tools = subprocess.run(['xcode-select', '-p'], capture_output=True, text=True).stdout.strip()
sim = tools + '/Applications/Simulator.app'                                      # with several Xcodes installed, the Mac has to be told which one
subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister', '-f', sim], capture_output=True)
print('Simulator:', subprocess.run(['open', sim, '--args', '-CurrentDeviceUDID', udid], capture_output=True, text=True).stderr.strip() or 'open')
subprocess.run(['xcrun', 'simctl', 'openurl', udid, URL + '__check'], check=True, capture_output=True)


@check('Opens in iPhone Safari')
def _():
    try:
        d = heard('phone', 600)
    except queue.Empty:
        picture(udid).save(SHOTS / 'stuck.png') if SHOTS else None
        print('FAIL Opens in iPhone Safari: nothing came back in ten minutes')
        sys.exit(1)
    GO_ON.put(1)
    print('     ', json.dumps(d))
    return d['size'] + ' points'


@check('Hear it uses a natural voice on this iPhone')
def _():
    d = heard('voices')
    GO_ON.put(1)
    for x in d['list']:
        print('     ', x)
    note = f"{len(d['list'])} English voices; before this version: {d['old']}; now: {d['best']}"
    ok(d['list'], 'this simulator offers no voices: ' + note)
    ok('eloquence' not in (d['best'] or '') and 'speech.synthesis.voice' not in (d['best'] or ''), note)
    return note


@check('Every screen fits')
def _():
    d = heard('screens')
    GO_ON.put(1)
    ok(not d['wide'], d['wide'])


@check('Asking for the screen to stay on is harmless without a tap')
def _():
    d = heard('lock')
    GO_ON.put(1)
    ok(d['after'], d)
    return 'Safari said: ' + d['lock'] + '. It wants a tap first, which part 2 gives it'


@check('Every mouth picture loads')
def _():
    d = heard('art', 240)
    GO_ON.put(1)
    ok(not d['slow'], d['slow'])


@check('Mouths move on the phone screen (F, L, TH, R)')
def _():
    still = []
    for _ in range(4):
        d = heard('moving', 240)
        first = picture(udid)
        first.save(SHOTS / f"mouth-{d['id']}.png") if SHOTS else None
        W, scale = first.width, first.width / d['w']
        top = int(60 * scale)                                                       # below the clock, which also changes
        area = (int(d['box'][0] * W), top + int(d['box'][1] * scale), int(d['box'][2] * W), int((d['box'][3] + 60) * scale))
        moved = 0
        for n in range(12):                                                         # loops rest between movements, so a few pictures can all catch a rest
            time.sleep(.6 + .37 * n)
            moved = max(moved, max(c[1] for c in ImageChops.difference(first.crop(area), picture(udid).crop(area)).getextrema()))
            if moved >= 40:
                break
        GO_ON.put(1)
        if moved < 40:
            still.append((d['id'], moved))
    ok(not still, f'not moving: {still}')


@check('The finish shows nine stars')
def _():
    d = heard('finish')
    picture(udid).save(SHOTS / 'finish.png') if SHOTS else None
    GO_ON.put(1)
    ok(d['stars'] == 9, d)


@check('Star bubbles rise, can be touched where he sees them, and the star reaches his total')
def _():
    d = heard('bubbles')
    im = picture(udid)
    im.save(SHOTS / 'bubbles.png') if SHOTS else None
    GO_ON.put(1)
    p = heard('popped')
    GO_ON.put(1)
    scale, box = im.width / d['w'], d['then']['box']
    seen = im.crop((int(box[0] * scale), int(box[1] * scale), int(box[2] * scale), int((box[3] + 120) * scale)))      # Safari's own bars push the page down a little
    gold = sum(n for n, (r, g, b) in seen.getcolors(1 << 24) if r > 235 and 160 < g < 235 and b < 90) / scale ** 2
    ok(d['first']['hit'] and d['then']['hit'] and box[1] < d['first']['box'][1] - 10, d)
    ok(gold > 250, f'only {gold:.0f} square points of gold where the star should be')
    ok(d['count'] == 5 and d['sum'] == '9' and p == {'sum': '10', 'stars': 10, 'left': False}, (d, p))
    ok(d['plays'] == 'plays', 'chime: ' + str(d['plays']))
    return f"{gold:.0f} square points of gold; total 9 to 10; chime {d['plays']} (tested silent: this check cannot tap)"


@check('An iPhone parent sees how to keep his progress safe')
def _():
    d = heard('advice')
    picture(udid).save(SHOTS / 'home.png') if SHOTS else None
    GO_ON.put(1)
    ok(d['shown'], d)


@check('Opens with the server switched off, with his progress')
def _():
    d = heard('offline-ready')
    ok(d['ready'], 'the offline helper never started')
    app, globals()['APP'] = APP, Path('/nowhere')                                   # the app's files are gone, only the reports still work
    old = Files.do_GET
    Files.do_GET = lambda self: self.send_error(503)
    GO_ON.put(1)
    try:
        got = heard('offline')
    finally:
        Files.do_GET, globals()['APP'] = old, app
        GO_ON.put(1)
    ok(got['opens'] and got['records'] == d['records'] >= 10, got)


@check('No script errors')
def _():
    d = heard('errors')
    GO_ON.put(1)
    ok(not d, d)


try:
    p = Phone(udid)
except Exception as e:
    print('\nSKIPPED: recording and camera. The remote control for Safari did not connect here.', str(e)[:200])
    print(f'\n{"FAILED: " + ", ".join(FAILED) if FAILED else "part 1 all passed"}')
    sys.exit(bool(FAILED))
p.open(URL)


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


@check('The screen stays on during practice, and only then')
def _():
    p.js("nav('phrases')")
    p.tap('.grid button')
    p.wait('awake!==null', 5, 'lock asked for')
    got = p.s('POST', '/execute/async', {'script': "const done=arguments[0];Promise.resolve(awake).then(l=>done(l?(l.released?'released':'held'):'refused'))", 'args': []})
    p.js("nav('home')")
    ok(got == 'held' and p.js('return awake===null'), got)
    return got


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


@check('Progress is still there after closing and opening the page')
def _():
    before = p.js("return JSON.parse(localStorage.getItem('mutter-v1')).events.length")
    ok(before >= 3, f'{before} records')
    p.open(URL)
    ok(p.js("return JSON.parse(localStorage.getItem('mutter-v1')).events.length") == before, 'records changed')
    return f'{before} records'


@check('No script errors while recording')
def _():
    bad = p.js('return __bad')
    ok(not bad, bad)


try:
    p.s('DELETE', '')
finally:
    p.driver.terminate()
print(f'\n{"FAILED: " + ", ".join(FAILED) if FAILED else "all passed"}')
sys.exit(bool(FAILED))
