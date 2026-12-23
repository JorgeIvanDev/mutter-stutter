"""Step 2. Timelines -> one looping animated WebP + one still per sound, plus render-report.json.
usage: python render.py [ids...]          OUT=folder changes where files go (default: ./out)"""
import sys,os,json,hashlib; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cv2,numpy as np
from PIL import Image
from front import Front
from side import Side,mix,P
from poses import TARGET as T
cv2.setNumThreads(1)
OUT=os.environ.get('OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'); os.makedirs(OUT,exist_ok=True)
A,B=38,424; FX=(97,497); SX=(88,488); GAP=12; RAD=34
F=lambda drop=0.,wide=1.,tall=1.,amt=0.:dict(drop=float(drop),wide=float(wide),tall=float(tall),amt=float(amt))
V=lambda base,**k:dict(T[base],**k)
TON=dict(B=T['REST']['B'],D1=T['REST']['D1'],D2=T['REST']['D2'],D3=T['REST']['D3'],T=T['REST']['T'],tr=9.,thin=0.)      # relaxed tongue
rest=lambda t,jaw,**k:dict(T[t],jaw=jaw,**TON,**k)                                                                      # same lips as the target, tongue relaxed
rd=P(jaw=1.5,pu=4.,pl=4.,up=2.,dn=2.,D1=(220,290),D2=(268,277),D3=(310,286),T=(344,301))
def two(art,tg,f0,s0,f1,s1,cue,hold=1.45): return (art,tg,[(.42,.35,f0,s0,None),(.46,hold,f1,s1,cue)],1)
def stop(art,tg,f0,s0,f1,s1,f2,s2,cue): return (art,tg,[(.42,.30,f0,s0,None),(.42,.95,f1,s1,None),(.10,.45,f2,s2,cue)],1)
lipo=dict(up=2.,dn=2.)
# id: (front painting, tongue mode, [(move s, hold s, front, side, cue)], index of the still). The last key leads back into the first, so every loop closes on itself.
SND={
'f':two('F',None,F(13),rest('F',6.1,)|dict(fv=0.),F(),T['F'],'air'),
'l':two('L','up',F(-5,amt=.05),rest('L',4.0),F(-5,amt=1),T['L'],'buzz',1.6),
's':two('S',None,F(13),rest('S',3.8),F(),T['S'],'air'),
'th':two('S','out',F(15,amt=0.),rest('TH',5.1),F(17,amt=1),T['TH'],'air',1.6),
'm':two('M',None,F(11),rest('M',2.6)|lipo,F(),T['M'],'nose'),
'p':stop('P',None,F(8),rest('P',2.2)|lipo,F(),T['P'],F(9),V('P',jaw=2.5)|lipo,'burst'),
'b':stop('B',None,F(10),rest('P',2.4)|lipo,F(),T['P'],F(11),V('P',jaw=2.6)|lipo,'buzz'),
'n':two('L','up',F(-12,amt=.05),rest('N',2.4),F(-12,amt=1),T['N'],'nose'),
't':stop('L','up',F(-12,amt=.05),rest('T',2.4),F(-12,amt=1),T['T'],F(-12,amt=.35),rest('T',2.6),'burst'),
'd':stop('L','up',F(-12,amt=.05),rest('T',2.4),F(-12,amt=1),T['T'],F(-12,amt=.35),rest('T',2.6),'buzz'),
'k':stop('K',None,F(-11),rest('K',1.2),F(-3),T['K'],F(0),V('H',jaw=3.6),'burst'),
'g':stop('G',None,F(-11),rest('K',1.2),F(-3),T['K'],F(0),V('H',jaw=3.6),'buzz'),
'h':two('H',None,F(-13),rest('H',1.6),F(),T['H'],'air'),
'w':('W',None,[(.40,.95,F(),T['OO'],None),(.38,.55,F(0,1.36,.86),rd,'buzz')],0),
'y':('EE',None,[(.40,.95,F(0,.93),T['Y'],None),(.38,.55,F(0,.84),rest('Y',2.0),'buzz')],0),
'ng':two('K',None,F(-2),rest('NG',3.2),F(-8),T['NG'],'nose'),
'z':two('Z',None,F(13),rest('S',3.8),F(),T['S'],'buzz'),
'sh':two('SH',None,F(0,1.30,.88),rd,F(),T['SH'],'air'),
'ch':stop('SH',None,F(0,1.30,.88),rd,F(0,1.05),T['CH'],F(),T['SH'],'air'),
'j':stop('ZH',None,F(0,1.30,.88),rd,F(0,1.05),T['CH'],F(),T['SH'],'buzz'),
'v':two('V',None,F(13),rest('F',6.1)|dict(fv=0.),F(),T['F'],'buzz'),
'r':('SH',None,[(.50,1.15,F(0,1.28,.90),T['R'],'buzz'),(.50,.30,F(0,1.34,.86),rd,None),(.50,1.15,F(0,1.28,.90),T['R2'],'buzz'),(.50,.30,F(0,1.34,.86),rd,None)],0),
'dh':two('Z','out',F(13,amt=0.),rest('TH',4.8),F(15,amt=1),T['TH'],'buzz',1.6),
'zh':two('ZH',None,F(0,1.30,.88),rd,F(),T['SH'],'buzz'),
'ah':two('AH',None,F(-20),rest('AH',3.2),F(),T['AH'],'buzz'),
'ee':two('EE',None,F(0,.86),rest('EE',2.0),F(),T['EE'],'buzz'),
'oo':two('OO',None,F(0,1.34,.86),rd,F(),T['OO'],'buzz'),
}
LIME=(40,232,204); INK=(52,30,14)
def cue(im,kind,ph,lx):
    """air and voice marks in the artwork's own lime + ink style; ph 0..1 is one pulse"""
    if not kind: return im
    q=3; x0,y0,w,h=396,196,92,150; pat=cv2.resize(im[y0:y0+h,x0:x0+w],None,fx=q,fy=q,interpolation=cv2.INTER_CUBIC).astype(np.uint8); lay=pat.copy(); al=min(1.,np.sin(np.pi*np.clip(ph,0,1))*1.7)
    def stroke(P_,t):
        p=np.array([(int(round((x-x0)*q*16)),int(round((y-y0)*q*16))) for x,y in P_],np.int32)
        cv2.polylines(lay,[p],False,INK,int(round((t+4)*q)),cv2.LINE_AA,4); strokes.append((p,int(round(t*q))))
    strokes=[]
    if kind in('air','burst'):
        g=(6 if kind=='air' else 10)*ph; X=min(lx+13,440)
        for an,ln in((-27,20),(0,25),(27,20)): a=np.radians(an); cx,cy=X+g*np.cos(a),288+an*.60+g*np.sin(a); stroke([(cx,cy),(cx+ln*np.cos(a),cy+ln*np.sin(a))],6.)
    elif kind=='buzz':
        al=1.; X=min(lx+13,436)
        for yy in(275,300): stroke([(X+x,yy+5.*np.sin(x/38*3*np.pi+ph*2*np.pi)) for x in np.linspace(0,38,32)],5.)
    elif kind=='nose':
        g=7*ph
        for an,ln in((6,18),(41,22),(76,18)): a=np.radians(an); cx,cy=421+(15+g)*np.cos(a),212+(15+g)*np.sin(a); stroke([(cx,cy),(cx+ln*np.cos(a),cy+ln*np.sin(a))],5.4)
    for p,t in strokes: cv2.polylines(lay,[p],False,LIME,t,cv2.LINE_AA,4)
    pat=cv2.addWeighted(lay,al,pat,1-al,0); im=im.copy(); im[y0:y0+h,x0:x0+w]=cv2.resize(pat,(w,h),interpolation=cv2.INTER_AREA); return im
def rr(w,h,r):
    m=np.zeros((h*4,w*4),np.uint8); r*=4; W_,H_=w*4,h*4; cv2.rectangle(m,(r,0),(W_-r-1,H_-1),255,-1); cv2.rectangle(m,(0,r),(W_-1,H_-r-1),255,-1)
    for c in((r,r),(W_-r-1,r),(r,H_-r-1),(W_-r-1,H_-r-1)): cv2.circle(m,c,r,255,-1)
    return cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA)
FW,SW,HH=FX[1]-FX[0],SX[1]-SX[0],B-A; AL=np.zeros((HH,FW+GAP+SW),np.uint8); AL[:,:FW]=rr(FW,HH,RAD); AL[:,FW+GAP:]=rr(SW,HH,RAD)
def comp(f,s):
    c=np.zeros((HH,FW+GAP+SW,4),np.uint8); c[:,:FW,:3]=f[A:B,FX[0]:FX[1]]; c[:,FW+GAP:,:3]=s[A:B,SX[0]:SX[1]]; c[...,3]=AL
    c=cv2.cvtColor(c,cv2.COLOR_BGRA2RGBA); c[AL==0]=0; return Image.fromarray(c)
ease=lambda t:t*t*t*(t*(6*t-15)+10)
def build(id_,sd):
    name,tg,keys,still=SND[id_]; fr=Front(name); frames=[];dur=[];st=None
    f=lambda p:fr.render(p['drop'],p['wide'],p['tall'],tg,p['amt']).astype(np.uint8)
    for i,(mv,hold,fs,sp,cu) in enumerate(keys):
        pf,ps=keys[i-1][2],keys[i-1][3]; m=max(2,round(mv/.045))
        for k in range(1,m):
            t=ease(k/m); frames.append(comp(f({q:pf[q]*(1-t)+fs[q]*t for q in fs}),sd.frame(mix(ps,sp,t)).astype(np.uint8))); dur.append(round(mv*1000/m))
        a=f(fs); b=sd.frame(sp).astype(np.uint8); lx=max(408+sp['pu'],(sp['T'][0] if sp['T'][0]>380 else 0)+6)
        if cu:
            cyc=max(1,round(hold/.62)); n=6
            for c in range(cyc):
                for k in range(n): frames.append(comp(a,cue(b,cu,(k+.5)/n,lx))); dur.append(round(hold*1000/(cyc*n)))
        else: frames.append(comp(a,b)); dur.append(round(hold*1000)+round(mv*1000/m))
        if i==still: st=comp(a,cue(b,cu,.5,lx) if cu else b)
    p=f'{OUT}/mouth-{id_}.webp'; frames[0].save(p,save_all=True,append_images=frames[1:],duration=dur,loop=0,quality=82,method=4,minimize_size=False,allow_mixed=False)
    q=f'{OUT}/mouth-{id_}-still.webp'; st.save(q,quality=86,method=6)
    im=Image.open(p); d=lambda x:hashlib.sha256(open(x,'rb').read()).hexdigest()
    return dict(id=id_,file=os.path.basename(p),still=os.path.basename(q),frames=im.n_frames,loop=im.info.get('loop'),duration_ms=sum(dur),width=im.width,height=im.height,bytes=os.path.getsize(p),still_bytes=os.path.getsize(q),sha256=d(p),still_sha256=d(q),front_painting=name,poses=len(keys))
def job(i):
    global _s
    if '_s' not in globals(): _s=Side()
    return build(i,_s)
if __name__=='__main__':
    from multiprocessing import Pool
    ids=sys.argv[1:] or list(SND)
    with Pool(2) as po: res=po.map(job,ids,1)
    mp=f'{OUT}/render-report.json'; old={r['id']:r for r in json.load(open(mp))} if os.path.exists(mp) else {}
    old.update({r['id']:r for r in res}); json.dump([old[k] for k in SND if k in old],open(mp,'w'),indent=1)
    for r in res: print(r['id'],r['frames'],'loop',r['loop'],r['duration_ms'],'ms',r['bytes']//1024,'KB still',r['still_bytes']//1024,'KB')
