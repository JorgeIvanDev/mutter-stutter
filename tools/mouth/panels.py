"""Step 1. Cut every front and side panel out of the five artwork sheets, line the faces up, enlarge 2x.
usage: python panels.py ARTWORK_DIR      (the folder with sheet-1.png ... sheet-5.png)"""
import cv2,os,sys
R=os.path.dirname(os.path.abspath(__file__)); H=sys.argv[1] if len(sys.argv)>1 else sys.exit(__doc__); os.makedirs(R+'/panels',exist_ok=True)
MAP=[['M','P','B','F','V','W'],['N','T','D','L','S','Z'],['K','G','NG','Y','H','W2'],['SH','CH','J','ZH','TH','DH'],['R','AH','EE','OO','BL','RV']]
RY=[364,739,1108]; CX=[(26,303),(576,853)]
S=2
def run():
    ref={}; rep={}
    for s,row in enumerate(MAP):
        im=cv2.imread(f'{H}/sheet-{s+1}.png')
        for i,n in enumerate(row):
            if n in('BL','RV'): continue
            y=RY[i//2]
            for v,x,w in(('f',CX[i%2][0],268),('s',CX[i%2][1],240)):
                # eye region template
                box=(55,30,160,70) if v=='f' else (110,20,85,105)
                if v not in ref: ref[v]=im[y+box[1]:y+box[1]+box[3],x+box[0]:x+box[0]+box[2]].copy()
                pad=14
                sr=im[y+box[1]-pad:y+box[1]+box[3]+pad,x+box[0]-pad:x+box[0]+box[2]+pad]
                r=cv2.matchTemplate(sr,ref[v],cv2.TM_CCOEFF_NORMED);_,sc,_,p=cv2.minMaxLoc(r)
                dx,dy=p[0]-pad,p[1]-pad
                c=im[y+dy-6:y+dy+222,x+dx-6:x+dx+w+10]
                c=cv2.resize(c,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
                cv2.imwrite(f'{R}/panels/{n}_{v}.png',c); rep[n+v]=(dx,dy,round(float(sc),3))
    return rep
if __name__=='__main__': print(run())
