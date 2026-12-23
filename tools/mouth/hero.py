"""Home-screen character: the thumbs-up boy cut out of artwork/sheet-1.png, with a white sticker edge like the sheet's own.
usage: python hero.py sheet-1.png out.webp"""
import sys,cv2,numpy as np
from PIL import Image
src,out=sys.argv[1],sys.argv[2]; X0,Y0,Z=770,0,3.4
im=cv2.imread(src)[Y0:280,X0:1030]; im=cv2.resize(im,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC); H,W=im.shape[:2]
outer=[(140,170),(175,160),(180,100),(210,72),(258,60),(288,26),(340,26),(420,12),(540,6),(640,56),(700,72),(758,126),(766,190),(812,196),(846,310),(842,400),(806,484),(756,546),(700,590),(690,622),(696,680),(686,756),(720,880),(712,892),(480,902),(250,888),(100,880),(56,830),(60,730),(106,686),(148,656),(180,604),(174,560),(208,534),(252,556),(262,604),(306,592),(292,548),(226,506),(184,450),(180,380),(136,290)]
inner=[[(232,190),(240,145),(300,95),(420,62),(540,62),(650,115),(705,185),(745,262),(782,340),(742,420),(702,500),(640,540),(560,565),(520,600),(620,640),(610,720),(650,850),(480,872),(272,862),(290,690),(332,622),(372,582),(302,505),(252,440),(242,380),(205,290)],
       [(212,585),(224,572),(234,625),(268,652),(262,740),(202,762),(172,730),(192,650)],[(98,800),(132,722),(212,782),(200,846),(122,846)],[(215,205),(232,190),(300,120),(212,120)]]
m=np.full((H,W),cv2.GC_BGD,np.uint8); cv2.fillPoly(m,[np.array(outer,np.int32)],int(cv2.GC_PR_FGD))
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); teal=(hsv[...,0]>84)&(hsv[...,0]<106)&(hsv[...,1]>120)&(hsv[...,2]>60); m[(m==cv2.GC_PR_FGD)&teal]=cv2.GC_PR_BGD
for p in inner[:3]: cv2.fillPoly(m,[np.array(p,np.int32)],int(cv2.GC_FGD))
cv2.grabCut(im,m,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK)
fg=((m==cv2.GC_FGD)|(m==cv2.GC_PR_FGD)).astype(np.uint8)
n,lab,st,_=cv2.connectedComponentsWithStats(fg); fg=(lab==1+np.argmax(st[1:,4])).astype(np.uint8); ff=np.pad(1-fg,1,constant_values=1); n,lab,st,_=cv2.connectedComponentsWithStats(ff)
for k in range(1,n):
    if st[k,4]<900: fg[(lab==k)[1:-1,1:-1]]=1
fg=(cv2.GaussianBlur(fg.astype(np.float32),(0,0),2.2)>.5).astype(np.uint8); a=cv2.GaussianBlur(fg.astype(np.float32),(0,0),1.3)
pad=16; P=lambda q,v=0: cv2.copyMakeBorder(q,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=v)
a=P(a); rgb=P(im,(255,255,255)).astype(np.float32); ring=cv2.GaussianBlur(cv2.dilate((a>.5).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19))).astype(np.float32),(0,0),1.3)
c=255*(1-a[...,None])+rgb*a[...,None]; A=np.maximum(ring,a); ys,xs=np.where(A>.02); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
o=np.dstack([c[...,::-1],A*255]).clip(0,255).astype(np.uint8)[y0:y1,x0:x1]; w=300; o=Image.fromarray(o).resize((w,round(w*o.shape[0]/o.shape[1])),Image.LANCZOS)
o.save(out,quality=88,method=6); print(out,o.size)
