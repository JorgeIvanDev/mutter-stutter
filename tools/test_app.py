#!/usr/bin/env python3
"""End-to-end tests for Mutter Stutter V0.9.2, run in real Chromium against the real app (not a fixture).

usage: test_app.py APP_DIR BASELINE_DIR [SHOT_DIR]
Synthetic data and Chromium's fake microphone/camera only. Exits non-zero if anything fails."""
import functools,hashlib,http.server,io,json,os,re,sys,tempfile,threading,time,traceback
from pathlib import Path
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright
APP,BASE=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(); SHOTS=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None
if SHOTS: SHOTS.mkdir(parents=True,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.webp':'image/webp'}
    def log_message(s,*a): pass
class S(http.server.ThreadingHTTPServer):
    def handle_error(s,*a): pass                 # a page was closed while a picture was still downloading
def serve(d):
    s=S(('127.0.0.1',0),functools.partial(Q,directory=str(d))); threading.Thread(target=s.serve_forever,daemon=True).start(); return f'http://127.0.0.1:{s.server_port}/'
NEW,OLD=serve(APP),serve(BASE)
SINGLE='m p b n t d k g f h w y ng l s z sh ch j v r th dh zh'.split()
EXPECT={i:[(None,[i])] for i in SINGLE}|{'vowels':[('ah',['ah']),('ee',['ee']),('oo',['oo'])],'blends':[('play',['p','l']),('stop',['s','t']),('flag',['f','l'])]}
VOICE='''(()=>{window.__spoken=[];const v={localService:true,lang:'en-US',name:'Test voice'};
class U{constructor(t){this.text=t}};window.SpeechSynthesisUtterance=U;
Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[v],speak:u=>window.__spoken.push(u.text),cancel(){}},configurable:true})})()'''
DENY="navigator.mediaDevices.getUserMedia=()=>Promise.reject(new DOMException('no','NotAllowedError'))"
res=[]; T=[]
def test(name):
    def d(f): T.append((name,f)); return f
    return d
class Ctx:
    """fresh browser profile; collects console errors and every request"""
    def __init__(s,b,url=NEW,w=390,h=844,init=(),store=None,**k):
        s.c=b.new_context(viewport={'width':w,'height':h},accept_downloads=True,permissions=['microphone','camera'],**k); s.p=s.c.new_page(); s.err=[]; s.req=[]
        s.p.on('pageerror',lambda e:s.err.append(str(e))); s.p.on('console',lambda m:s.err.append(m.text) if m.type=='error' else None); s.p.on('request',lambda r:s.req.append((r.method,r.url)))
        for i in init: s.p.add_init_script(i)
        if store is not None: s.p.add_init_script("if(!sessionStorage.seeded){sessionStorage.seeded=1;localStorage.setItem('mutter-v1',%s)}"%json.dumps(store if isinstance(store,str) else json.dumps(store)))
        s.url=url; s.p.goto(url)
    def __enter__(s): return s
    def __exit__(s,*a): s.c.close()
    def btn(s,t,**k): s.p.get_by_role('button',name=t,**k).first.click()
    def data(s): return json.loads(s.p.evaluate("localStorage.getItem('mutter-v1')"))
    def loops(s): return s.p.evaluate("[...document.querySelectorAll('#models img')].map(i=>i.currentSrc.split('/').pop())")
    def ready(s): s.p.wait_for_function("[...document.querySelectorAll('#models img')].every(i=>i.complete&&i.naturalWidth>0)",timeout=15000)
    def rec(s,ms=500):
        s.p.click('#record'); s.p.wait_for_function("document.getElementById('record').classList.contains('recording')"); s.p.wait_for_timeout(ms); s.p.click('#record'); s.p.wait_for_function("!document.getElementById('play').disabled")
    def open(s,id_): s.p.evaluate("nav('coach')"); s.p.locator('.grid button').nth(list(EXPECT_ORDER).index(id_)).click()
def eq(a,b,m=''):
    if a!=b: raise AssertionError(f'{m}: {str(a)[:300]!r} != {str(b)[:300]!r}')
def ok(c,m):
    if not c: raise AssertionError(m)
EXPECT_ORDER=re.findall(r"^\['([a-z]+)','",(APP/'index.html').read_text(),re.M)

@test('Files: 27 loops really move, loop forever, match the manifest; stills are single images')
def _(b):
    m=json.loads((APP/'mouth/v1/manifest.json').read_text()); eq(len(m['files']),27,'count'); eq(set(EXPECT_ORDER),set(EXPECT),'sound list')
    for r in m['files']:
        a=(APP/'mouth/v1'/r['file']).read_bytes(); eq(hashlib.sha256(a).hexdigest(),r['sha256'],r['id']); im=Image.open(io.BytesIO(a)); ok(im.n_frames>=20 and im.info.get('loop')==0,f"{r['id']} frames/loop"); eq(im.size,tuple(m['size']),r['id'])
        fr=[]
        for k in range(im.n_frames): im.seek(k); fr.append(im.convert('RGB').resize((203,97)))
        ok(max(max(x[1] for x in ImageChops.difference(fr[0],f).getextrema()) for f in fr)>40,f"{r['id']} does not move"); ok(Image.open(APP/'mouth/v1'/r['still']).n_frames==1,'still')
    ids=[r['id'] for r in m['files']]; eq(len({r['sha256'] for r in m['files']}),27,'every loop is its own file'); return f"{sum(r['bytes'] for r in m['files'])/1e6:.1f} MB in all, {max(r['bytes'] for r in m['files'])//1024} KB largest"

@test('Every sound opens its own moving loop on the practice card: no drawings, no animation controls')
def _(b):
    n=0
    with Ctx(b) as x:
        for id_,cards in EXPECT.items():
            x.open(id_); eq(x.p.evaluate('q.length'),len(cards),id_+' cards')
            for k,(prompt,ids) in enumerate(cards):
                x.ready(); eq(x.loops(),[f'mouth-{i}.webp' for i in ids],id_)
                if prompt: eq(x.p.inner_text('.word'),prompt,id_)
                eq(x.p.locator('svg').count(),0,id_+' svg'); eq(x.p.locator('#models button').count(),x.p.locator('#models .example-audio').count(),id_+' extra buttons'); eq(x.p.locator('#models video,#models dialog,#models input').count(),0,id_)
                for j in range(len(ids)):
                    im=x.p.locator('#models img').nth(j); im.scroll_into_view_if_needed(); a=[]
                    for _ in range(5): a.append(Image.open(io.BytesIO(im.screenshot())).convert('RGB')); x.p.wait_for_timeout(330)
                    ok(max(max(c[1] for c in ImageChops.difference(a[0],f).getextrema()) for f in a[1:])>40,f'{id_} {ids[j]} is not moving on screen'); n+=1
                ok(all(len(t)>20 for t in x.p.evaluate("[...document.querySelectorAll('#models img')].map(i=>i.alt)")),'alt text')
                if k<len(cards)-1: x.p.evaluate("next('skip')")
        eq(x.err,[],'console'); return f'{n} loops seen moving'

@test('Layout: every sound fits at 320, 360, 375, 390, 430, 768, 1280 wide and phone landscape')
def _(b):
    n=0
    for w,h in((320,568),(360,740),(375,667),(390,844),(430,932),(768,1024),(1280,800),(844,390)):
        with Ctx(b,w=w,h=h) as x:
            for id_ in EXPECT:
                x.open(id_); r=x.p.evaluate("({o:document.documentElement.scrollWidth-innerWidth,b:[...document.querySelectorAll('#models img')].map(i=>{const r=i.getBoundingClientRect(),c=i.closest('.panel').getBoundingClientRect();return [r.left-c.left,c.right-r.right,r.width/r.height]})})")
                ok(r['o']<=0,f'{id_} overflows at {w}'); ok(all(q[0]>=0 and q[1]>=0 and abs(q[2]-812/386)<.03 for q in r['b']),f'{id_} box at {w}: {r}'); n+=1
            for m in('home','coach','bank','checks','results','history'): x.p.evaluate(f"nav('{m}')"); ok(x.p.evaluate('document.documentElement.scrollWidth-innerWidth')<=0,f'{m} overflows at {w}')
            x.p.evaluate("nav('home')"); ok(x.p.evaluate("(()=>{const r=document.createRange();r.selectNodeContents(document.querySelector('h1'));return document.querySelector('.panel').getBoundingClientRect().right-r.getBoundingClientRect().right})()")>=8,f'home title leaves its card at {w}')
    return f'{n} sound/size combinations'

def session(x):
    """one long scripted visit; returns what the app stored and showed after every step"""
    out=[]
    def snap(t): out.append((t,x.data(),x.p.evaluate("(()=>{const a=document.getElementById('app').cloneNode(true);a.querySelectorAll('#models,.intro svg,.intro img').forEach(e=>e.remove());return a.textContent})()"),x.p.inner_text('#status')))
    snap('home'); x.btn('Personalized daily training')
    for k,(kinds,rate) in enumerate([(('rec','man','skip'),'Clear'),(('man','man','man'),'Almost'),(('rec','rec','rec'),'Needs help'),(('skip','skip','skip'),'Continue without rating')]):
        snap(f'card {k}')
        for r in kinds:
            if r=='rec': x.rec(250); x.p.locator('#advance .primary').click()
            else: x.btn('Said it without recording' if r=='man' else 'Skip rep')
            snap(f'card {k} {r}')
        x.btn(rate,exact=True); snap(f'rated {k}')
    x.btn('Review sounds'); snap('results'); x.p.locator('.grid button').nth(8).click(); snap('target F'); x.btn('Home'); x.btn('My Words')
    x.p.fill('#word','Zebra  '); x.p.fill('#heard','debra'); x.p.select_option('#sound','z'); x.btn('Add word'); snap('word added'); x.btn('Home'); x.btn('Sound check'); x.btn('4 · L, S, Z')
    for r in('Clear','Clear','Clear','Needs help','Almost','Clear','Clear','Clear','Almost'): x.btn('Said it without recording'); x.btn(r,exact=True); snap('check '+r)
    x.btn('Home'); x.btn('Progress'); snap('progress'); x.btn('Recheck focus sounds'); snap('weekly'); x.btn('End for today'); snap('done'); x.btn('Home'); x.btn('Mouth coach')
    for t in('M','TH','R'): x.btn(t,exact=True); snap('coach '+t); x.btn('Said it without recording'); x.btn('End for today'); snap('coach done'); x.btn('Home'); x.btn('Mouth coach')
    x.p.reload(); snap('after reload'); return out
@test('Side by side with your V0.9.1: same screens, same saved data at every step')
def _(b):
    r=[]
    for u in(OLD,NEW):
        with Ctx(b,u,init=[VOICE]) as x: x.p.clock.set_fixed_time('2026-12-23T10:00:00'); x.p.reload(); r.append(session(x))
    eq(len(r[0]),len(r[1]),'steps')
    for o,n in zip(*r): eq(n[0],o[0],'step'); eq(n[1],o[1],'saved data at '+o[0]); eq(n[2],o[2],'screen text at '+o[0]); eq(n[3],o[3],'status at '+o[0])
    return f'{len(r[0])} steps identical'

@test('Side by side with V0.9.1: the adaptive workout picks the same cards for 200 random histories')
def _(b):
    js='''()=>{let r=7;const rnd=()=>(r=(r*16807)%2147483647)/2147483647,pick=a=>a[Math.floor(rnd()*a.length)],now=1798000000000,out=[];
    for(let k=0;k<200;k++){const ids=D.map(d=>d.id);s={ratings:{},targets:ids.filter(()=>rnd()<.2),history:[],age:'4',bank:Array.from({length:Math.floor(rnd()*5)},(_,j)=>({word:'w'+j,heard:'',sound:pick(ids),rating:pick(['clear','almost','help',undefined]),last:rnd()<.5?now-rnd()*2e9:undefined})),events:Array.from({length:Math.floor(rnd()*40)},()=>{const d=pick(D),t=pick(['rep','check','rating']);return {type:t,id:d.id,word:pick([...d.words,...d.syll]),value:t==='rep'?'manual':pick(['clear','almost','help']),at:now-rnd()*3e9}})};
    if(rnd()<.4)s.ratings[pick(ids)]={label:pick(['Needs help','Almost','Clear']),observations:[]};out.push(planWorkout(now).map(v=>[v.id,v.prompt,v.models.map(m=>[m.id,m.place,m.kid])]))}return JSON.stringify(out)}'''
    r=[]
    for u in(OLD,NEW):
        with Ctx(b,u) as x: r.append(x.p.evaluate(js))
    eq(r[1],r[0],'plans'); ok(len(json.loads(r[0]))==200,'n')

@test('Side by side with V0.9.1: cue, parent cue, example word and every button read the same for all sounds')
def _(b):
    js="""()=>D.flatMap(d=>[...new Set([...d.syll,...d.words])].map(p=>{go('practice',[item(d,p)]);const t=q=>[...document.querySelectorAll(q)].map(e=>e.textContent);return [d.id,p,t('#models .cue'),t('#models details'),t('#models>p:not(.cue)'),t('#app button')]}))"""
    r=[]
    for u in(OLD,NEW):
        with Ctx(b,u) as x: r.append(x.p.evaluate(js))
    eq(len(r[0]),len(r[1]),'cards'); added=set()
    for o,n in zip(*r):
        eq(n[:4]+n[5:],o[:4]+o[5:],o[0]+' '+o[1]); eq(len(n[4]),len(o[4]),o[0])
        for x,y in zip(o[4],n[4]): ok(y.startswith(x),f'{o[0]}: {y}'); added|={o[0]} if y!=x else set()
    eq(added,{'r','blends'},'sounds with an extra parent note'); return f'{len(r[0])} cards; only R and Blends gained a sentence'

@test('Three recorded reps: record, play back, advance; the loop keeps running and is never restarted')
def _(b):
    with Ctx(b,init=[VOICE]) as x:
        x.open('f'); x.ready(); x.p.evaluate("document.querySelector('#models img').dataset.mark='same'")
        for k in range(3):
            ok(x.p.locator('#advance .primary').is_disabled(),'cannot advance before recording'); x.rec(700); ok(x.p.evaluate('blob.size')>500,'recording is empty'); x.p.click('#play'); x.p.wait_for_function("document.getElementById('audio').currentTime>.15",timeout=8000)
            eq(x.p.locator('#models img').get_attribute('data-mark'),'same','loop element after playback'); x.p.locator('#advance .primary').click(); eq(x.p.locator('.rep.done').count(),k+1,'reps done')
        eq(x.p.locator('#models img').get_attribute('data-mark'),'same','loop element after 3 reps'); ok(x.p.locator('#record').is_disabled(),'record closes after 3'); eq([e['value'] for e in x.data()['events']],['recorded']*3,'events'); x.btn('Hear it'); x.p.locator('.example-audio').click(); eq(x.p.evaluate('__spoken'),['fa','fish'],'speech'); eq(x.err,[],'console')

@test('Recording stops by itself at 12 seconds')
def _(b):
    with Ctx(b) as x:
        x.open('s'); x.p.click('#record'); x.p.wait_for_function("document.getElementById('record').classList.contains('recording')"); t=time.time(); x.p.wait_for_function("!document.getElementById('play').disabled",timeout=15000); d=time.time()-t; ok(11.3<d<13.5,f'{d:.1f}s'); eq(x.p.inner_text('#status'),'Recording ready. Listen, or continue.','status'); return f'{d:.1f} s'

@test('Microphone or camera refused: clear message, practice still works')
def _(b):
    with Ctx(b,init=[DENY]) as x:
        x.open('th'); x.p.click('#record'); x.p.wait_for_function("document.getElementById('status').textContent.includes('Allow microphone')"); x.p.click('#mb'); x.p.wait_for_function("document.getElementById('status').textContent.includes('Allow camera')")
        for _ in range(3): x.btn('Said it without recording')
        x.btn('Clear',exact=True); ok('Nice work' in x.p.inner_text('#app'),'finish'); eq(x.err,[],'console')

@test('Mirror: opens beside the loop, is flipped like a mirror, closes, and releases the camera')
def _(b):
    with Ctx(b) as x:
        x.open('l'); x.p.click('#mb'); x.p.wait_for_function("document.getElementById('video').videoWidth>0&&document.getElementById('video').currentTime>0"); ok('matrix(-1' in x.p.evaluate("getComputedStyle(document.getElementById('video')).transform"),'flip'); eq(x.loops(),['mouth-l.webp'],'loop stays')
        x.p.evaluate("window.__t=document.getElementById('video').srcObject.getTracks()[0]"); x.p.click('#mb'); eq(x.p.evaluate('__t.readyState'),'ended','released'); ok(not x.p.is_visible('#camera'),'hidden'); x.p.click('#mb'); x.p.wait_for_function("document.getElementById('video').videoWidth>0"); x.p.evaluate("window.__t=document.getElementById('video').srcObject.getTracks()[0]"); x.btn('Home'); eq(x.p.evaluate('__t.readyState'),'ended','released on leaving')

@test('Sound check and results: ratings set and clear training targets')
def _(b):
    with Ctx(b) as x:
        x.btn('Sound check'); x.btn('Optional later sounds')
        for r in('Needs help','Almost','Clear'): eq(x.p.locator('.rep').count(),1,'one rep in a check'); x.btn('Said it without recording'); x.btn(r,exact=True)
        d=x.data(); eq(d['ratings']['r']['label'],'Needs help','label'); ok('r' in d['targets'],'target'); x.p.evaluate("check('r')")
        for _ in range(3): x.btn('Said it without recording'); x.btn('Clear',exact=True)
        ok('r' not in x.data()['targets'],'cleared target'); x.btn('Review sounds'); ok('Clear' in x.p.locator('.grid button').nth(EXPECT_ORDER.index('r')).inner_text(),'results')

@test('My Words: add, duplicate, unsafe text, two-sound word switches loops, unknown sound has no broken picture, remove')
def _(b):
    with Ctx(b) as x:
        x.p.on('dialog',lambda d:d.accept()); x.btn('My Words')
        def add(w,snd=''): x.p.fill('#word',w); x.p.select_option('#sound',snd); x.btn('Add word')
        add('<img src=x onerror=alert(1)>','s'); add('laugh'); eq(x.p.inner_text('#status'),'Already in word bank.','dup'); add('mystery'); add('green','blends'); add('open','vowels'); eq(x.p.locator('#app img').count(),0,'escaped')
        x.p.evaluate('go("practice",[custom(s.bank.find(b=>b.word==="laughing"))])'); x.ready(); eq(x.loops(),['mouth-l.webp'],'first'); x.p.locator('.soundtabs button').nth(1).click(); x.ready(); eq(x.loops(),['mouth-f.webp'],'second'); x.p.locator('.soundtabs button').nth(2).click(); x.ready(); eq(x.loops(),['mouth-ng.webp'],'third')
        for w,t in(('mystery','Watch and copy your parent.'),('green','Say both sounds.'),('open','Open, smile, or round.')): x.p.evaluate(f'go("practice",[custom(s.bank.find(b=>b.word==="{w}"))])'); eq(x.loops(),[],w); ok(t in x.p.inner_text('#models'),w)
        x.btn('Home'); x.btn('My Words'); n=len(x.data()['bank']); x.p.get_by_role('button',name='Remove').first.click(); eq(len(x.data()['bank']),n-1,'removed'); eq(x.err,[],'console')

@test('Progress: reps, streak and effort milestones add up')
def _(b):
    now=int(time.time()*1000); ev=[{'type':'rep','id':'m','word':'ma','value':'manual','at':now-86400000*k-j} for k in range(3) for j in range(5)]
    with Ctx(b,store={'events':ev,'history':[],'targets':['m'],'ratings':{},'bank':[],'age':'4'}) as x: x.btn('Progress'); t=x.p.inner_text('#app'); ok(re.search(r'3\s+day streak',t) and re.search(r'15\s+completed reps',t),'totals'); eq(t.count('★'),3,'milestones')

@test('Backup: export, then import on a second phone gives the same data; bad files change nothing')
def _(b):
    with tempfile.TemporaryDirectory() as td,Ctx(b) as x,Ctx(b) as y:
        x.open('f'); [x.btn('Said it without recording') for _ in range(3)]; x.btn('Almost',exact=True); x.btn('Home'); x.btn('Progress')
        with x.p.expect_download() as d: x.btn('Export progress file')
        f=Path(td)/'b.json'; d.value.save_as(f); y.p.on('dialog',lambda q:q.accept()); y.btn('Progress'); y.p.set_input_files('#backupFile',f); y.p.wait_for_function("document.getElementById('status').textContent==='Progress restored.'"); eq(y.data()['events'],x.data()['events'],'events'); eq(y.data()['bank'],x.data()['bank'],'bank'); before=y.data()
        good=json.loads(f.read_text())
        for t in('not json',json.dumps({**good,'version':2}),*[json.dumps({**good,'data':{**good['data'],**bad}}) for bad in({'targets':['nope']},{'targets':None},{'ratings':None},{'history':None},{'bank':[None]},{'events':[None]})],'x'*(5*1024*1024+1)):
            y.p.evaluate("msg()"); f.write_text(t); y.p.set_input_files('#backupFile',f); y.p.wait_for_function("document.getElementById('status').textContent.length>5"); eq(y.data(),before,'unchanged')

@test('Family sync lab stays pretend: demo rows only, real progress never touched')
def _(b):
    with Ctx(b) as x: x.btn('Progress'); d=x.data(); x.btn('Open synthetic sync demo'); x.btn('Demo parent A'); x.btn('Add 3 demo reps'); ok('Demo fox: 3 reps' in x.p.inner_text('#syncLab'),'row'); x.btn('Demo parent B'); ok('Demo fox: 0 reps' in x.p.inner_text('#syncLab'),'separate accounts'); eq(x.data(),d,'data')

@test('Reduced motion: the phone setting shows a still picture instead of the loop')
def _(b):
    with Ctx(b,reduced_motion='reduce') as x:
        for i in('f','th','r'): x.open(i); x.ready(); eq(x.loops(),[f'mouth-{i}-still.webp'],i); im=x.p.locator('#models img'); a=im.screenshot(); x.p.wait_for_timeout(1200); eq(hashlib.md5(im.screenshot()).digest(),hashlib.md5(a).digest(),'still')

@test('Fixed: leaving the app no longer wipes a half-typed word; a recording still stops safely')
def _(b):
    hide="Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));Object.defineProperty(document,'hidden',{value:false,configurable:true})"
    with Ctx(b,OLD) as o: o.btn('My Words'); o.p.fill('#word','elephant'); o.p.evaluate(hide); eq(o.p.input_value('#word'),'','old app loses the word (bug confirmed)')
    with Ctx(b) as x:
        x.btn('My Words'); x.p.fill('#word','elephant'); x.p.evaluate(hide); eq(x.p.input_value('#word'),'elephant','kept'); x.open('m'); x.btn('Said it without recording'); x.p.click('#record'); x.p.wait_for_function("document.getElementById('record').classList.contains('recording')"); x.p.evaluate('window.__t=stream.getTracks()[0]'); x.p.evaluate(hide)
        eq(x.p.evaluate('__t.readyState'),'ended','mic released'); eq(x.p.locator('.rep.done').count(),1,'finished rep kept'); ok(not x.p.evaluate("document.getElementById('record').classList.contains('recording')"),'button reset'); x.rec(300); eq(x.err,[],'console')

@test('Saved data from older versions loads; damaged storage starts clean instead of crashing')
def _(b):
    with Ctx(b,store={'ratings':{'f':{'label':'Almost','observations':['almost']}},'targets':['f'],'history':[{'day':'12/1/2026','attempts':9}],'age':'4','bank':[{'word':'fox','heard':'pox','sound':'f'}]}) as x: x.btn('Progress'); ok(re.search(r'9\s+completed reps',x.p.inner_text('#app')),'old totals'); x.p.reload(); eq(x.data()['bank'][0]['word'],'fox','kept'); eq(x.err,[],'console')
    with Ctx(b,store='{broken') as x: eq(len(x.data()['bank']),2,'defaults'); x.btn('Personalized daily training'); x.ready(); eq(x.err,[],'console')

@test('Slow or failed download: the right still shows at once, and the page does not jump')
def _(b):
    with Ctx(b) as x:
        x.p.route(re.compile(r'mouth-s\.webp$'),lambda r:(time.sleep(1.2),r.continue_())); x.p.route(re.compile(r'mouth-z\.webp$'),lambda r:r.abort()); x.open('s'); g="(()=>{const r=document.querySelector('.inline-coach').getBoundingClientRect(),i=document.querySelector('#models img');return [r.height,document.querySelector('#record').getBoundingClientRect().top+scrollY,getComputedStyle(i).backgroundImage.split('/').pop().replace(/[\")]/g,'')]})()"
        a=x.p.evaluate(g); eq(a[2],'mouth-s-still.webp','placeholder'); x.p.wait_for_timeout(500); shot=x.p.locator('.loop-coach').screenshot(); im=Image.open(io.BytesIO(shot)).convert('RGB'); ok(len(im.getcolors(1<<20) or [0]*9999)>3000,'placeholder is visible'); x.ready(); eq(x.p.evaluate(g),a,'no jump')
        x.open('z'); x.p.wait_for_timeout(900); im=Image.open(io.BytesIO(x.p.locator('.loop-coach').screenshot())).convert('RGB'); ok(len(im.getcolors(1<<20) or [0]*9999)>3000,'still visible after failure'); eq(x.p.evaluate(g)[0],a[0],'height kept')

@test('Private: nothing leaves the phone. Only this site is contacted, only to download its own files')
def _(b):
    with Ctx(b,init=[VOICE]) as x:
        session(x); bad=[r for r in x.req if not (r[1].startswith(NEW) or r[1].startswith('blob:'))]; eq(bad,[],'outside requests'); eq({r[0] for r in x.req},{'GET'},'methods'); kinds={r[1].split('/')[-1] for r in x.req if r[1].startswith(NEW)}; ok('mutter-m-loop.webp' not in kinds,'old art'); return f'{len(x.req)} requests, all same-site GET'

if __name__=='__main__':
    only=os.environ.get('ONLY'); t0=time.time()
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required']); v=b.version
        for n,f in T:
            if only and only.lower() not in n.lower(): continue
            t=time.time()
            try: note=f(b); res.append((True,n,note))
            except Exception as e: res.append((False,n,(str(e) or repr(e)).split('\n')[0][:400])); traceback.print_exc() if os.environ.get('TRACE') else None
            print(('PASS ' if res[-1][0] else 'FAIL ')+n+(f'  [{res[-1][2]}]' if res[-1][2] else '')+f'  {time.time()-t:.1f}s',flush=True)
        if SHOTS:
            for i in('home','f','l','s','th','m','r','stop','ee'):
                with Ctx(b,device_scale_factor=2) as x:
                    if i=='stop': x.open('blends'); x.p.evaluate("next('skip')")
                    elif i=='ee': x.open('vowels'); x.p.evaluate("next('skip')")
                    elif i!='home': x.open(i)
                    if i!='home': x.ready(); x.p.wait_for_timeout(1500)
                    else: x.p.wait_for_function("document.querySelector('.intro img').complete")
                    x.p.screenshot(path=str(SHOTS/f'{i}.png'))
        b.close()
    bad=[r for r in res if not r[0]]; print(f'\n{len(res)-len(bad)} of {len(res)} passed · Chromium {v} · {time.time()-t0:.0f}s'); sys.exit(bool(bad))
