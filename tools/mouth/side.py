"""Side view. The painted head (hair, ear, eye, nose) is kept. The mouth cut-away is a posable relief:
jaw, lips, incisors, tongue and soft palate move to the position each sound needs, and are lit to match the art."""
import cv2,numpy as np,os
from scipy.interpolate import CubicSpline
R=os.path.dirname(os.path.abspath(__file__)); H,W=456,512; K=2
YY,XX=np.mgrid[0:H*K,0:W*K].astype(np.float32); YY/=K; XX/=K
LT=np.array([-.42,-.62,.66],np.float32); LT/=np.linalg.norm(LT)
def ss_(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def sharpen(im,a=.55,s=1.25): return np.clip(im+a*(im-cv2.GaussianBlur(im,(0,0),s)),0,255)
def spline(P,closed=True,n=260,end=None):
    P=np.asarray(P,float); Q=np.vstack([P,P[:1]]) if closed else P
    t=np.r_[0,np.cumsum(np.sqrt(np.linalg.norm(np.diff(Q,axis=0),axis=1))+1e-6)]
    if closed: bc='periodic'
    elif end is not None: v=np.linalg.norm(Q[-1]-Q[-2])/(t[-1]-t[-2]); bc=((2,np.zeros(2)),(1,np.asarray(end)*v))
    else: bc='natural'
    return CubicSpline(t,Q,bc_type=bc)(np.linspace(0,t[-1],n))
def bez(a,b,c,d,n=40):
    t=np.linspace(0,1,n)[:,None]; a,b,c,d=(np.asarray(q,float) for q in(a,b,c,d))
    return a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
def mask(P):
    m=np.zeros((H*K,W*K),np.uint8); cv2.fillPoly(m,[np.round(np.asarray(P)*K*16).astype(np.int32)],255,cv2.LINE_AA,4); return m
def band(P,w):
    m=np.zeros((H*K,W*K),np.uint8); cv2.polylines(m,[np.round(np.asarray(P)*K*16).astype(np.int32)],False,255,int(w*K),cv2.LINE_AA,4); return m
def lit(m,base,r,amb=.62,dif=.52,spec=.18,gloss=26,soft_=.22,bounce=.0):
    """inflate a mask into a rounded relief of radius r px, then light it"""
    d=cv2.distanceTransform((m>127).astype(np.uint8),cv2.DIST_L2,5)/K
    t=np.clip(d/r,0,1); h=r*np.sin(t*np.pi/2)*.92; h=cv2.GaussianBlur(h.astype(np.float32),(0,0),max(.8,r*soft_)*K)
    gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8*K; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8*K
    n=1/np.sqrt(gx*gx+gy*gy+1); nl=np.clip((-gx*LT[0]-gy*LT[1]+LT[2])*n,0,1)
    hv=LT+np.array([0,0,1],np.float32); hv/=np.linalg.norm(hv); hz=np.clip((-gx*hv[0]-gy*hv[1]+hv[2])*n,0,1)**gloss
    b=np.asarray(base,np.float32) if not callable(base) else base()
    k=amb+dif*nl+bounce*np.clip((-gx*.45-gy*.75)*-n,0,1)
    return b*k[...,None]+255*spec*hz[...,None]
def dome(m,base,r,amb=.62,dif=.52,spec=.18,gloss=26,k=1.):
    """like lit(), for big soft shapes: a sum of blurs gives a smooth dome with no centre crease"""
    f=m.astype(np.float32)/255; q=cv2.resize(f,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA); h=.34*cv2.GaussianBlur(f,(0,0),r*.13*K)
    for w,sg in((.33,.34),(.62,.80)): h+=w*cv2.resize(cv2.GaussianBlur(q,(0,0),r*sg*K/4),(W*K,H*K),interpolation=cv2.INTER_CUBIC)
    h*=r*1.15*k; gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8*K; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8*K
    n=1/np.sqrt(gx*gx+gy*gy+1); nl=np.clip((-gx*LT[0]-gy*LT[1]+LT[2])*n,0,1)
    hv=LT+np.array([0,0,1],np.float32); hv/=np.linalg.norm(hv); hz=np.clip((-gx*hv[0]-gy*hv[1]+hv[2])*n,0,1)**gloss
    b=np.asarray(base,np.float32) if not callable(base) else base()
    return b*(amb+dif*nl)[...,None]+255*spec*hz[...,None]
def over(img,m,c,a=1.):
    q=(m.astype(np.float32)/255*a)[...,None]; return img*(1-q)+c*q
def soft(img,m,dx,dy,s,a,col=(28,20,60)):
    q=cv2.GaussianBlur(np.roll(np.roll(m,int(dy*K),0),int(dx*K),1),(0,0),s*K).astype(np.float32)/255*a
    return img*(1-q[...,None])+np.array(col,np.float32)*q[...,None]
def laplace(im,known):
    k=known.astype(np.float32); out=None
    for s in(90,45,22,11,5):
        g=cv2.GaussianBlur(im*k[...,None],(0,0),s); q=cv2.GaussianBlur(k,(0,0),s); v=g/np.maximum(q,1e-4)[...,None]
        a=np.clip(q*2.2,0,1)[...,None]; out=v if out is None else out*(1-a)+v*a
    return out
def rot(p,deg,c=(150,205)):
    a=np.radians(deg); p=np.asarray(p,float)-c
    return np.stack([p[...,0]*np.cos(a)-p[...,1]*np.sin(a),p[...,0]*np.sin(a)+p[...,1]*np.cos(a)],-1)+c
# jaw: degrees open. pu/pl: lip push-out. up/dn: lips drawn apart (teeth showing). fv: lower lip tucks under the upper teeth.
# velum: 0 raised (air through the mouth) .. 1 lowered (air through the nose). B..T: tongue back -> tip. thin: slim blade for TH.
REST=dict(jaw=2.2,pu=0.,pl=0.,up=3.,dn=3.,velum=0.,fv=0.,B=(166,335),D1=(220,292),D2=(268,281),D3=(310,290),T=(346,306),tr=9.,thin=0.)
def P(**k): d=dict(REST); d.update(k); return d
def mix(a,b,t): return {k:tuple(np.array(a[k])*(1-t)+np.array(b[k])*t) if isinstance(a[k],tuple) else a[k]*(1-t)+b[k]*t for k in a}
PINK=(112,122,240)
class Side:
    def __init__(s):
        im=sharpen(cv2.imread(f'{R}/panels/M_s.png').astype(np.float32)); s.src=im
        y,x=np.mgrid[0:H,0:W]; b,g,r=im[...,0],im[...,1],im[...,2]
        bg=(b>r+18)&(b>120)&(x>200)&(y>24)&(x<470)
        bg&=~cv2.dilate(((g>200)&(b<120)&(x>400)).astype(np.uint8),np.ones((31,31))).astype(bool)
        bg=cv2.erode(bg.astype(np.uint8),np.ones((9,9)))
        s.bg=laplace(im,bg)
        cav=np.zeros((H,W),np.uint8); cv2.fillPoly(cav,[np.array([(60,456),(85,330),(120,250),(170,205),(250,198),(330,210),(375,250),(400,280),(380,330),(330,370),(240,400),(180,456)])],1)
        hsv=cv2.cvtColor(im.astype(np.uint8),cv2.COLOR_BGR2HSV)
        sk=((hsv[...,0]<16)&(hsv[...,1]>85)&(hsv[...,1]<165)&(r>205)&(cav==0)&(y>130)&(x>105)&(x<395)&(y<456)).astype(np.uint8)
        sk=cv2.erode(sk,np.ones((7,7))); s.skin=laplace(im,sk)
        s.im2=cv2.resize(im,None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC)
        s.bg2=cv2.resize(s.bg,None,fx=K,fy=K); s.sk2=cv2.resize(s.skin,None,fx=K,fy=K)
        c2=np.zeros((H,W),np.uint8); cv2.fillPoly(c2,[np.array([(38,456),(46,382),(66,332),(88,300),(105,270),(116,241),(142,210),(192,187),(250,180),(330,189),(368,212),(388,226),(402,224),(425,210),(512,210),(512,456)])],255)
        s.keep=1-cv2.resize(cv2.GaussianBlur(c2,(0,0),4.5),None,fx=K,fy=K).astype(np.float32)/255
        # crisp nose underside: keep painted pixels down to the nostril base, only where the art is skin
        nose=cv2.resize(((r>b+30)&(y>196)&(y<229)&(x>366)&(x<432)).astype(np.float32),None,fx=K,fy=K)
        s.keep=np.maximum(s.keep,cv2.GaussianBlur(nose,(0,0),1.6)*ss_((229-YY)/7)); s.keep*=1-ss_((XX-430)/14)*ss_((YY-110)/105)
    def frame(s,p):
        J=lambda q,w=1.: rot(q,p['jaw']*w)
        pu,pl,up,dn,fv=p['pu'],p['pl'],p['up'],p['dn'],p['fv']; cl=float(np.clip(1-(up+dn+p['jaw']*5)/4,0,1))*(1-fv)      # cl: lips pressed together
        # ---- face profile ---------------------------------------------------------------
        U=np.array([(397,226),(397.5,238-.2*up),(402+pu*.5-.1*up,251-.5*up),(408+pu-.35*up,264-.85*up),(406.5+pu-.4*up,275.5-up),(398+pu*.9-.35*up,283-up),(388+pu*.65-.2*up,280.5-up)])
        L=J([(385+pl*.65,287+dn),(394+pl*.9,284+dn),(403.5+pl,292+dn),(403+pl*.9,305+.75*dn),(397.5+pl*.55,319+.3*dn)])
        L=L+np.array([(-15,2.5),(-15.5,1.5),(-15,1),(-10,0),(-3,0)])*fv+np.array([(1,-3.6),(2,-3.6),(1.5,-3.2),(1,-1.5),(0,0)])*cl
        ch=J([(394+pl*.25,334),(394.5,351),(389.5,370),(376.5,390),(353,402)]); un=J([(300,408)],.7); nk=[(232,412),(196,430),(180,466)]
        us=spline(U,False,70); ls=spline(np.vstack([L,ch,un,nk]),False,220)
        sm=mask(np.vstack([us,ls,[(0,466),(0,222)]])); nl=70                         # each lip is also filled on its own, so pressed lips overlap cleanly
        sm=np.maximum(sm,np.maximum(mask(np.vstack([us,[(335,us[-1][1]),(335,222)]])),mask(np.vstack([ls[:nl],[(335,ls[nl-1][1]),(335,ls[0][1])]]))))
        sm=np.where((YY<236)&(XX<386),255,sm).astype(np.uint8); sm=np.where((YY<226)&(XX>=386),0,sm).astype(np.uint8); sm=np.where((YY>217)&(YY<238)&(XX<396.5),255,sm).astype(np.uint8)
        slit=np.where((YY<240)&(XX<398),255,sm).astype(np.uint8)
        img=s.bg2.copy()
        body=lit(slit,lambda:s.sk2,15,amb=.72,dif=.37,spec=.05,gloss=14)
        d=cv2.distanceTransform((slit>127).astype(np.uint8),cv2.DIST_L2,5)/K; w=np.clip(1-d/17,0,1)[...,None]
        body=body*w+s.sk2*(1-w)
        img=soft(img,np.where(YY<236,0,sm).astype(np.uint8),3,5,7,.20,(70,60,50)); img=over(img,sm,body)
        # vermilion: a band that follows the lip edge and melts into the skin
        pink=lit(sm,PINK,8,amb=.68,dif=.42,spec=.20,gloss=18)
        for c,a,b in((us,.46,1.),(ls,0.,.225)):
            q=c[int(len(c)*a):max(2,int(len(c)*b))]; z=cv2.GaussianBlur(band(q,19),(0,0),2.6*K); z=np.minimum(z,sm); img=over(img,z,pink,.96)
        if cl>0:                                                                    # crease where the lips meet
            cr=cv2.GaussianBlur(band(spline([(380,282.4),(388,282.2),(396,282.4),(403.5,281.4)],False,40),2.6),(0,0),.75*K); img=over(img,np.minimum(cr,sm),np.array([52,40,140],np.float32),.8*cl)
        img=img*(1-s.keep[...,None])+s.im2*s.keep[...,None]
        # ---- cavity ----------------------------------------------------------------------
        v=p['velum']; hi=U[-1]; lo=L[0]
        floor=J([(356,334),(342,356),(302,374),(250,385)])
        back=[(200,210),(166,236),(143,280),(127,335),(116,395),(110,470)]
        c_=np.vstack([spline(np.vstack([[hi],[(379,274.5),(362,259),(340,243),(300,226),(250,216)],back]),False,120),[(158,470)],
                      spline(np.vstack([[(158,470),(168,425),(200,400)],floor[::-1],J([(362,312),(374,307.5)]),[lo]]),False,120)])
        nas=spline([(378,228),(362,213),(330,202),(285,196),(235,199),(196,210),(172,238),(186,252),(214,240),(260,230),(315,232),(360,236)])
        ve=np.array([(246,233),(220,233),(194,230),(172,241)],float)*(1-v)+np.array([(246,233),(223,243),(207,264),(202,290)],float)*v; V=spline(ve,False,60)
        cm=np.maximum(mask(c_),mask(nas)); up_=mask(np.vstack([[(384,238),(384,190),(100,190),(100,300*v+248*(1-v))],V[::-1]]))
        nm=(np.minimum(cm,up_)*(1-ss_((YY-(236+22*v))/(8+26*v)))).astype(np.uint8)
        # opening between the lips fades to daylight instead of ending in a hard edge
        yl=np.clip((YY-hi[1])/max(lo[1]-hi[1],1),0,1); xl=hi[0]*(1-yl)+lo[0]*yl
        cm=(cm*np.clip((xl+1-XX)/7,0,1)).astype(np.uint8)
        gum=mask(spline(J([(343,352),(346.5,334),(350,318),(354.5,310.5),(361.5,308),(370,310),(379,317),(388,330),(390,352),(368,362)])))
        gum=np.minimum(gum,sm); yj,xj=jaw_xy(p['jaw']); gf=(gum*(1-ss_((yj-316)/26))).astype(np.uint8)
        el=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(15*K),int(15*K)))
        rim=cv2.GaussianBlur(cv2.dilate(cm,el),(0,0),2.); lim=np.where(YY<236,255,sm)
        rim=np.minimum(rim,lim)*np.clip((380-XX)/16,0,1); rim=np.maximum(rim,np.minimum(cm,lim)).astype(np.uint8)
        RIM=(150,182,249); rim=np.minimum(rim,255-gum)
        img=over(img,rim,lit(rim,RIM,8,amb=.70,dif=.38,spec=.08))
        g=np.clip((YY-200)/230,0,1)[...,None]; cc=np.array([64,44,172],np.float32)*(1-g)+np.array([50,30,142],np.float32)*g
        q=cv2.GaussianBlur(255-cm,(0,0),8*K).astype(np.float32)/255; cc=cc*(1-.55*q[...,None])
        cv_=np.minimum(cm,255-gum)
        img=over(img,cv_,cc); img=over(img,nm,np.array([92,72,205],np.float32)*(1-.35*q[...,None]),.55)
        # ---- incisors, seated in the gum ---------------------------------------------------
        ut=spline([(361.5,262),(360.4,276),(361.6,287),(364.2,293.8),(368.4,296.9),(372.8,295),(375.9,288),(377.2,277),(376.6,262)]); lt=spline(J([(356,322),(355.4,311),(356.4,301.5),(359,295.6),(362.6,293.2),(366.6,295),(369.2,301),(370.4,311),(370.4,322)]))
        roof=spline([(383,238),(352,231),(310,223),(262,220),(236,226),(236,240),(262,246),(300,252),(328,262),(345,276),(357,279.5),(369,272.5),(380,263)])
        rm=mask(roof); TOOTH=(230,243,252)
        for q_ in(mask(lt),): img=soft(img,q_,-1,3,3,.30); img=over(img,q_,lit(q_,TOOTH,6.5,amb=.74,dif=.31,spec=.26,gloss=16))
        gl=cv2.GaussianBlur(np.minimum(gf,np.where(yj-309.5-np.abs(xj-363)*.12>=0,255,0).astype(np.uint8)),(0,0),1.1); img=over(img,gl,lit(gum,(144,174,248),11,amb=.70,dif=.40,spec=.10))
        vm=np.zeros((H*K,W*K),np.uint8); rad=np.interp(np.linspace(0,1,60),[0,.5,.85,1],[8.5,8,6.6,4.8])
        for (x,y),rr in zip(V,rad): cv2.circle(vm,(int(x*K*16),int(y*K*16)),int(rr*K*16),255,-1,cv2.LINE_AA,4)
        ext=mask(np.vstack([spline([(384,238),(352,231),(310,223),(262,220.5),(240,224)],False,60),[(240,243)],spline([(262,246),(300,252),(328,262),(345,276),(357,279.5),(369,272.5),(380,263)],False,60),[(404,262),(404,238)]]))
        pal=np.maximum(ext,vm); pal=np.where(cv2.GaussianBlur(pal,(0,0),2.2*K)>127,255,0).astype(np.uint8); pal=np.maximum(cv2.GaussianBlur(pal,(0,0),.55*K),vm)
        fade=ss_((385-XX)/19); pa=(np.minimum(pal,lim)*fade).astype(np.uint8)
        a=ss_((XX-206)/54)[...,None]; VEL=np.array([122,140,246],np.float32); PAL=np.array([142,168,247],np.float32)
        img=soft(img,pa,1,5,5,.42); img=over(img,pa,dome(pal,lambda:VEL*(1-a)+PAL*a,11,amb=.64,dif=.47,spec=.13,gloss=20,k=1.15))
        ut2=np.minimum(mask(ut),np.where(YY>271.5+np.abs(XX-369)*.18,255,0).astype(np.uint8)); ut2=cv2.GaussianBlur(ut2,(0,0),.8); img=over(img,ut2,lit(mask(ut),TOOTH,6.5,amb=.74,dif=.31,spec=.26,gloss=16))
        # ---- tongue ------------------------------------------------------------------------
        d3,t=np.array(p['D3'],float),np.array(p['T'],float); r=p['tr']; dv=(t-d3)/np.linalg.norm(t-d3); nv=np.array([dv[1],-dv[0]]); C=t-dv*r
        top=spline([(156,466),(162,402),p['B'],p['D1'],p['D2'],p['D3'],C+nv*r],False,220,end=dv)
        cap=[C+r*(np.cos(a_)*nv+np.sin(a_)*dv) for a_ in np.linspace(0,np.pi,14)][1:]
        F1=J((353,342)); bt=np.array(cap[-1]); th=p['thin']
        du=np.array([-dv[0],max(-dv[1],.16*(1-th)-.02*th)]); du/=np.linalg.norm(du)
        und=bez(bt,bt+du*(46+34*th),J((268,381)),F1,60)[1:]
        flo=spline(np.vstack([J([(346,357),(306,377),(268,388)]),[(232,402),(204,427),(191,466)]]),False,50)
        tm=mask(np.vstack([top,cap,und,flo])); tm=np.where(cv2.GaussianBlur(tm,(0,0),(2.6-1.0*th)*K)>127,255,0).astype(np.uint8); tm=cv2.GaussianBlur(tm,(0,0),.5*K); tm=np.minimum(tm,255-cv2.GaussianBlur(rm,(0,0),.6)); tm=np.minimum(tm,255-cv2.GaussianBlur(np.where(yj>309,gum,0).astype(np.uint8),(0,0),.6))
        img=over(img,cm,soft(img,tm,-1,-3,6,.38))
        def tb():
            a=np.clip((YY-250)/150,0,1)[...,None]; return np.array([128,124,251],np.float32)*(1-a)+np.array([100,90,232],np.float32)*a
        img=over(img,tm,dome(tm,tb,30,amb=.62,dif=.50,spec=.20,gloss=22,k=1.0))
        return cv2.resize(np.clip(img,0,255),(W,H),interpolation=cv2.INTER_AREA)
def jaw_xy(deg):
    """pixel position in jaw space (undoes the jaw rotation)"""
    a=np.radians(-deg); x,y=XX-150,YY-205; return x*np.sin(a)+y*np.cos(a)+205,x*np.cos(a)-y*np.sin(a)+150
