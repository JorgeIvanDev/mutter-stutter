#!/usr/bin/env python3
"""End-to-end tests for Mutter Stutter V0.12.0, run in real Chromium against the real app (not a fixture).

usage: test_app.py APP_DIR BASELINE_DIR [SHOT_DIR]
Synthetic data and Chromium's fake microphone/camera only. Exits non-zero if anything fails.
BROWSER=webkit runs it in the engine Safari is built on, with a phone's touch screen, minus the tests that need the fake microphone or camera."""
import functools,hashlib,http.server,io,json,os,re,sys,tempfile,threading,time,traceback
from pathlib import Path
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parent)); import phrases as PH
APP,BASE=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(); SHOTS=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None
if SHOTS: SHOTS.mkdir(parents=True,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.webp':'image/webp','.js':'text/javascript','.webmanifest':'application/manifest+json'}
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
COPIES="Object.keys(localStorage).filter(k=>k.startsWith('mutter-v1-damaged-'))"
TOUR="""()=>{for(const m of ['home','phrases','bank','checks','coach','results','history','keep','stickers'])nav(m);weekly();for(const go of [()=>daily(),()=>check('f'),()=>check('m'),()=>silly('f','fa')]){go();for(let k=0;k<3;k++)advanceRep('manual');next('help')}nav('history');nav('home')}"""
KIND=os.environ.get('BROWSER','chromium'); FAKE=('Side by side with your V0.9.1','Three recorded reps','Recording stops','Mirror','Fixed: leaving','Private','Microphone or camera refused','Silly phrases: record','Screen stays','His voice comes first')      # need Chromium's fake microphone, camera or full control of the page clock
res=[]; T=[]
def test(name):
    def d(f): T.append((name,f)); return f
    return d
class Ctx:
    """fresh browser profile; collects console errors and every request"""
    def __init__(s,b,url=NEW,w=390,h=844,init=(),store=None,service_workers='block',**k):
        s.c=b.new_context(**{'viewport':{'width':w,'height':h},'accept_downloads':True,'service_workers':service_workers,**({'permissions':['microphone','camera']} if KIND=='chromium' else {'has_touch':True,'is_mobile':w<768}),**k}); s.p=s.c.new_page(); s.err=[]; s.req=[]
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
    def open(s,id_,k=0): s.p.evaluate("nav('coach')"); s.p.locator('.grid button').nth(sum(len(EXPECT[i]) for i in EXPECT_ORDER[:EXPECT_ORDER.index(id_)])+k).click()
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
            for k,(prompt,ids) in enumerate(cards):
                x.open(id_,k); eq(x.p.evaluate('q.length'),1,id_+' cards'); x.ready(); eq(x.loops(),[f'mouth-{i}.webp' for i in ids],id_)
                if prompt: eq(x.p.inner_text('.word'),prompt,id_)
                eq(x.p.locator('svg').count(),0,id_+' svg'); eq(x.p.locator('#models button').count(),x.p.locator('#models .example-audio').count(),id_+' extra buttons'); eq(x.p.locator('#models video,#models dialog,#models input').count(),0,id_)
                for j in range(len(ids)):
                    im=x.p.locator('#models img').nth(j); im.scroll_into_view_if_needed(); a=[]
                    for _ in range(5): a.append(Image.open(io.BytesIO(im.screenshot())).convert('RGB')); x.p.wait_for_timeout(330)
                    ok(max(max(c[1] for c in ImageChops.difference(a[0],f).getextrema()) for f in a[1:])>40,f'{id_} {ids[j]} is not moving on screen'); n+=1
                ok(all(len(t)>20 for t in x.p.evaluate("[...document.querySelectorAll('#models img')].map(i=>i.alt)")),'alt text')
        eq(x.err,[],'console'); return f'{n} loops seen moving'

@test('Layout: every sound fits at 320, 360, 375, 390, 430, 768, 1280 wide and phone landscape')
def _(b):
    n=0
    for w,h in((320,568),(360,740),(375,667),(390,844),(430,932),(768,1024),(1280,800),(844,390)):
        with Ctx(b,w=w,h=h) as x:
            for id_ in EXPECT:
                x.open(id_,len(EXPECT[id_])-1); r=x.p.evaluate("({o:document.documentElement.scrollWidth-innerWidth,b:[...document.querySelectorAll('#models img')].map(i=>{const r=i.getBoundingClientRect(),c=i.closest('.panel').getBoundingClientRect();return [r.left-c.left,c.right-r.right,r.width/r.height]})})")
                ok(r['o']<=0,f'{id_} overflows at {w}'); ok(all(q[0]>=0 and q[1]>=0 and abs(q[2]-812/386)<.03 for q in r['b']),f'{id_} box at {w}: {r}'); n+=1
            for m in('home','phrases','coach','bank','checks','results','history','keep'): x.p.evaluate(f"nav('{m}')"); ok(x.p.evaluate('document.documentElement.scrollWidth-innerWidth')<=0,f'{m} overflows at {w}')
            x.p.evaluate("nav('home')"); ok(x.p.evaluate("(()=>{const r=document.createRange();r.selectNodeContents(document.querySelector('h1'));return document.querySelector('.panel').getBoundingClientRect().right-r.getBoundingClientRect().right})()")>=8,f'home title leaves its card at {w}')
    return f'{n} sound/size combinations'

def session(x):
    """one long scripted visit; returns what the app stored and showed after every step (what V0.9.1 did not have, marked data-new, is left out)"""
    out=[]
    def snap(t): out.append((t,x.data(),x.p.evaluate("(()=>{const a=document.getElementById('app').cloneNode(true);a.querySelectorAll('#models,.intro svg,.intro img,[onclick*=phrases],[data-new]').forEach(e=>e.remove());return a.textContent})()"),x.p.inner_text('#status')))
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
    for o,n in zip(*r): eq(n[0],o[0],'step'); eq(n[1],o[1],'saved data at '+o[0]); eq(n[2],o[2].replace(' 1 practice attempts',' 1 practice attempt').replace('.1 practice attempts','.1 practice attempt'),'screen text at '+o[0]); eq(n[3],o[3],'status at '+o[0])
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
    js="""()=>D.flatMap(d=>[...new Set([...d.syll,...d.words])].map(p=>{go('practice',[item(d,p)]);const t=q=>[...document.querySelectorAll(q)].map(e=>e.textContent);return [d.id,p,t('#models .cue'),t('#models details'),t('#models>p:not(.cue)'),t('#app button:not([data-new])')]}))"""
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

@test('Saved data from the live V0.4 app loads untouched, with every rep counted')
def _(b):
    v4={'ratings':{'m':{'label':'Clear','observations':['clear','clear','clear']},'th':{'label':'Needs help','observations':['help']}},'targets':['th'],'history':[{'day':'12/16/2026','attempts':12},{'day':'12/17/2026','attempts':9}],'age':'4','bank':[{'word':'laugh','heard':'','sound':'l,f','rating':'almost','last':1797000000000},{'word':'spaghetti','heard':'pasketti','sound':''}]}
    with Ctx(b,store=v4) as x:
        ok('damaged' not in x.p.inner_text('#app'),'no notice'); eq(x.p.evaluate(COPIES),[],'no copy'); eq(x.data(),{**v4,'events':[]},'data'); x.btn('Progress'); t=x.p.inner_text('#app'); ok(re.search(r'21\s+completed reps',t) and '2 practice days' in t,'totals')
        with x.p.expect_download(): x.btn('Export progress file')
        eq(x.p.inner_text('#status'),'Backup prepared. Save it to Files.','backup can be restored'); x.p.evaluate(TOUR); eq(x.err,[],'console')

@test('Saved data from older versions loads')
def _(b):
    with Ctx(b,store={'ratings':{'f':{'label':'Almost','observations':['almost']}},'targets':['f'],'history':[{'day':'12/1/2026','attempts':9}],'age':'4','bank':[{'word':'fox','heard':'pox','sound':'f'}]}) as x: x.btn('Progress'); ok(re.search(r'9\s+completed reps',x.p.inner_text('#app')),'old totals'); x.p.reload(); eq(x.data()['bank'][0]['word'],'fox','kept'); eq(x.err,[],'console')

GOOD={'ratings':{'f':{'label':'Almost','observations':['almost']}},'targets':['f'],'history':[{'day':'12/1/2026','attempts':9}],'age':'4','bank':[{'word':'fox','heard':'pox','sound':'f'}],'events':[{'type':'rep','id':'f','word':'fa','value':'manual','at':1798000000000}]}
DAMAGE={'targets null':{'targets':None},'targets number':{'targets':5},'history null':{'history':None},'history entry null':{'history':[None,*GOOD['history']]},'ratings null':{'ratings':None},'ratings list':{'ratings':[1]},'observations number':{'ratings':{'f':{'label':'Almost','observations':7}}},
 'word null':{'bank':[None,*GOOD['bank']]},'word with numeric sound':{'bank':[{'word':'fox','heard':'pox','sound':3}]},'event null':{'events':[None,*GOOD['events']]},'event without a time':{'events':[{'type':'rep','id':'f','word':'fa'},*GOOD['events']]},'event with an impossible time':{'events':[{'type':'rep','id':'f','at':1e20},*GOOD['events']]},'rep with a strange result':{'events':[{'type':'rep','id':'f','word':'fa','value':9,'at':1797000000000},*GOOD['events']]},
 'history without a date':{'history':[{'attempts':4},*GOOD['history']]},'unknown rating label':{'ratings':{'f':{'label':5,'observations':['help']}}},'same word twice':{'bank':[*GOOD['bank'],*GOOD['bank']]}}
KEEPS={'event without a time':2,'event with an impossible time':2,'rep with a strange result':2,'history without a date':2}      # damaged only in the date or result: the practice itself still counts
@test('Damaged saved data: all screens work, readable entries survive, the untouched original can be saved or removed')
def _(b):
    with tempfile.TemporaryDirectory() as td:
        for n,st in [(k,json.dumps({**GOOD,**v})) for k,v in DAMAGE.items()]+[('cut-off text','{"bank":[{"word":"fox"}],"ev'),('a bare list','[1,2,3]'),('the word null','null')]:
            with Ctx(b,store=st) as x:
                eq(x.err,[],n); ok('Some saved data was damaged' in x.p.inner_text('#app'),n+': parent is told'); keys=x.p.evaluate(COPIES); eq(len(keys),1,n+' copies'); eq(x.p.evaluate('k=>localStorage.getItem(k)',keys[0]),st,n+' original'); d=x.data()
                if n in DAMAGE:
                    for f,v in GOOD.items():
                        if f not in DAMAGE[n]: eq(d[f],v,f'{n}: {f} untouched')
                        elif isinstance(DAMAGE[n][f],list) and len(DAMAGE[n][f])>1: eq(d[f][-1],v[0],f'{n}: good {f} entry kept'); eq(len(d[f]),KEEPS.get(n,1),f'{n}: {f} count')
                    if n=='unknown rating label': eq(d['ratings']['f']['label'],'Needs help',n)
                x.p.evaluate(TOUR); eq(x.err,[],n+' screens'); x.p.reload(); ok('damaged' not in x.p.inner_text('#app'),n+': told once'); eq(x.p.evaluate(COPIES),keys,n+' one copy only'); x.btn('Progress'); x.p.on('dialog',lambda q:q.accept())
                with x.p.expect_download() as dl: x.btn('Save as file')
                f=Path(td)/'o.txt'; dl.value.save_as(f); eq(f.read_text(),st,n+' saved file'); before=x.data(); x.btn('Remove',exact=True); eq(x.p.evaluate(COPIES),[],n+' removed'); eq(x.data(),before,n+' progress after removing'); ok('Damaged original ·' not in x.p.inner_text('#app'),n+' row gone')
    return f'{len(DAMAGE)+3} kinds of damage'

RANDOM="""r=>{const rnd=()=>(r=(r*16807)%2147483647)/2147483647,pick=a=>a[Math.floor(rnd()*a.length)],many=(n,f)=>Array.from({length:Math.floor(rnd()*n)},(_,j)=>f(j)),now=1798000000000,sc=['clear','almost','help'],ids=D.map(d=>d.id);
 const v={ratings:{},targets:ids.filter(()=>rnd()<.2),history:many(6,j=>rnd()<.5?{day:'12/'+(j+1)+'/2026',attempts:3+j}:{day:'2026-12-0'+(j+1),attempts:3,tracked:true}),age:'4',bank:many(6,j=>({word:'w'+j,heard:rnd()<.5?'x':'',sound:pick(['','f','l,f']),...(rnd()<.5?{rating:pick(sc),last:now-j}:{})})),events:many(30,j=>{const d=pick(D),t=pick(['rep','check','rating']);return {type:t,id:rnd()<.2?'word:w1':d.id,word:pick(d.words),value:t==='rep'?pick(['manual','recorded']):pick(sc),at:now-j*36e5}})};
 for(const id of ids)if(rnd()<.2)v.ratings[id]={label:pick(['Needs help','Almost','Clear']),observations:many(4,()=>pick(sc))};return {v,rnd,pick}}"""
@test('Healthy saved data loads exactly as stored: 300 random histories')
def _(b):
    with Ctx(b) as x:
        bad=x.p.evaluate("()=>{const R=%s,out=[];for(let k=1;k<=300;k++){const {v}=R(k*7919),raw=JSON.stringify(v),r=readSaved(raw);if(r.damaged||JSON.stringify(r.data)!==raw)out.push(k)}return out}"%RANDOM); eq(bad,[],'changed'); eq(x.p.evaluate(COPIES),[],'no copies')
    with Ctx(b,store=GOOD) as x: ok('damaged' not in x.p.inner_text('#app'),'no notice'); eq(x.data(),GOOD,'stored'); eq(x.p.evaluate(COPIES),[],'no copy')

@test('Random damage, 500 rounds: no crash, no undamaged entry lost, second load finds nothing wrong')
def _(b):
    js="""()=>{const R=%s,tour=%s,junk=[null,true,5,-1,1e20,'','junk',[],{},[null],{a:1},[[1]]],same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),out=[];let hits=0;
    for(let k=1;k<=500;k++){const {v,rnd,pick}=R(k*104729),c=JSON.parse(JSON.stringify(v)),hurt=new Set();
     for(let t=0;t<1+Math.floor(rnd()*3);t++){const f=pick(['ratings','targets','history','bank','events']),o=c[f],keys=o&&typeof o==='object'?Object.keys(o):[];
      if(!keys.length||rnd()<.15){c[f]=pick(junk);hurt.add(f);continue}const e=pick(keys);hurt.add(f+'/'+e);if(o[e]&&typeof o[e]==='object'&&rnd()<.6)o[e][pick(Object.keys(o[e]))]=pick(junk);else o[e]=pick(junk)}
     try{const r=readSaved(JSON.stringify(c)),d=r.data;hits+=r.damaged;
      for(const f of ['targets','history','bank','events']){if(hurt.has(f))continue;let at=0;for(const [e,x] of v[f].entries()){if(hurt.has(f+'/'+e))continue;while(at<d[f].length&&!same(d[f][at],x))at++;if(at++>=d[f].length)throw Error('lost '+f+' '+e)}}
      if(!hurt.has('ratings'))for(const id in v.ratings)if(!hurt.has('ratings/'+id)&&!same(d.ratings[id],v.ratings[id]))throw Error('lost rating '+id);
      if(!hurt.has('events')){const reps=l=>l.filter(e=>e&&e.type==='rep'&&typeof e.id==='string'&&e.id).length;if(reps(d.events)<reps(c.events))throw Error('lost a rep')}
      const odd=JSON.stringify([d.targets,Object.keys(d.ratings),d.bank.map(b=>b.sound),d.events.map(e=>[e.id,e.type])]).includes('junk');let restorable=true;s=d;try{validateBackup(backupData())}catch{restorable=false}if(!restorable&&!odd)throw Error('backup cannot be restored');
      const again=readSaved(JSON.stringify(d));if(again.damaged||!same(again.data,d))throw Error('not stable');
      s=d;tour()}catch(e){out.push(k+': '+e.message)}}
    return {out:out.slice(0,5),hits}}"""%(RANDOM,TOUR)
    with Ctx(b) as x: q=x.p.evaluate(js); eq(q['out'],[],'failures'); ok(q['hits']>300,'damage was real'); eq(x.err,[],'console'); return f"{q['hits']} of 500 needed repair"

@test('Storage full: the damaged original is never overwritten, and saving resumes once it is removed or replaced')
def _(b):
    full="{const w=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k.startsWith('mutter-v1-damaged-'))throw new DOMException('full','QuotaExceededError');return w.call(this,k,v)}}"; st=json.dumps({**GOOD,'targets':None})
    for how in('remove','import'):
        with tempfile.TemporaryDirectory() as td,Ctx(b,init=[full],store=st) as x:
            x.p.on('dialog',lambda q:q.accept()); ok('Storage is full' in x.p.inner_text('#status'),'told'); x.p.evaluate(TOUR); eq(x.p.evaluate("localStorage.getItem('mutter-v1')"),st,'original untouched'); x.btn('Progress'); f=Path(td)/'o'
            with x.p.expect_download() as dl: x.btn('Save as file')
            dl.value.save_as(f); eq(f.read_text(),st,'saved file')
            if how=='remove': x.btn('Remove',exact=True)
            else:
                f.write_text(json.dumps({'format':'mutter-stutter-backup','version':1,'data':GOOD})); x.p.set_input_files('#backupFile',f); x.p.wait_for_function("document.getElementById('status').textContent==='Progress restored.'")
            n=len(x.data()['events']); x.open('m'); x.btn('Said it without recording'); eq(len(x.data()['events']),n+1,'saving resumed'); eq(x.err,[],'console')

GROUPS=[(id_,k,prompt or id_,ids) for id_ in EXPECT_ORDER for k,(prompt,ids) in enumerate(EXPECT[id_])]      # the 30 buttons, in screen order
bare=lambda t:re.sub(r'[\[\]]','',t)
@test('Silly phrases, by pronunciation: each holds its sound twice or more, marks every one, and never holds the usual swap sound')
def _(b):
    html=(APP/'index.html').read_text(encoding='utf-8'); total,bad,data=PH.check(html); eq(bad,[],'problems'); eq(total,120,'phrases'); doc=APP/'docs/PHRASES.md'; ok(not doc.exists() or doc.read_text(encoding='utf-8')==PH.listing(data),'docs/PHRASES.md is out of date'); eq(set(data),{g[2] for g in GROUPS},'sounds'); ok(all(len(v)==4 for v in data.values()),'four each'); words=PH.dictionary(); tried=0
    for k,v in data.items():            # and the check itself notices when a phrase is spoiled
        def spoiled(t,why):
            m=[x for x in PH.check(html.replace("'"+v[0]+'|',"'"+t+'|',1))[1] if why in x]; ok(m,f'{k}: missed {why} in {t}')
        spoiled(v[0].replace('[','',1).replace(']','',1),'marked'); spoiled(v[0][:-1],'end mark')
        for ph in PH.SWAPS.get(k,'').split():
            w=next(w for w,q in words.items() if ph in q and not PH.hits(q,PH.SOUNDS[k][1])); spoiled(v[0][:-1]+' '+w+'.','swap sound'); tried+=1
    return f'{total} phrases, {len(words)} words; {tried} swap sounds put in on purpose, all caught'

@test('Silly phrases: all 30 sounds open three phrases on the ordinary card, with the right loop, green letters and voice')
def _(b):
    data=PH.groups((APP/'index.html').read_text(encoding='utf-8'))
    with Ctx(b,init=[VOICE]) as x:
        for n,(id_,k,key,ids) in enumerate(GROUPS):
            x.p.evaluate("nav('home')"); x.btn('Silly phrases'); eq(x.p.locator('.grid button').count(),30,'buttons'); x.p.locator('.grid button').nth(n).click(); want=[t.replace('’',"'") for t in data[key]]; eq(x.p.evaluate('q.map(v=>v.prompt)'),[bare(t) for t in want[:3]],key); x.ready()
            eq(x.loops(),[f'mouth-{i}.webp' for i in ids],key+' loop'); eq(x.p.inner_text('.word'),bare(want[0]),key+' text'); eq(x.p.locator('.word .green').all_inner_texts(),re.findall(r'\[(.+?)\]',want[0]),key+' green'); x.btn('Hear it'); eq(x.p.evaluate('__spoken.at(-1)'),bare(want[0]),key+' voice')
            eq(x.p.locator('.rep').count(),3,'three reps'); eq(x.p.evaluate('q[0].id'),id_,'counts for')
        eq(x.err,[],'console')

@test('Silly phrases: record, rate, count and back up like any card; the next visit brings the phrase not said yet')
def _(b):
    P=[bare(t) for t in PH.groups((APP/'index.html').read_text(encoding='utf-8'))['sh']]; eq(P[0],'My shoe is in the shower.','your phrase')
    with tempfile.TemporaryDirectory() as td,Ctx(b) as x,Ctx(b) as y,Ctx(b,OLD) as o:
        def visit(): x.p.evaluate("nav('home')"); x.btn('Silly phrases'); x.btn('SH',exact=True); return x.p.evaluate('q.map(v=>v.prompt)')
        eq(visit(),P[:3],'first visit')
        for rate in('Clear','Almost','Needs help'):
            for _ in range(3): x.rec(200); x.p.locator('#advance .primary').click()
            x.btn(rate,exact=True)
        ok('SESSION COMPLETE' in x.p.inner_text('#app') and '9 practice attempts' in x.p.inner_text('#app'),'finished'); ev=x.data()['events']
        eq([(e['type'],e['id'],e['word'],e['value']) for e in ev],[t for w,r in zip(P,('clear','almost','help')) for t in [('rep','sh',w,'recorded')]*3+[('rating','sh',w,r)]],'saved'); eq(x.data()['ratings'],{},'no sound check was made'); eq(x.data()['targets'],[],'targets')
        eq(visit(),[P[3],P[0],P[1]],'second visit'); [x.btn('Said it without recording') for _ in range(3)]; x.btn('Continue without rating'); x.btn('End for today'); eq(visit(),P[:3],'third visit')
        x.btn('Home'); x.btn('Progress'); t=x.p.inner_text('#app'); ok(re.search(r'12\s+completed reps',t) and re.search(r'SH\s*· 12 reps',t) and 'Latest practice rating: Needs help' in t,'progress: '+t[:400])
        with x.p.expect_download() as d: x.btn('Export progress file')
        eq(x.p.inner_text('#status'),'Backup prepared. Save it to Files.','backup'); f=Path(td)/'b.json'; d.value.save_as(f)
        for z,name in((y,'this version'),(o,'V0.9.1')):
            z.p.on('dialog',lambda q:q.accept()); z.btn('Progress'); z.p.set_input_files('#backupFile',f); z.p.wait_for_function("document.getElementById('status').textContent==='Progress restored.'"); eq(z.data()['events'],x.data()['events'],name); z.p.evaluate("daily()"); eq(z.err,[],name+' console')
        eq(x.err,[],'console')

@test('Silly phrases never change daily training: 200 random histories pick the same cards with and without phrase practice')
def _(b):
    js="""()=>{const R=%s,plan=now=>JSON.stringify(planWorkout(now).map(v=>[v.id,v.prompt])),now=1798000000000,all=Object.entries(PHRASES).flatMap(([k,v])=>v.split('|').map(t=>[({play:'blends',stop:'blends',flag:'blends',ah:'vowels',ee:'vowels',oo:'vowels'})[k]||k,t.replace(/[[\\]]/g,'')]));let diff=0,added=0;
    for(let k=1;k<=200;k++){const {v,rnd,pick}=R(k*7919);s=v;s.events.sort((a,b)=>a.at-b.at);const before=plan(now);for(let j=0;j<12;j++){const [id,word]=pick(all),at=now-rnd()*2e9;s.events.push({type:'rep',id,word,value:'manual',at},{type:'rating',id,word,value:pick(['clear','almost','help']),at});added+=2}s.events.sort((a,b)=>a.at-b.at);if(plan(now)!==before)diff++}return {diff,added}}"""%RANDOM
    with Ctx(b) as x: r=x.p.evaluate(js); eq(r['diff'],0,'plans changed'); return f"{r['added']} phrase records added, no plan changed"

@test('Silly phrases fit: all 120 at five widths, three lines at most, no word split, nothing off screen')
def _(b):
    js="""()=>{const bad=[];let most=0;for(const [k,v] of Object.entries(PHRASES))for(const marked of v.split('|')){const id=D.some(d=>d.id===k)?k:['play','stop','flag'].includes(k)?'blends':'vowels';go('practice',[{...item(D.find(d=>d.id===id),k),key:k,marked,prompt:marked.replace(/[[\\]]/g,'')}]);
      const w=document.querySelector('.word'),box=w.getBoundingClientRect(),lines=Math.round(box.height/parseFloat(getComputedStyle(w).lineHeight));most=Math.max(most,lines);const nodes=[],t=document.createTreeWalker(w,4);while(t.nextNode())nodes.push(t.currentNode);
      let tops=[],split=false,right=0;for(const n of nodes)for(let i=0;i<n.length;i++){if(n.data[i]===' '){tops=[];continue}const g=document.createRange();g.setStart(n,i);g.setEnd(n,i+1);const c=g.getBoundingClientRect(),m=(c.top+c.bottom)/2;right=Math.max(right,c.right);if(tops.length&&Math.abs(tops[0]-m)>8)split=true;tops.push(m)}
      if(lines>3||split||right>box.right+1||document.documentElement.scrollWidth>innerWidth)bad.push([marked,lines,split,Math.round(right-box.right)])}return {bad,most}}"""
    out=[]
    for w,h in((320,568),(360,740),(390,844),(430,932),(768,1024)):
        with Ctx(b,w=w,h=h) as x: r=x.p.evaluate(js); eq(r['bad'],[],f'at {w}'); out.append(f"{w}: {r['most']}")
    with Ctx(b) as x:
        x.btn('My Words'); x.p.fill('#word','My dog has a dotted hat'); x.p.select_option('#sound','d'); x.btn('Add word'); x.p.locator('button',has_text='Practice ×3').last.click(); x.ready(); eq(x.loops(),['mouth-d.webp'],'own phrase loop'); ok(x.p.locator('.word.phrase').count()==1 and x.p.locator('.word .green').count()==0,'own phrase uses the smaller text')
        x.p.evaluate("go('practice',[custom({word:'soccer ball',sound:'s'})])"); eq(x.p.locator('.word.phrase').count(),0,'short words keep the big text')
    return 'most lines at '+', '.join(out)

SAFARI="Object.defineProperty(navigator,'standalone',{get:()=>false})"; HOMESCREEN=SAFARI.replace('false','true')
LOCK="""(()=>{window.__locks=[];const make=()=>{const l=new EventTarget();l.released=false;l.release=()=>{if(!l.released){l.released=true;l.dispatchEvent(new Event('release'))}return Promise.resolve()};__locks.push(l);return l};
Object.defineProperty(navigator,'wakeLock',{value:{request:()=>window.__refuse?Promise.reject(new DOMException('low power','NotAllowedError')):new Promise(r=>setTimeout(()=>r(make()),30))},configurable:true})})()"""
HIDE="Object.defineProperty(document,'hidden',{value:%s,configurable:true});document.dispatchEvent(new Event('visibilitychange'))"
@test('Voice: a natural American voice is chosen from an iPhone list that starts with robots and jokes')
def _(b):
    mk=lambda *a:[{'name':n,'lang':l,'localService':loc,'voiceURI':u} for n,l,u,loc in a]
    eddy=('Eddy (English (US))','en-US','com.apple.eloquence.en-US.Eddy',True); bad=('Bad News','en-US','com.apple.speech.synthesis.voice.BadNews',True); alb=('Albert','en-US','com.apple.speech.synthesis.voice.Albert',True); sam=('Samantha','en-US','com.apple.voice.compact.en-US.Samantha',True); dan=('Daniel','en-GB','com.apple.voice.compact.en-GB.Daniel',True); eva=('Evan (Enhanced)','en-US','com.apple.voice.enhanced.en-US.Evan',True); net=('Google US English','en-US','Google US English',False); fr=('Thomas','fr-FR','x',True); droid=('English United States','en_US','en-us-x-iob-local',True)
    with Ctx(b,init=[VOICE]) as x:
        for want,have in(('Samantha',(alb,bad,eddy,dan,sam)),('Evan (Enhanced)',(eddy,sam,eva)),('Eddy (English (US))',(alb,bad,dan,eddy)),('Daniel',(alb,bad,dan,fr)),('English United States',(net,droid)),(None,(alb,bad,net,fr)),(None,())): eq(x.p.evaluate('l=>bestVoice(l)?.name??null',mk(*have)),want,str([h[0] for h in have]))
        eq(x.p.evaluate("bestVoice(speechSynthesis.getVoices()).name"),'Test voice','plain voice'); x.p.evaluate("speechSynthesis.getVoices=()=>[{name:'Bells',lang:'en-US',localService:true,voiceURI:'b'}];silly('sh','')"); x.btn('Hear it'); eq(x.p.inner_text('#status'),'No local voice available; have a parent model it.','only jokes'); eq(x.p.evaluate('__spoken'),[],'said nothing')

@test('Screen stays on during practice only: one lock at a time, let go on leaving, taken again on return, refusal is harmless')
def _(b):
    held="__locks.filter(l=>!l.released).length"
    with Ctx(b,init=[LOCK]) as x:
        x.p.wait_for_timeout(80); eq(x.p.evaluate('__locks.length'),0,'none on Home'); x.p.evaluate("silly('sh','')"); x.p.wait_for_timeout(80); eq(x.p.evaluate(held),1,'practice'); [x.btn('Said it without recording') for _ in range(3)]; x.btn('Clear',exact=True); x.p.wait_for_timeout(80); eq(x.p.evaluate('[__locks.length,%s]'%held),[1,1],'next card keeps the same lock')
        x.p.evaluate(HIDE%'true'); x.p.evaluate("__locks.forEach(l=>l.release())"); x.p.wait_for_timeout(80); eq(x.p.evaluate(held),0,'phone put away'); x.p.evaluate(HIDE%'false'); x.p.wait_for_timeout(80); eq(x.p.evaluate(held),1,'back again'); x.btn('Home'); x.p.wait_for_timeout(80); eq(x.p.evaluate(held),0,'left practice')
        x.p.evaluate("for(let k=0;k<6;k++){explore('m','ma');nav('home')}"); x.p.wait_for_timeout(120); eq(x.p.evaluate(held),0,'quick in and out leaves nothing on'); x.p.evaluate("window.__refuse=1;explore('m','ma')"); x.p.wait_for_timeout(80); x.p.evaluate("window.__refuse=0;nav('home');explore('f','fa')"); x.p.wait_for_timeout(80); eq(x.p.evaluate(held),1,'works after a refusal'); eq(x.err,[],'console')

@test('No waiting between cards: the next mouth is fetched while he works on this one')
def _(b):
    with Ctx(b) as x:
        seen=lambda i:any(r[1].endswith(f'mouth-{i}.webp') for r in x.req); x.p.evaluate("go('practice',[item(D.find(d=>d.id==='m'),'ma'),{...item(D.find(d=>d.id==='blends'),'stop'),key:'stop'},item(D.find(d=>d.id==='z'),'zoo')])"); x.ready(); x.p.wait_for_timeout(2200); ok(seen('s') and seen('t'),'next card (both sounds of ST) is ready'); ok(not seen('z'),'only the next one'); [x.btn('Said it without recording') for _ in range(3)]; x.btn('Clear',exact=True); n=len([r for r in x.req if r[1].endswith('mouth-s.webp')]); x.ready(); eq(len([r for r in x.req if r[1].endswith('mouth-s.webp')]),n,'not fetched twice')
    with Ctx(b,reduced_motion='reduce') as x: x.p.evaluate("silly('sh','');q[1]=item(D.find(d=>d.id==='z'),'zoo')"); x.p.wait_for_timeout(1800); ok(not any('mouth-z' in r[1] for r in x.req),'no loops fetched when motion is off')

def app_copy(td):
    import shutil; d=Path(td)/'app'; d.mkdir(); [shutil.copy(APP/f,d/f) for f in('index.html','sw.js','manifest.webmanifest')]; [shutil.copytree(APP/f,d/f) for f in('mouth','icons','fun')]; return d
@test('No signal: after one visit the app opens and practice works with the server gone; a new version still gets through')
def _(b):
    with tempfile.TemporaryDirectory() as td:
        d=app_copy(td); srv=S(('127.0.0.1',0),functools.partial(Q,directory=str(d))); port=srv.server_port; threading.Thread(target=srv.serve_forever,daemon=True).start()
        with Ctx(b,f'http://127.0.0.1:{port}/',service_workers='allow',init=[VOICE]) as x:
            x.p.evaluate('navigator.serviceWorker.ready.then(()=>1)'); x.p.reload(); x.p.wait_for_function('navigator.serviceWorker.controller'); x.open('f'); x.ready(); x.p.wait_for_timeout(400); srv.shutdown(); srv.server_close()
            x.p.reload(); ok('Train your' in x.p.inner_text('#app'),'opens'); x.open('f'); x.ready(); eq(x.loops(),['mouth-f.webp'],'a sound seen before still moves'); x.btn('Said it without recording'); eq(x.data()['events'][-1]['value'],'manual','saved'); x.p.wait_for_function("[...document.querySelectorAll('.sky img')].every(i=>i.complete&&i.naturalWidth>0)",timeout=3000); ok(x.p.evaluate("caches.match('fun/v1/bubble.webp').then(r=>!!r)"),'star bubble too'); x.open('zh'); x.p.wait_for_timeout(500); ok(x.p.locator('#record').is_enabled(),'a sound never seen: practice still works')
            h=(d/'index.html').read_text(encoding='utf-8'); ver=re.search(r'V\d+\.\d+\.\d+',h)[0]; (d/'index.html').write_text(h.replace(ver,'V9.9.9'),encoding='utf-8'); srv=S(('127.0.0.1',port),functools.partial(Q,directory=str(d))); threading.Thread(target=srv.serve_forever,daemon=True).start()
            x.p.reload(); ok('V9.9.9' in x.p.inner_text('header'),'new version shows at once'); eq(len(x.data()['events']),1,'progress kept'); srv.shutdown(); srv.server_close(); x.p.reload(); ok('V9.9.9' in x.p.inner_text('header'),'and is the one saved')
            class Down(Q):
                def do_GET(s): s.send_error(503)
            srv=S(('127.0.0.1',port),functools.partial(Down,directory=str(d))); threading.Thread(target=srv.serve_forever,daemon=True).start(); x.p.reload(); ok('V9.9.9' in x.p.inner_text('header'),'a server that answers with an error also gives the saved copy')
            class Slow(Q):
                def do_GET(s): time.sleep(7); super().do_GET()
            srv.shutdown(); srv.server_close(); srv=S(('127.0.0.1',port),functools.partial(Slow,directory=str(d))); threading.Thread(target=srv.serve_forever,daemon=True).start(); at=time.time(); x.p.reload(wait_until='domcontentloaded'); ok('V9.9.9' in x.p.inner_text('header') and time.time()-at<6,'a very slow signal gives the saved copy after four seconds'); srv.shutdown(); srv.server_close()

@test('Home Screen app: saves all 56 pictures for offline use, asks to keep its data, and shows no Safari advice')
def _(b):
    keep="Object.defineProperty(navigator.storage,'persist',{value:()=>{window.__persist=(window.__persist||0)+1;return Promise.resolve(true)},configurable:true})"; ev=[{'type':'rep','id':'m','word':'ma','value':'manual','at':int(time.time()*1000)-k} for k in range(5)]; st={'events':ev,'history':[],'targets':[],'ratings':{},'bank':[],'age':'4'}
    with Ctx(b,service_workers='allow',init=[HOMESCREEN,keep],store=st) as x:
        end=time.time()+30
        while x.p.evaluate("caches.open('mutter-art-v1').then(c=>c.keys()).then(k=>k.length)")<56: ok(time.time()<end,'all saved in 30 s'); x.p.wait_for_timeout(100)
        eq(x.p.evaluate('__persist'),1,'asked once'); ok('Keep his progress safe' not in x.p.inner_text('#app'),'no advice'); x.btn('Progress'); eq(x.p.get_by_text('Keep it safe on the Home Screen').count(),0,'no advice in Progress'); n=len(x.req); x.p.reload(); x.p.wait_for_timeout(1200); eq([r[1] for r in x.req[n:] if '/mouth/v1/mouth-' in r[1]],[],'not fetched again'); eq(x.err,[],'console')
    m=json.loads((APP/'manifest.webmanifest').read_text()); ok(m['display']=='standalone' and all(Image.open(APP/i['src']).size==tuple(int(v) for v in i['sizes'].split('x')) for i in m['icons']),'manifest'); eq(Image.open(APP/'icons/icon-180.png').size,(180,180),'iPhone icon'); eq(Image.open(APP/'icons/icon-180.png').mode,'RGB','no see-through corners')

@test('Safari advice: appears on an iPhone after three tries, explains the steps, and Not now is final')
def _(b):
    with Ctx(b,init=[SAFARI]) as x:
        ok('Keep his progress safe' not in x.p.inner_text('#app'),'not on the first visit'); x.open('m'); [x.btn('Said it without recording') for _ in range(3)]; x.btn('Clear',exact=True); x.btn('Home'); ok('Keep his progress safe' in x.p.inner_text('#app'),'after three tries'); x.btn('Show me how'); t=x.p.inner_text('#app'); ok(all(w in t for w in('Add to Home Screen','import the file','Export progress file')),'steps')
        with x.p.expect_download(): x.btn('Export progress file')
        x.btn('Home'); x.btn('Not now'); ok('Keep his progress safe' not in x.p.inner_text('#app'),'gone'); d=x.data(); x.p.reload(); ok('Keep his progress safe' not in x.p.inner_text('#app'),'still gone'); eq(x.data(),d,'progress untouched'); x.btn('Progress'); x.btn('Keep it safe on the Home Screen'); ok('Add to Home Screen' in x.p.inner_text('#app'),'can still be found'); eq(x.err,[],'console')
    with Ctx(b) as x: x.open('m'); [x.btn('Said it without recording') for _ in range(3)]; x.btn('End for today'); x.btn('Home'); ok('Keep his progress safe' not in x.p.inner_text('#app'),'other phones')

@test('The finish: a star for each try, a new milestone once, one good next step, calm when motion is off, nothing for no tries')
def _(b):
    def three(x,r): [x.btn('Said it without recording') for _ in range(3)]; x.btn(r,exact=True)
    with Ctx(b) as x:
        x.p.evaluate("explore('sh','shoe')"); three(x,'Clear'); eq(x.p.locator('.stars span').count(),3,'stars'); ok('New milestone: First steps' in x.p.inner_text('#app'),'milestone'); eq(x.p.get_by_text('Try silly phrases').count(),0,'one clear rating is not enough')
        x.p.evaluate("explore('sh','fish')"); three(x,'Clear'); ok('New milestone' not in x.p.inner_text('#app'),'milestone only once'); x.btn('SH is clear. Try silly phrases'); eq(x.p.evaluate('q.map(v=>v.id+" "+!!v.marked)'),['sh true']*3,'opens SH phrases'); [three(x,'Needs help') for _ in range(3)]; eq(x.p.locator('.stars span').count(),9,'nine'); ok('New milestone: Practice explorer' in x.p.inner_text('#app'),'second milestone'); x.btn('More silly phrases'); ok('Pick a sound' in x.p.inner_text('#app'),'more')
        x.open('m'); x.btn('Said it without recording'); x.btn('End for today'); ok('1 practice attempt this session.' in x.p.inner_text('#app'),'one try, no plural'); x.p.evaluate("explore('m','ma')"); x.btn('End for today'); eq(x.p.locator('.cheer,.stars,.bits').count(),0,'no tries, no party'); ok('Take a break whenever you need.' in x.p.inner_text('#app'),'kind words'); eq(x.err,[],'console')
    for w in(320,390):
        with Ctx(b,w=w,h=700) as x: x.p.evaluate("go('practice',planWorkout())"); [three(x,'Almost') for _ in range(x.p.evaluate('q.length'))]; ok(x.p.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'fits at {w}')
    with Ctx(b,reduced_motion='reduce') as x: x.open('m'); three(x,'Clear'); eq(x.p.evaluate("[getComputedStyle(document.querySelector('.cheer')).animationName,getComputedStyle(document.querySelector('.stars span')).animationName,getComputedStyle(document.querySelector('.bits')).display]"),['none','none','none'],'calm')

SPY="(()=>{window.__rang=[];const p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.__rang.push(this.title||'his voice');return p.call(this)}})()"
BUBBLES="[...document.querySelectorAll('.bubble')].reduce((a,e)=>(a[e.what==='star'?0:e.what?1:2]++,a),[0,0,0])"          # stars, stickers, plain
WHERE="(()=>{const e=[...document.querySelectorAll('.bubble:not(.gone)')].find(e=>e.what==='star');if(!e)return null;const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()"
def made(n): t=int(time.time()*1000); return {'events':[{'type':'rep','id':'m','word':'ma','value':'manual','at':t-(n-k)*60000} for k in range(n)],'history':[],'targets':[],'ratings':{},'bank':[],'age':'4'}
SAID='Said it without recording'

@test('Star bubbles: one star and a chime for every try, nothing for a skipped rep, the same for every rating, and no stars in the sound check')
def _(b):
    ends=set()
    for r in('Clear','Almost','Needs help','Continue without rating'):
        with Ctx(b,init=[SPY]) as x:
            x.open('f')
            for k in range(3): x.btn(SAID); eq(x.p.evaluate(BUBBLES),[1,0,3+k],f'try {k+1}')
            eq(x.p.evaluate('__rang'),['try1','try2','try3'],'chimes'); x.btn(r,exact=True); eq(x.p.evaluate(BUBBLES),[0,0,9],'finish'); ends.add((x.p.evaluate('stars()'),tuple(x.p.evaluate('__rang')),x.p.inner_text('#app'))); eq(x.err,[],'console')
    eq(len(ends),1,'the reward does not depend on the rating')
    with Ctx(b,init=[SPY]) as x:
        x.open('f'); x.btn('Skip rep'); eq(x.p.locator('.sky').count(),0,'skip: no bubbles'); x.btn(SAID); x.btn('Skip rep'); eq(x.p.evaluate('[__rang,stars()]'),[['try2'],1],'one try, one star'); x.btn('Home'); eq(x.p.locator('.sky').count(),0,'gone on leaving')
        x.p.evaluate("check('f')"); x.btn(SAID); eq(x.p.evaluate('['+BUBBLES+',__rang.at(-1),stars()]'),[[0,0,4],'try1',1],'sound check: bubbles, no star'); eq(x.p.locator('.purse').count(),0,'no total'); eq(x.p.evaluate("getComputedStyle(document.querySelector('.rep.done'),'::after').content"),'none','no star on the pill'); eq(x.err,[],'console')

@test('Star bubbles: a finger pops them, the star flies to his total, the ones he leaves pop without a sound, and the screen clears')
def _(b):
    with Ctx(b,init=[SPY],store=made(41),has_touch=True,h=659) as x:
        total="document.querySelector('.purse')?.innerText"; x.open('sh'); x.btn(SAID); x.p.wait_for_timeout(700); eq(x.p.evaluate(total),'41','before'); x.p.touchscreen.tap(*x.p.evaluate(WHERE)); x.p.wait_for_function(total+"==='42'",timeout=3000); g=x.p.evaluate('__rang'); eq((len(g),g[0],g[1][:3],g[2]),(3,'try1','pop','ting'),'sounds')
        x.p.wait_for_function("!document.querySelector('.sky')",timeout=12000); eq(len(x.p.evaluate('__rang')),3,'the others pop silently'); x.btn(SAID); x.p.wait_for_function(total+"==='43'",timeout=9000); eq((x.p.evaluate('__rang.slice(3)'),x.p.evaluate('stars()')),(['try2'],43),'a star left alone still arrives, without a sound')
        [x.btn(SAID) for _ in range(1)]; x.btn('Almost',exact=True); [x.p.evaluate("silly('f','fa')") or [x.btn(SAID) for _ in range(3)] for _ in range(3)]; x.p.wait_for_function("!document.querySelector('.sky')",timeout=12000); eq(x.p.evaluate('stars()'),len(x.data()['events'])-1,'fast tapping: every try counted once'); eq(x.err,[],'console')
    strict="(()=>{window.__rang=[];const p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){const e=window.event?window.event.type:'none';window.__rang.push(this.title.replace(/\\d/,'')+' '+e);return e==='pointerdown'?Promise.reject(new DOMException('no','NotAllowedError')):p.call(this)}})()"
    with Ctx(b,init=[strict],has_touch=True,h=659) as x: x.open('sh'); x.btn(SAID); x.p.wait_for_timeout(700); x.p.touchscreen.tap(*x.p.evaluate(WHERE)); x.p.wait_for_timeout(200); eq(x.p.evaluate('__rang.slice(1,3)'),['pop pointerdown','pop touchend'],'a phone that refuses sound on touch gets it when the finger lifts'); eq(x.err,[],'console')

@test('Star bubbles: one in front of a button takes the tap, however long the press; the button behind it is never pressed')
def _(b):
    with Ctx(b,init=[VOICE],has_touch=True,h=659) as x:
        x.open('f'); x.btn(SAID); x.p.wait_for_timeout(900); at=x.p.evaluate("""(()=>{const r=[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Hear it')).getBoundingClientRect(),c=[r.left+r.width/2,r.top+r.height/2];document.querySelectorAll('.bubble').forEach(e=>{e.style.animation='none';e.style.width=e.style.height='80px';e.style.left=c[0]-40+'px';e.style.top=c[1]-40+'px'});return c})()""")
        for left in(3,2,1): x.p.touchscreen.tap(*at); x.p.wait_for_timeout(350); eq((x.p.locator('.bubble').count(),x.p.evaluate('__spoken')),(left,[]),'tap')
        if KIND=='chromium':
            c=x.c.new_cdp_session(x.p); c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':at[0],'y':at[1]}]}); x.p.wait_for_timeout(600); c.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); x.p.wait_for_timeout(200); eq((x.p.locator('.bubble').count(),x.p.evaluate('__spoken')),(0,[]),'long press')
        else: x.p.touchscreen.tap(*at); x.p.wait_for_timeout(350)
        x.p.touchscreen.tap(*at); x.p.wait_for_function("__spoken.length===1",timeout=2000); eq(x.p.evaluate('__spoken'),['fa'],'with no bubble the button works')

@test('His voice comes first: recording clears the bubbles, and nothing sounds while he records, listens back or hears a word')
def _(b):
    with Ctx(b,init=[SPY,VOICE]) as x:
        on="Object.values(players).filter(a=>!a.paused).map(a=>a.title)"; ring="(__rang.length=0,ring('pop1'),__rang.length)"; x.open('f'); x.rec(); x.btn('Next repetition'); eq(x.p.evaluate(on),['try1'],'chime playing'); x.p.click('#record'); x.p.wait_for_function("document.getElementById('record').classList.contains('recording')"); eq((x.p.locator('.sky').count(),x.p.evaluate(on),x.p.evaluate(ring)),(0,[],0),'while he records'); x.p.wait_for_timeout(1500); x.p.click('#record'); x.p.wait_for_function("!document.getElementById('play').disabled")
        x.p.click('#play'); x.p.wait_for_function("!document.getElementById('audio').paused"); eq(x.p.evaluate(ring),0,'while he listens back'); x.p.wait_for_function("document.getElementById('audio').paused",timeout=9000); eq(x.p.evaluate(ring),1,'afterwards sounds work again')
        x.btn('Next repetition'); x.btn('Hear it'); eq((x.p.evaluate(on),x.p.evaluate(ring)),([],0),'while a word is said'); x.p.evaluate('talking=0'); x.rec(1500); x.p.click('#play'); x.p.wait_for_function("!document.getElementById('audio').paused"); x.p.evaluate('__rang.length=0'); x.btn('Finish set'); eq((x.p.evaluate('__rang'),x.p.evaluate(BUBBLES),x.p.evaluate("document.getElementById('audio').paused")),([],[1,0,5],False),'last try rated while listening: bubbles, no chime, playback goes on'); eq(x.err,[],'console')

@test('Stars and stickers: the total is every practice try ever saved, ten make a sticker, stickers say their names, and a backup carries them')
def _(b):
    st=made(8); st['history']=[{'day':'12/1/2026','attempts':14,'tracked':False}]; seen="[...document.querySelectorAll('.peek i')].map(i=>i.textContent)"
    with Ctx(b,store=st,init=[SPY,VOICE]) as x:
        eq((x.p.locator('.shelf').get_attribute('aria-label'),x.p.evaluate(seen),x.p.locator('.shelf .on').count()),('My stickers. 22 stars. Next one in 8 stars',['🚀','🦈','?'],2),'Home'); x.p.click('.shelf'); eq((x.p.locator('.book button').all_inner_texts(),x.p.locator('.slot').count()),(['🚀\nrocket','🦈\nshark'],10),'My stickers'); x.btn('shark'); eq(x.p.evaluate('__spoken'),['shark'],'says its name'); x.p.evaluate('talking=0'); x.btn('Home')
        x.open('m'); [x.btn(SAID) for _ in range(3)]; x.btn('Clear',exact=True); ok('New sticker' not in x.p.inner_text('#app'),'25: none yet'); [x.p.evaluate("explore('m','moo')") or [x.btn(SAID) for _ in range(3)] for _ in range(1)]; x.p.evaluate('__rang.length=0'); x.btn('Clear',exact=True); x.p.evaluate("explore('m','mee')"); x.btn(SAID); eq(x.p.evaluate(BUBBLES),[1,0,3],'29'); x.btn(SAID); eq(x.p.evaluate('['+BUBBLES+',__rang.at(-1)]'),[[1,1,4],'sticker'],'30: a sticker bubble'); x.btn('End for today'); eq(x.p.locator('.got').all_inner_texts(),['🦁\nNew sticker: lion!'],'finish'); eq(x.p.evaluate(seen),['🚀','🦈','🦁','?'],'and in his collection'); x.p.evaluate("explore('m','mee')"); x.btn(SAID); x.btn('End for today'); eq(x.p.locator('.got').count(),0,'shown once')
        x.btn('Home'); x.btn('Progress')
        with x.p.expect_download() as d: x.btn('Export')
        with Ctx(b) as y: ok(y.p.locator('.shelf').count()==0,'a new phone starts empty'); y.btn('Progress'); y.p.on('dialog',lambda q:q.accept()); y.p.set_input_files('input[type=file]',d.value.path()); y.p.wait_for_function("document.getElementById('status').textContent==='Progress restored.'"); eq(y.p.evaluate('stars()'),x.p.evaluate('stars()'),'same total')
        eq(x.err,[],'console')
    for n,gone,first in((470,1,'🚀\nrocket'),(480,0,'🚀\nrocket'),(499,0,'🚀\nrocket ×2')):
        with Ctx(b,store=made(n)) as x: x.p.evaluate("nav('stickers')"); eq((x.p.locator('.slot').count(),x.p.locator('.book button').first.inner_text(),x.p.locator('.book').locator('> *').count()),(gone,first,48),f'{n} stars')

@test('Sounds off: silent, remembered, bubbles stay, and saved progress is not touched')
def _(b):
    with Ctx(b,init=[SPY]) as x:
        x.open('f'); before=x.data(); x.p.click('#bell'); eq((x.p.inner_text('#bell'),x.p.locator('#bell').get_attribute('aria-pressed'),x.data()==before),('🔕','false',True),'off'); [x.btn(SAID) for _ in range(3)]; eq((x.p.evaluate('__rang'),x.p.evaluate(BUBBLES)),([],[1,0,5]),'silent, with bubbles'); x.btn('Clear',exact=True); eq(x.p.evaluate('__rang'),[],'silent finish'); x.p.reload(); x.open('f'); eq(x.p.inner_text('#bell'),'🔕','remembered'); x.p.click('#bell'); eq((x.p.inner_text('#bell'),x.p.evaluate('__rang')),('🔔',['try1']),'on again, with a sound to show it'); eq(set(x.p.evaluate('Object.keys(localStorage)')),{'mutter-v1','mutter-quiet'},'its own setting'); eq(x.err,[],'console')

@test('Star bubbles with motion turned off: they stay still and fade, nothing flies, the total still counts')
def _(b):
    with Ctx(b,reduced_motion='reduce',store=made(21),has_touch=True,h=659) as x:
        x.open('f'); x.btn(SAID); eq(x.p.evaluate("[...new Set([...document.querySelectorAll('.bubble,.bubble u,.bubble b,.purse')].map(e=>getComputedStyle(e).animationName))].sort()"),['linger','none'],'still'); x.p.wait_for_timeout(1200); a=x.p.evaluate(WHERE); x.p.wait_for_timeout(300); eq(x.p.evaluate(WHERE),a,'does not move'); x.p.touchscreen.tap(*a); eq((x.p.inner_text('.purse'),x.p.locator('.fly,.drop').count()),('22',0),'counted at once, nothing flies'); x.p.wait_for_function("!document.querySelector('.sky')",timeout=12000); eq(x.err,[],'console')

@test('Stars, stickers and bubbles fit: Home, the collection, the card and the finish at five sizes, all 48 sticker names')
def _(b):
    for w,h in((320,568),(393,659),(740,360),(768,1024),(1280,800)):
        with Ctx(b,w=w,h=h,store=made(489)) as x:
            wide="document.documentElement.scrollWidth<=innerWidth"; ok(x.p.evaluate(wide),f'Home {w}'); ok(x.p.evaluate("(()=>{const a=document.querySelector('.sum'),r=document.createRange();r.selectNodeContents(a);return r.getBoundingClientRect().right<=document.querySelector('.peek').getBoundingClientRect().left+1&&document.querySelector('.peek').scrollWidth<=document.querySelector('.peek').clientWidth+1})()"),f'total and stickers side by side {w}')
            x.p.evaluate("nav('stickers')"); eq(x.p.evaluate("[...document.querySelectorAll('.book button')].filter(b=>{const r=b.getBoundingClientRect(),t=b.lastChild.getBoundingClientRect();return t.left<r.left+1||t.right>r.right-1||t.height>34}).map(b=>b.textContent)"),[],f'names {w}'); eq(x.p.locator('.book button').count(),48,'all'); ok(x.p.evaluate(wide),f'stickers {w}')
            x.open('f'); x.btn(SAID); inside="[...document.querySelectorAll('.bubble,.purse,.reveal')].filter(e=>{const r=e.getBoundingClientRect();return r.left<0||r.right>innerWidth||r.top<-1||r.bottom>innerHeight+9}).map(e=>e.className+JSON.stringify(e.getBoundingClientRect()))"; eq(x.p.evaluate(BUBBLES),[1,1,3],'490: star and sticker'); [eq(x.p.evaluate(inside),[],f'bubbles {w}') or x.p.wait_for_timeout(500) for _ in range(3)]
            x.p.evaluate("(()=>{const e=[...document.querySelectorAll('.bubble')].find(e=>e.what&&e.what!=='star');burst(sky,e,true)})()"); x.p.wait_for_timeout(700); eq(x.p.evaluate(inside),[],f'sticker shown whole {w}'); x.btn('End for today'); x.p.wait_for_timeout(300); ok(x.p.evaluate(wide),f'finish {w}'); eq(x.err,[],'console')

@test('Each new word and the finish start in view with the buttons in reach; the mouth comes back into view after a try')
def _(b):
    with Ctx(b,w=393,h=659) as x:
        top="(s=>document.querySelector(s).getBoundingClientRect().top)"; x.p.evaluate("go('practice',D.slice(0,3).map(d=>item(d,d.syll[0])))"); x.p.evaluate('scrollTo(0,340)')
        for _ in range(3): x.btn(SAID)
        x.btn('Clear',exact=True); y=x.p.evaluate(top+"('.word')"); ok(0<=y<=12,f'next word at {y}'); ok(x.p.evaluate("document.querySelector('#advance button').getBoundingClientRect().bottom<=innerHeight"),'Next repetition in reach')
        x.p.evaluate('scrollTo(0,120)'); [x.p.evaluate("advanceRep('manual')") for _ in range(3)]; x.p.evaluate("next('clear')"); eq(x.p.evaluate('scrollY'),120,'left alone when the word is already in view'); x.p.evaluate('scrollTo(0,400)'); [x.p.evaluate("advanceRep('manual')") for _ in range(3)]; x.p.wait_for_timeout(800); x.p.evaluate("next('clear')"); y=x.p.evaluate(top+"('.panel')"); ok(0<=y<=12,f'finish at {y}')
        for gap in(0,40,90,160): x.p.evaluate("explore('m','ma')"); x.p.evaluate('scrollTo(0,9999)'); [x.p.evaluate("advanceRep('manual')") for _ in range(3)]; x.p.wait_for_timeout(gap); x.p.evaluate("next('clear')"); x.p.wait_for_timeout(700); y=x.p.evaluate(top+"('.panel')"); ok(0<=y<=100,f'rated {gap} ms after the last try, while the page still slides: finish at {y}, top never hidden')
        x.p.evaluate('scrollTo(0,300)'); x.p.evaluate("nav('coach')"); eq(x.p.evaluate('scrollY'),0,'other screens start at the top')
        for go in("explore('f','fa')","explore('blends','play')","silly('sh','sha')","check('l')"):
            x.p.evaluate(go); x.p.evaluate('scrollTo(0,9999)'); x.p.evaluate("advanceRep('manual')"); x.p.wait_for_timeout(1100); g=x.p.evaluate("(()=>{const y=s=>document.querySelector(s).getBoundingClientRect();return {mouth:y('#models').top,buttons:y('#advance').bottom-innerHeight,low:Math.max(...[...document.querySelectorAll('.bubble')].map(e=>e.getBoundingClientRect().bottom))-y('.panel .row').top}})()"); ok(g['buttons']<=0,f'{go}: buttons stay {g}'); ok(g['mouth']>=0 or g['buttons']>-10,f'{go}: mouth back in view as far as possible {g}'); ok(g['low']<=2 or 'blends' in go,f'{go}: bubbles stay above the buttons {g}')

@test('Silly phrases put his focus sounds first')
def _(b):
    with Ctx(b,store={'targets':['l','vowels','gone'],'events':[],'history':[],'ratings':{},'bank':[],'age':'4'}) as x: x.btn('Silly phrases'); eq(x.p.locator('.grid').first.locator('button').all_inner_texts(),['L','AH','EE','OO'],'focus'); eq(x.p.locator('.grid').nth(1).locator('button').count(),30,'all'); x.p.locator('.grid button').first.click(); eq(x.p.evaluate('q[0].id'),'l','opens L')
    with Ctx(b,store={'targets':['gone'],'events':[],'history':[],'ratings':{},'bank':[],'age':'4'}) as x: x.btn('Silly phrases'); eq(x.p.locator('.grid').count(),1,'unknown targets make no empty section')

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
        b=p.chromium.launch(args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required']) if KIND=='chromium' else getattr(p,KIND).launch(); v=b.version
        for n,f in T:
            if only and only.lower() not in n.lower(): continue
            if KIND!='chromium' and n.startswith(FAKE): continue
            t=time.time()
            try: note=f(b); res.append((True,n,note))
            except Exception as e: res.append((False,n,(str(e) or repr(e)).split('\n')[0][:400])); traceback.print_exc() if os.environ.get('TRACE') else None
            print(('PASS ' if res[-1][0] else 'FAIL ')+n+(f'  [{res[-1][2]}]' if res[-1][2] else '')+f'  {time.time()-t:.1f}s',flush=True)
        if SHOTS:
            for i in('home','f','l','s','th','m','r','stop','oo','phrases','phrase','finish'):
                with Ctx(b,device_scale_factor=2) as x:
                    if i=='stop': x.open('blends',1)
                    elif i=='oo': x.open('vowels',2)
                    elif i=='phrases': x.btn('Silly phrases')
                    elif i=='phrase': x.p.evaluate("silly('sh','shah')")
                    elif i=='finish': x.p.evaluate("silly('sh','');for(let c=0;c<3;c++){for(let k=0;k<3;k++)advanceRep('manual');next('clear')}")
                    elif i!='home': x.open(i)
                    if i!='home': x.ready(); x.p.wait_for_timeout(1500)
                    else: x.p.wait_for_function("document.querySelector('.intro img').complete")
                    x.p.screenshot(path=str(SHOTS/f'{i}.png'))
        b.close()
    bad=[r for r in res if not r[0]]; print(f'\n{len(res)-len(bad)} of {len(res)} passed · {KIND.title()} {v} · {time.time()-t0:.0f}s'); sys.exit(bool(bad))
