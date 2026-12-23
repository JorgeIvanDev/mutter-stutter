"""Front view. A cut-out rig over the ORIGINAL painted art: lips and chin are warped, upper teeth stay fixed to
the skull, lower teeth and tongue ride the jaw. No crossfades; at a sound's target pose the lips are the artwork's own pixels."""
import cv2,numpy as np,os
from scipy.interpolate import PchipInterpolator as PI
R=os.path.dirname(os.path.abspath(__file__)); H,W=456,568
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)
# measured on each painting (2x panel px): corner L, corner R, upper lip inner edge, lower lip inner edge (None = lips closed)
C={
'L':((207.5,297.5),(384.5,299.5),[(220,293),(235,288.8),(250,286),(263,283.8),(270,283.3),(283,283.5),(296,284.2),(310,283.6),(322,283.3),(335,285),(345,287),(358,290.5),(370,294.5)],
     [(211,315),(217.5,327.5),(225,335.5),(232.5,340.5),(240,345),(250,350),(262.5,353.8),(280,356),(297.5,357),(320,355.5),(340,350),(352.5,343.5),(361,336),(370,327.5),(377.5,317)]),
'F':((201,284),(391,284),[(230,283),(262,282),(296,282),(330,282),(362,283)],[(212,291),(225,296),(250,302.5),(275,305.3),(296,306.2),(320,305.3),(345,302.5),(370,295.5),(382,290)]),
'V':((202,286),(388,285),[(240,284),(270,283),(295,284),(322,283),(352,284)],[(210,293),(220,298),(245,304.8),(270,307.5),(295,308.3),(322,307.3),(348,304),(370,296.5),(380,291)]),
'S':((200.5,285),(397,284.5),[(240,283),(262,281.3),(298,281),(330,281.2),(360,283)],[(207.5,294.5),(217.5,302.5),(230,307.5),(245,310.8),(262.5,312.6),(280,313.4),(298.8,313.8),(320,312.8),(340,310.8),(360,306.3),(375,301.3),(387.5,293.8)]),
'Z':((197.5,288.3),(391,288.8),[(235,287),(265,285),(294,286),(325,285),(355,287)],[(205,297.5),(216,306),(230,312),(245,316.3),(260,318.5),(277.5,319.5),(295,319.8),(315,319),(335,317),(355,312.5),(370,307.5),(381,300)]),
'EE':((194,281),(404,279),[(230,284.5),(265,288.4),(298,289.4),(330,288.4),(365,284.5)],[(199,293),(205,303.5),(213,311.5),(225,320),(250,331.5),(275,336.5),(298,337.4),(322,336.5),(348,330.5),(372,319.5),(385,310),(396,298)]),
'AH':((213.5,300),(381.5,300.5),[(215,292.5),(220,286.8),(230,281.3),(245,275),(260,270),(272.5,267.3),(297.5,267.5),(325,267.3),(340,270.8),(355,277),(367.5,283.8),(376,288.8),(380,295)],
      [(216,312),(221,327),(228,341),(236,352),(246,361),(258,368.5),(272,375.5),(285,379),(298,380.4),(312,379.2),(326,376),(338,370),(349,360),(358,349),(367,336),(375,321)]),
'K':((225,311.3),(370,311.3),[(235,303.8),(245,298),(255,294.5),(267.5,291),(282.5,289),(298.8,290.3),(313.8,289.3),(330,292),(345,297),(357.5,303)],[(230,319),(240,331.5),(250,340),(262,346.5),(280,350.8),(298,352.3),(316,350.8),(336,344.8),(348,337.5),(358,328),(365,319)]),
'G':((225,311.3),(372,310),[(242.5,301),(260,293.8),(280,289),(298.8,290.5),(316,289),(335,293.8),(355,302)],[(230,322.5),(242.5,336.5),(255,346.5),(270,354.5),(287.5,358),(300,359),(315,357.6),(332.5,351.5),(347.5,341.5),(360,330),(368.8,318.8)]),
'H':((226.3,308.3),(373.8,308.8),[(235,302),(245,296),(257.5,292),(272.5,288.3),(285,287.3),(300,289),(317.5,287.3),(335,290.8),(350,295.5),(362.5,301.3)],[(230,317.5),(237.5,328.8),(247.5,338.8),(260,349.5),(272.5,357.5),(287.5,361.8),(301,362.8),(315,361.8),(330,357.2),(342.5,349.8),(355,339.7),(365,328.8),(371,318.8)]),
'M':((204,284),(389,282),[(225,292),(250,297),(275,299),(297,300),(320,299),(345,297),(370,291)],None),
'B':((204,286.3),(388,285.8),[(212.5,291.3),(222.5,295.5),(235,298.5),(250,300.4),(270,301.9),(287.5,302.9),(297.5,303.6),(307.5,302.9),(327.5,301.6),(345,299.4),(360,295.8),(375,291.3)],None),
'P':((244.5,297.3),(350,297.3),[(252.5,300.3),(262.5,302.5),(280,303.3),(288,305.2),(297.5,309),(307,305.2),(320,303.3),(332.5,302),(342.5,300.3)],None),
'W':((286,309),(305,309),[(290,301),(296,300),(301,301)],[(290,314),(296,317),(301,314)]),
'SH':((289,302),(312,302),[(293,296),(300,297),(308,296)],[(294,307),(300,310),(306,307)]),
'ZH':((290,304.5),(310.5,304),[(293,298),(300,297),(307,297.8)],[(295,310),(300,313.3),(305,310)]),
'OO':((284.3,317),(305.3,317),[(288.8,307.5),(294.5,306.3),(300.5,307.5)],[(288,323),(294.5,327.5),(301,323)]),
}
SPLIT={'S':[(200,298),(235,303),(268,304),(298,307),(330,304),(365,303),(396,298)],'Z':[(197,300),(235,309),(262,310),(294,313),(326,310),(352,308),(391,300)],
       'EE':[(194,300),(225,306),(250,309),(298,314),(350,309),(375,305),(404,300)]}
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def sharpen(im,a=.55,s=1.25): return np.clip(im+a*(im-cv2.GaussianBlur(im,(0,0),s)),0,255)
def curve(p,xs):
    p=sorted(p); return PI([q[0] for q in p],[q[1] for q in p],extrapolate=False)(xs)
def art(n): return sharpen(cv2.imread(f'{R}/panels/{n}_f.png').astype(np.float32))
class Front:
    def __init__(s,name):
        s.im=art(name); s.art=name; cl,cr,u,l=C[name]; xs=np.arange(W,dtype=np.float64)
        s.U=curve([cl]+u+[cr],xs); s.closed=l is None; s.L=s.U.copy() if l is None else curve([cl]+l+[cr],xs)
        s.cl,s.cr=cl,cr; s.cx=(cl[0]+cr[0])/2; s.hw=(cr[0]-cl[0])/2; s.yc=(cl[1]+cr[1])/2; s.inx=~np.isnan(s.U)
        U=np.where(s.inx,s.U,1e4); L=np.where(s.inx,s.L,-1e4); s.open=((YY>U-.5)&(YY<L)).astype(np.float32)
        big=s.open; hsv=cv2.cvtColor(s.im.astype(np.uint8),cv2.COLOR_BGR2HSV)
        if name in SPLIT:
            sp=curve(SPLIT[name],xs); sp=np.where(np.isnan(sp),1e4,sp); side=1-ss(s.hw-20,s.hw-9,np.abs(XX-s.cx))
            s.teeth=big*np.clip(sp-YY+.5,0,1)*np.clip(L-1.6-YY,0,1)*side; s.low=big*np.clip(YY-sp+.5,0,1)*np.clip(L-1.0-YY,0,1)*side
        elif name in('F','V'): s.teeth=big*np.clip(L-2.2-YY,0,1)*(1-ss(s.hw-26,s.hw-12,np.abs(XX-s.cx))); s.low=big*0
        elif s.closed: s.teeth=big*0; s.low=big*0
        else:
            t=((hsv[...,1]<118)&(hsv[...,2]>84)&(YY<s.yc+12)).astype(np.float32)*big
            t=cv2.morphologyEx(cv2.morphologyEx(t,cv2.MORPH_CLOSE,np.ones((7,9))),cv2.MORPH_OPEN,np.ones((5,5)))
            cols=t.sum(0); bot=np.where(cols>0,H-1-np.argmax(t[::-1]>0,0),-1)          # lower edge of the tooth row
            t=np.where((YY>U-.5)&(YY<=bot[None,:]),1.,0.)*(cols>4)[None,:]                # run every tooth up to the lip
            xsok=np.where(cols>4)[0]
            if xsok.size>8: t=t*ss(xsok.min()-1,xsok.min()+5,XX)*(1-ss(xsok.max()-5,xsok.max()+1,XX))
            else: t=t*0                                                              # small rounded mouths show no teeth
            s.teeth=t.astype(np.float32); s.low=big*(1-s.teeth)*np.clip(L-1.0-YY,0,1)
        s.teeth=cv2.GaussianBlur(s.teeth.astype(np.float32),(0,0),.75); s.low=cv2.GaussianBlur(s.low.astype(np.float32),(0,0),.75)
        s.Ux=np.where(s.inx,s.U,s.yc).astype(np.float32); s.Lx=np.where(s.inx,s.L,s.yc).astype(np.float32); s.gap=np.where(s.inx,s.L-s.U,0).astype(np.float32)
    def field(s,sy,sx,drop):
        hw=s.hw+(75 if drop>0 else 150)*ss(0,90,sy-s.yc); u=np.clip(np.abs(sx-s.cx)/hw,0,1); wx=(1-u**2.4)**1.15
        lipb=float(np.nanmax(s.L))+30; return drop*wx*(1-ss(lipb,440 if drop>0 else 456,sy))
    def render(s,drop=0.,wide=1.,tall=1.,tongue=None,amt=0.):
        """drop px: + jaw opens, - closes. tongue: None | 'out' (between the teeth) | 'up' (tip to the ridge), amt 0..1"""
        if abs(drop)<1e-6 and tongue is None:
            out=s.im.copy()
        else:
            drop=max(drop,-float(s.gap.max())) if not s.closed else max(drop,0.)
            sy=YY.copy()
            for _ in range(14): sy=YY-s.field(sy,XX,drop)
            low=cv2.remap(s.im,XX,sy.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
            lowm=np.clip(sy-s.Lx-.2,0,1); upm=np.clip(s.Ux-YY+.6,0,1)
            # inside of the mouth: near-black under the lip, deep red toward the floor, darker toward the edges
            depth=np.clip((YY-s.yc+16)/70,0,1)[...,None]; inn=np.array([12,5,20],np.float32)*(1-depth)+np.array([28,14,70],np.float32)*depth
            if tongue!='up':
                M=np.float32([[1,0,0],[0,1,drop+1.3]]); lm=cv2.warpAffine(s.low,M,(W,H))[...,None]; inn=inn*(1-lm)+cv2.warpAffine(s.im,M,(W,H),borderMode=cv2.BORDER_REPLICATE)*lm
            else: inn=s.tongue_up(inn,amt,drop)
            hole=np.clip((1-upm)*(1-lowm),0,1)*s.inx[None,:]; edge=1-cv2.GaussianBlur(hole.astype(np.float32),(0,0),5); 
            if tongue=='up' or drop>1: inn=inn*(1-.45*np.clip(edge,0,1)[...,None])
            t=s.teeth[...,None]; sh=cv2.GaussianBlur(np.roll(s.teeth,5,0),(0,0),4)[...,None]
            inn=inn*(1-.38*sh*(1-t)); inn=inn*(1-t)+s.im*t
            out=inn*(1-upm[...,None])+s.im*upm[...,None]
            e=np.clip(1-(YY-s.Ux)/7,0,1)*(YY>s.Ux)*(s.gap+drop>3); out=out*(1-.30*(e*(1-s.teeth))[...,None])
            out=np.where(s.inx[None,:,None],out*(1-lowm[...,None])+low*lowm[...,None],np.where((YY>s.yc)[...,None],low,s.im))
            if tongue is None: w=min(1.,abs(drop)/2.5); out=out*w+s.im*(1-w)      # settles exactly onto the painting
            if tongue=='out' and amt>0: out=s.tongue_out(out,amt)
        if wide!=1 or tall!=1:
            r=np.exp(-(((XX-s.cx)/95)**2+((YY-s.yc)/62)**2)**2); fx=XX-(XX-s.cx)*(1-1/wide)*r; fy=YY-(YY-s.yc)*(1-1/tall)*r
            out=cv2.remap(out.astype(np.float32),fx.astype(np.float32),fy.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        return np.clip(out,0,255)
    @staticmethod
    def sprite():
        """the tongue, lifted from the TH painting"""
        if hasattr(Front,'_sp'): return Front._sp
        a=art('TH'); poly=np.array([(241,310),(242,318),(247,327),(256,336),(270,344),(284,348),(297,349),(314,348),(329,342),(341,333),(349,322),(353,311)],np.float32)
        th=np.interp(np.arange(W),[241,250,268,297,325,345,353],[312,308,309,312,309,307,311]); col=a.copy()
        for x in range(238,357): y0=int(th[x])+2; col[:y0,x]=col[y0:y0+3,x].mean(0)
        col[:312]=cv2.GaussianBlur(col[:312],(0,0),3); m=np.zeros((H,W),np.uint8); top=np.array([(353,296),(345,280),(249,280),(241,296)],np.float32)
        cv2.fillPoly(m,[np.round(np.vstack([poly,top])*16).astype(np.int32)],255,cv2.LINE_AA,4)
        Front._sp=(col,cv2.GaussianBlur(m,(0,0),.9).astype(np.float32)/255); return Front._sp
    def tongue_out(s,out,amt):
        col,m=s.sprite(); k=.30+.62*amt; kx=.84; M=np.float32([[kx,0,s.cx-297*kx],[0,k,296-288*k+2]])
        c=cv2.warpAffine(col,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); a=cv2.warpAffine(m,M,(W,H)); a=a*np.clip(YY-(s.Ux+3),0,1)
        sh=cv2.GaussianBlur(np.roll(a,6,0),(0,0),5)*(1-a)*np.clip((YY-s.yc)/20,0,1); out=out*(1-.42*sh[...,None])
        shd=np.clip(cv2.GaussianBlur(np.roll(s.teeth,4,0),(0,0),2.5),0,1); c=c*(1-.25*(1-amt))*(1-.30*shd[...,None])
        out=out*(1-a[...,None])+c*a[...,None]; t=s.teeth[...,None]; return out*(1-t)+s.im*t
    def tongue_up(s,inn,amt,drop):
        col,m=s.sprite(); col=col[::-1].copy(); m=m[::-1].copy(); tip0=H-1-349; base0=H-1-290; low=float(np.nanmax(s.L)); base=low+drop+12
        tipy=(s.Ux[int(s.cx)]+13)*amt+(low+drop-20)*(1-amt); k=(base-tipy)/(base0-tip0); kx=.98-.14*amt
        M=np.float32([[kx,0,s.cx-297*kx],[0,k,tipy-tip0*k]]); c=cv2.warpAffine(col,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); a=cv2.warpAffine(m,M,(W,H))
        v=np.clip((YY-tipy)/max(base-tipy,1),0,1); tint=np.array([92,84,214],np.float32); q=(.42*amt)*ss(.15,.7,v)[...,None]; c=c*(1-q)+tint*q
        fr=np.exp(-((XX-s.cx)/5)**2)*ss(.35,.9,v)*amt; c=c*(1-.20*fr[...,None])+np.array([150,150,240])*(.10*fr[...,None]); c=c*(1-.30*ss(.70,1,v))[...,None]
        return inn*(1-a[...,None])+c*a[...,None]
