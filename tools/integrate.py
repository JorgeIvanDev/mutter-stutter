#!/usr/bin/env python3
"""Mutter Stutter V0.9.1 -> V0.9.2: replace the drawn mouths with the painted, looping ones.

usage: integrate.py BASELINE_DIR MOUTH_DIR HERO.webp OUTPUT_DIR
from this repository: python3 tools/integrate.py V0.9.1_FOLDER mouth/v1 mouth/v1/hero.webp OUTPUT_DIR

This is a record of that one step. V0.9.3 and later are ordinary commits on top of it, so do not run it over the current index.html.

Every edit is an exact-match replacement that must hit exactly once; otherwise the script stops and writes nothing.
Recording, playback, reps, ratings, progress, planner, backup and sync-lab code is not touched."""
import hashlib,json,re,shutil,sys
from pathlib import Path
base,mouth,hero,out=map(Path,sys.argv[1:5])
h=(base/'index.html').read_text(encoding='utf-8')
end=h.lower().rfind('</html>')
if end<0: sys.exit('STOP: no </html>')
h=h[:end+7]+'\n'                                                        # drops anything Vercel injected after </html>
if 'V0.9.1' not in h: sys.exit('STOP: this is not V0.9.1')
if out.resolve()==base.resolve(): sys.exit('STOP: output must differ from baseline')
log=[]
def sub(what,old,new):
    global h
    n=h.count(old)
    if n!=1: sys.exit(f'STOP: "{what}" matched {n} times, expected 1')
    h=h.replace(old,new); log.append(what)
def cut(what,start,stop,new=''):
    """replace from the start of `start` up to (not including) `stop`"""
    global h
    if h.count(start)!=1: sys.exit(f'STOP: "{what}" start matched {h.count(start)} times')
    a=h.index(start); b=h.find(stop,a)
    if b<0: sys.exit(f'STOP: "{what}" has no end')
    h=h[:a]+new+h[b:]; log.append(what)

# 1 ---- the drawn (vector) faces go away
cut('remove front() and side() drawings','function front(p){const shapes={','const coachKinds=')
cut('remove coachKinds','const coachKinds=','const coachWords=')
cut('remove coachLabels, toothRow, face06, side06, coachFace, coachSide','const coachLabels=','function exampleAudio(){')

# 2 ---- painted loops in the same place on the same card
NEW='''// Painted mouth loops. Each file is one looping animated WebP: face on the left, cut-away on the right.
// Folder is versioned: publish changed art as mouth/v2/, never overwrite v1 (it is cached for a year).
const MOUTH='mouth/v1/mouth-';
const mouthIds=new Set(%s);
const vowelLoop={open:'ah',s:'ee',round:'oo'}, blendLoops={play:['p','l'],stop:['s','t'],flag:['f','l']};
const mouthNote={r:'R has more than one good tongue shape, such as tongue bunched up or tongue tip up. Either can be right.',blends:'Two mouth shapes, one after the other. Say them close together.'};
function mouthLoops(m,prompt){return m.id==='vowels'?[vowelLoop[m.place]].filter(Boolean):m.id==='blends'?blendLoops[prompt]||[]:mouthIds.has(m.id)?[m.id]:[]}
function inlineCoach(m,prompt){
 const ids=mouthLoops(m,prompt);if(!ids.length)return '';
 return '<div class="inline-coach">'+ids.map((id,n)=>{const d=D.find(x=>x.id===id),name=d?d.label:id.toUpperCase();return (ids.length>1?'<p class="coach-step">'+(n?'Then ':'First ')+esc(name)+'</p>':'')+'<picture><source media="(prefers-reduced-motion: reduce)" srcset="'+MOUTH+id+'-still.webp"><img class="loop-coach" src="'+MOUTH+id+'.webp" style="background-image:url('+MOUTH+id+'-still.webp)" alt="Mouth for '+esc(name)+', front and side. '+esc((d||m).kid)+'" width="%d" height="%d" decoding="async"></picture>'}).join('')+'<div class="coach-labels"><span>LOOK AT MY FACE</span><span>LOOK INSIDE</span></div></div>';
}
'''
rr=mouth/'render-report.json'; rep=json.loads(rr.read_text()) if rr.exists() else json.loads((mouth/'manifest.json').read_text())['files']; ids=[r['id'] for r in rep]; W,Hh=rep[0]['width'],rep[0]['height']
if len({(r['width'],r['height']) for r in rep})!=1 or any(r['loop']!=0 for r in rep): sys.exit('STOP: loops must share one size and loop forever')
VOWELS={'ah','ee','oo'}; sounds=re.findall(r"^\['([a-z]+)','",h,re.M); need=set(sounds)-{'vowels','blends'}
if need!=set(ids)-VOWELS or not VOWELS<=set(ids): sys.exit(f'STOP: sound list and loops differ: {need^(set(ids)-VOWELS)}')
cut('inlineCoach(): painted loop instead of drawings','function inlineCoach(m){','function showVisual(){',NEW%(json.dumps([i for i in ids if i not in VOWELS],separators=(',',':')),W,Hh))
sub('showVisual(): R and blends show their loops above the parent guidance',
    "(m.place==='varies'?'<p class=\"cue\">'+esc(m.kid)+'</p><p>'+esc(m.cue)+'</p>':inlineCoach(m)+",
    "(m.place==='varies'?inlineCoach(m,v.prompt)+'<p class=\"cue\">'+esc(m.kid)+'</p><p>'+esc(m.cue)+(mouthNote[m.id]&&mouthLoops(m,v.prompt).length?' '+esc(mouthNote[m.id]):'')+'</p>':inlineCoach(m,v.prompt)+")

# 3 ---- home screen character
sub('home: the painted boy instead of the drawn face',"<div class=\"intro\">'+front('closed')+'<div>","<div class=\"intro\"><img src=\"mouth/v1/hero.webp\" alt=\"\" width=\"300\" height=\"343\"><div>")

# 4 ---- Mouth coach reaches every mouth shape: AH, EE, OO and all three blends (others: one card, as before)
sub('Mouth coach: vowels and blends open three cards',
    "'<button onclick=\"go(\\'practice\\',[item(D.find(x=>x.id===\\''+d.id+'\\'),D.find(x=>x.id===\\''+d.id+'\\').syll[0])])\">'","'<button onclick=\"explore(\\''+d.id+'\\')\">'")
sub('explore()',"function daily(){","function explore(id){let d=D.find(x=>x.id===id);go('practice',(id==='vowels'||id==='blends'?d.syll:d.syll.slice(0,1)).map(p=>item(d,p)))}\nfunction daily(){")

# 5 ---- bug: leaving the app for a moment wiped half-typed words in My Words (every screen was rebuilt)
sub('visibilitychange rebuilds only the practice card',"if(document.hidden){stop();render()}","if(document.hidden){stop();if(mode==='practice'||mode==='check')render()}")

# 6 ---- styles: new card styles in, styles only the drawings and old prototypes used out
sub('css: home image','.intro svg{width:95px;flex:none}','.intro img{width:95px;height:auto;flex:none}')
sub('css: V0.9.1 home title ran off small phones (320-375 px)','@media(max-width:360px){.panel{padding:12px}','@media(max-width:380px){.intro{gap:10px}.intro h1{font-size:33px}}@media(max-width:360px){.intro img{width:84px}.intro h1{font-size:27px;letter-spacing:-1.2px}.panel{padding:12px}')
sub('css: drawing grid out','.visuals{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}.visual{background:#152532;border:1px solid #476271;border-radius:16px;overflow:hidden;min-width:0}.visual svg{width:100%;height:auto;display:block}.visual strong{display:block;text-align:center;font-size:12px;padding:8px;background:#29404b}','')
sub('css: drawing label out','.word{font-size:38px}.visual strong{font-size:10px}}','.word{font-size:38px}}')
sub('css: drawing extras out','.visual strong{letter-spacing:.4px;color:#e9f4f1}.visual svg{aspect-ratio:240/222;object-fit:contain}@media(max-width:390px){.visual strong{font-size:11px;padding:7px 2px}}','')
cut('css: old motion prototype out','.motion-tools{display:grid','.visuals svg{')
sub('css: drawing svg out','.visuals svg{display:block;width:100%;height:auto}','')
sub('css: prototype hide rule out','.motion-tools,.motion-stage,.cute-demo{display:none!important}','')
sub('css: loop card','.inline-coach{overflow:hidden;background:#174859;border:1px solid #4b6975;border-radius:18px;margin:10px 0}.loop-coach{display:block;width:100%;height:auto;aspect-ratio:200/154;object-fit:contain}',
    '.inline-coach{overflow:hidden;background:#174859;border:1px solid #4b6975;border-radius:18px;margin:10px -8px;padding:6px 6px 0}.loop-coach{display:block;width:100%%;height:auto;aspect-ratio:%d/%d;background-size:100%% 100%%}.coach-step{margin:2px 0 6px;text-align:center;font-weight:850;color:#b8f46b}picture+.coach-step{margin-top:10px}#models details{margin:4px 0 16px}'%(W,Hh))
sub('css: label strip fits the padded card','background:#29404b;padding:8px;','background:#29404b;padding:8px;margin:6px -6px 0;')

# 7 ---- version label
sub('version label','V0.9.1 · PREVIEW','V0.9.2 · PREVIEW')

for bad in('front(','side(','coachFace','coachSide','face06','side06','toothRow','coachKinds','coachLabels','<svg','mutter-m-loop','cute-','motion-'):
    if bad in h: sys.exit(f'STOP: leftover "{bad}"')
out.mkdir(parents=True,exist_ok=True); (out/'mouth/v1').mkdir(parents=True,exist_ok=True)
(out/'index.html').write_text(h,encoding='utf-8')
for f in base.iterdir():
    if f.is_file() and f.name!='index.html': shutil.copy2(f,out/f.name)
man=[]
for r in rep:
    for k,sk in(('file','sha256'),('still','still_sha256')):
        b=(mouth/r[k]).read_bytes()
        if hashlib.sha256(b).hexdigest()!=r[sk]: sys.exit(f'STOP: {r[k]} does not match the render report')
        (out/'mouth/v1'/r[k]).write_bytes(b)
    man.append(r)
shutil.copy2(hero,out/'mouth/v1/hero.webp')
used={i:[i] for i in ids if i not in VOWELS}|{'vowels':{'ah':['ah'],'ee':['ee'],'oo':['oo']},'blends':{'play':['p','l'],'stop':['s','t'],'flag':['f','l']}}
(out/'mouth/v1/manifest.json').write_text(json.dumps({'version':1,'size':[W,Hh],'format':'animated WebP, loop forever; -still.webp is shown for reduced motion and while loading','sounds':used,'files':man},indent=1)+'\n')
vj=base/'vercel.json'; vc=json.loads(vj.read_text()) if vj.exists() else {}
(out/'vercel.json').write_text(json.dumps(vc|{'headers':[{'source':'/mouth/v1/(.*)','headers':[{'key':'Cache-Control','value':'public, max-age=31536000, immutable'}]}]},indent=2)+'\n')
print(len(log),'edits;',len(ids),'loops; index.html',(base/'index.html').stat().st_size,'->',(out/'index.html').stat().st_size,'bytes')
for l in log: print('  -',l)
