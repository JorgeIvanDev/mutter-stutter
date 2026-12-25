"""The star sticker and the soap bubble for the rewards, drawn and lit here so they match the 3D character.
usage: python fun.py OUT_DIR"""
import os,sys
import cv2,numpy as np
from PIL import Image
out=sys.argv[1]; os.makedirs(out,exist_ok=True); N=1024; yy,xx=np.mgrid[0:N,0:N].astype(np.float32); X=(xx-N/2)/(N/2); Y=(yy-N/2)/(N/2)
blur=lambda a,s: cv2.GaussianBlur(a,(0,0),s); mix=lambda a,b,t: a*(1-t[...,None])+b*t[...,None]; C=lambda h: np.array([int(h[i:i+2],16) for i in(1,3,5)],np.float32)/255
def save(rgb,a,name,size,q=90):
    im=np.dstack([np.clip(rgb,0,1)*255,np.clip(a,0,1)*255]).round().astype(np.uint8); Image.fromarray(im,'RGBA').resize((size,size),Image.LANCZOS).save(f'{out}/{name}.webp',quality=q,method=6,alpha_quality=95); print(name,os.path.getsize(f'{out}/{name}.webp'),'bytes')

# --- star: a rounded five-point shape, blown up like a balloon, lit from the upper left, with a white sticker edge
ang=np.arange(10)*np.pi/5-np.pi/2; rad=np.where(np.arange(10)%2==0,.80,.47); pts=np.stack([N/2+rad*np.cos(ang)*N/2,N/2+(rad*np.sin(ang)+.035)*N/2],1).round().astype(np.int32)
m=np.zeros((N,N),np.uint8); cv2.fillPoly(m,[pts],255,cv2.LINE_AA); m=(blur(m.astype(np.float32),26)>127).astype(np.uint8); m=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61)))
soft=lambda k: np.clip(blur(k.astype(np.float32),1.6)*1.0,0,1)
d=cv2.distanceTransform(m,cv2.DIST_L2,5); R=190.; t=np.clip(d/R,0,1); h=blur(np.sqrt(1-(1-t)**2)*R,16); gy,gx=np.gradient(h); nz=1/np.sqrt(gx*gx+gy*gy+1); nx,ny=-gx*nz,-gy*nz
L=np.array([-.45,-.62,.64]); L/=np.linalg.norm(L); H=L+np.array([0,0,1]); H/=np.linalg.norm(H); diff=np.clip(nx*L[0]+ny*L[1]+nz*L[2],0,1); spec=np.clip(nx*H[0]+ny*H[1]+nz*H[2],0,1)**46
base=mix(np.broadcast_to(C('#ffe25a'),(N,N,3)),np.broadcast_to(C('#ffb01e'),(N,N,3)),np.clip((Y+.75)/1.5,0,1)); deep=C('#e07a10'); col=mix(np.broadcast_to(deep,(N,N,3)),base,np.clip(.18+1.02*diff,0,1)); col=col+(.5*blur(spec,3))[...,None]*np.array([1,.98,.88]); edge=np.clip(1-nz,0,1)**2; col=mix(col,np.broadcast_to(C('#ffd070'),(N,N,3)),np.clip(edge*.55*np.clip(ny+.2,0,1),0,1))
def spot(cx,cy,rx,ry,s=1.4): return np.clip(blur((((X-cx)/rx)**2+((Y-cy)/ry)**2<1).astype(np.float32),s*2),0,1)
for sx in(-1,1):                                             # cheeks, eyes with a shine
    col=mix(col,np.broadcast_to(C('#ff7d5c'),(N,N,3)),blur(spot(.27*sx,.20,.085,.055),14)*.62); col=mix(col,np.broadcast_to(C('#3a2210'),(N,N,3)),spot(.155*sx,.035,.052,.078)); col=mix(col,np.ones((N,N,3),np.float32),spot(.155*sx-.018,.005,.018,.024)*.96); col=mix(col,np.ones((N,N,3),np.float32),spot(.155*sx+.018,.065,.009,.012)*.7)
r=np.hypot(X/1.12,Y-.105); mouth=((r<.125)&(Y>.135)).astype(np.float32); mouth=np.clip(blur(mouth,4)*1.0,0,1); mouth=(blur((mouth>.5).astype(np.float32),2.4)); col=mix(col,np.broadcast_to(C('#5a2412'),(N,N,3)),mouth); col=mix(col,np.broadcast_to(C('#ff6f61'),(N,N,3)),np.clip(mouth*spot(0,.225,.075,.045,2),0,1))
white=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(63,63))); wa=soft(white); sa=soft(m); shade=1-.10*np.clip(blur(m.astype(np.float32),16),0,1)
rgb=mix(np.repeat(shade[...,None],3,2),col,sa); drop=np.roll(blur(white.astype(np.float32),13),12,0)*.34; a=wa+drop*(1-wa); rgb=np.where((wa/np.maximum(a,1e-4))[...,None]>.999,rgb,mix(np.broadcast_to(C('#10202c'),(N,N,3)),rgb,wa/np.maximum(a,1e-4))); save(rgb,a,'star',192)

# --- bubble: nearly clear in the middle, a rainbow film toward the rim, two window shines
r=np.hypot(X,Y); th=np.arctan2(Y,X); rim=np.clip((r-.52)/.44,0,1)**2.1; phase=2.2*th+7.5*r+.9*np.sin(3*th+1.2); film=np.dstack([.72+.28*np.cos(phase),.78+.22*np.cos(phase-2.1),.88+.12*np.cos(phase-4.2)]); body=np.broadcast_to(C('#dff6ff'),(N,N,3)); rgb=mix(body,film,np.clip(rim*1.15,0,1)); a=.10+.62*rim; line=np.exp(-((r-.945)/.018)**2); rgb=mix(rgb,np.ones((N,N,3),np.float32),line*.75); a=np.maximum(a,line*.92)
def arc(r0,w,t0,span,s): return blur((np.abs(r-r0)<w).astype(np.float32)*(np.abs(np.angle(np.exp(1j*(th-t0))))<span).astype(np.float32),s)
shine=np.clip(arc(.74,.055,-2.35,.42,11)*1.25+spot(-.36,-.66,.05,.035,3)*.0+arc(.80,.022,.80,.30,8)*.75+spot(.16,-.74,.045,.032,3)*.8,0,1); rgb=mix(rgb,np.ones((N,N,3),np.float32),shine); a=np.maximum(a,shine*.95); a=a*np.clip((.965-r)/.012,0,1); save(rgb,a,'bubble',256,88)
