"""Contact sheet of every loop at its target pose.
usage: python contact.py MOUTH_DIR INDEX_HTML OUT.png"""
import json,re,sys
from PIL import Image,ImageDraw,ImageFont
D,HTML,OUT=sys.argv[1:4]
def font(n,s):
    for p in(f'/usr/share/fonts/opentype/inter/Inter-{n}.otf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(p,s)
        except OSError: pass
    return ImageFont.load_default(s)
txt={m[0]:(m[1],m[2]) for m in re.findall(r"^\['([a-z]+)','([^']*)','[^']*','[^']*','([^']*)'",open(HTML,encoding='utf-8').read(),re.M)}
txt|={'ah':('AH','Open your mouth.'),'ee':('EE','Smile a little.'),'oo':('OO','Round your lips.')}
rep=json.load(open(f'{D}/manifest.json'))['files']; cells=[]
for r in rep:
    cells.append((txt[r['id']][0],txt[r['id']][1] if r['id']!='r' else 'Shape 1: tongue bunched up.',Image.open(f"{D}/{r['still']}").convert('RGBA')))
    if r['id']=='r':
        im=Image.open(f"{D}/{r['file']}"); d=[]
        for k in range(im.n_frames): im.seek(k); im.load(); d.append(im.info['duration'])
        t=0; at=sum(d)*.52
        for k,x in enumerate(d):
            t+=x
            if t>=at: break
        im.seek(k+8); cells.append(('R','Shape 2: tongue tip up.',im.convert('RGBA')))
W,H=540,257; G=26; TOP=64; n=3; rows=-(-len(cells)//n); S=Image.new('RGB',(n*(W+G)+G,rows*(H+TOP+G)+G),(16,24,32)); dr=ImageDraw.Draw(S)
for i,(a,b,im) in enumerate(cells):
    x=G+(i%n)*(W+G); y=G+(i//n)*(H+TOP+G); f=font('ExtraBold',38); dr.text((x,y),a,font=f,fill=(184,244,107)); dr.text((x+dr.textlength(a,font=f)+16,y+13),b,font=font('Medium',22),fill=(233,244,241)); im=im.resize((W,H),Image.LANCZOS); S.paste(im,(x,y+TOP-8),im)
S.save(OUT); print(OUT,S.size,len(cells),'cells')
