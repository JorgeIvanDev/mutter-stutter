"""Home Screen icons, from the same character as the home screen.
usage: python icons.py /path/to/artwork/sheet-1.png OUT_DIR"""
import os,re,subprocess,sys,tempfile
from PIL import Image,ImageDraw,ImageFilter
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True); here=os.path.dirname(os.path.abspath(__file__)); S=1024
with tempfile.TemporaryDirectory() as t:                     # hero.py makes a 300 px wide cut-out; the same steps at 820 px are sharp enough for an icon
    code,n=re.subn(r'w=300;','w=820;',open(os.path.join(here,'hero.py')).read()); assert n==1
    open(os.path.join(t,'big.py'),'w').write(code); subprocess.run([sys.executable,os.path.join(t,'big.py'),src,os.path.join(t,'big.webp')],check=True); boy=Image.open(os.path.join(t,'big.webp')).convert('RGBA')
def icon(scale,dx,dy):
    o=Image.new('RGBA',(S,S)); d=ImageDraw.Draw(o)
    for y in range(S): d.line([(0,y),(S,y)],fill=tuple(round(a+(c-a)*y/(S-1)) for a,c in zip((190,246,112),(150,222,70)))+(255,))
    w,h=round(boy.width*scale),round(boy.height*scale); im=boy.resize((w,h),Image.LANCZOS); x=round((S-w)/2+dx)
    shade=Image.new('RGBA',(S,S)); shade.paste((0,0,0,70),(x,dy+14),im.getchannel('A')); top=Image.new('RGBA',(S,S)); top.paste(im,(x,dy),im)
    return Image.alpha_composite(Image.alpha_composite(o,shade.filter(ImageFilter.GaussianBlur(16))),top).convert('RGB')
main,safe=icon(1.22,-14,92),icon(.94,-6,190)                 # safe: everything that matters stays inside the circle Android may cut
for size,im,name in((180,main,'icon-180'),(192,main,'icon-192'),(512,main,'icon-512'),(512,safe,'icon-512-round')): im.resize((size,size),Image.LANCZOS).save(f'{out}/{name}.png',optimize=True); print(name,os.path.getsize(f'{out}/{name}.png')//1024,'KB')
