# usage: render.py out.mp4 [part nparts]  – frames piped to ffmpeg
import sys,subprocess,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from story import *
W_,H_=1080,1920;FPS=30
def font(p,s,ax=None):
    f=ImageFont.truetype(p,s)
    if ax:f.set_variation_by_axes(ax)
    return f
import functools
# Shantell axes order resolved by name
_a=[a['name'] for a in ImageFont.truetype('fonts/ShantellSans.ttf',10).get_variation_axes()]
def shax():
    d=ImageFont.truetype('fonts/ShantellSans.ttf',10).get_variation_axes();o=[]
    for a in d:
        n=a['name'].decode() if isinstance(a['name'],bytes) else a['name']
        o.append(800 if 'eight' in n else a['default'])
    return o
SA=shax()
@functools.lru_cache(None)
def sub(w):
    s=100
    f=font('fonts/ShantellSans.ttf',s,SA)
    L=f.getlength(w)
    if L>880: f=font('fonts/ShantellSans.ttf',int(s*880/L),SA);L=f.getlength(w)
    im=Image.new('RGBA',(int(L)+80,210));d=ImageDraw.Draw(im)
    d.text((im.width/2,112),w,font=f,anchor='mm',fill=(0,0,0,170),stroke_width=11,stroke_fill=(0,0,0,170))
    im=im.filter(ImageFilter.GaussianBlur(5));d=ImageDraw.Draw(im)
    d.text((im.width/2,105),w,font=f,anchor='mm',fill='white',stroke_width=9,stroke_fill='black')
    return im
@functools.lru_cache(None)
def glyphs(line,col):
    s=138;f=font('fonts/Montserrat.ttf',s,[800])
    L=f.getlength(line)
    if L>940: s=int(s*940/L);f=font('fonts/Montserrat.ttf',s,[800]);L=f.getlength(line)
    out=[]
    for i,c in enumerate(line):
        if c==' ':continue
        x=f.getlength(line[:i+1])-f.getlength(c);w=int(f.getlength(c))+120
        g=Image.new('RGBA',(w,s+140),col+(0,));d=ImageDraw.Draw(g)
        sh=Image.new('RGBA',g.size,(0,0,0,0));ImageDraw.Draw(sh).text((66,68),c,font=f,fill=(0,0,0,230),stroke_width=6,stroke_fill=(0,0,0,230));sh=sh.filter(ImageFilter.GaussianBlur(9))
        d.text((60,60),c,font=f,fill=col+(150,));g=g.filter(ImageFilter.GaussianBlur(12))
        g=Image.alpha_composite(sh,g);ImageDraw.Draw(g).text((60,60),c,font=f,fill=col+(255,))
        out.append((i,x-L/2-60,g))
    return out,s
@functools.lru_cache(None)
def icon(n):
    im=Image.open(f'img/i{n}.png').convert('RGB');a=np.asarray(im).astype(int)
    r,g,b=a[...,0],a[...,1],a[...,2]
    bg=np.median(np.concatenate([a[0],a[-1],a[:,0],a[:,-1]]),0)
    m=np.abs(a-bg).sum(-1)<110
    mag=(np.minimum(r,b)-g>70)&(np.abs(r-b)<90)
    al=np.where(m|mag,0,255).astype('uint8')
    al=Image.fromarray(al).filter(ImageFilter.MedianFilter(5))
    im.putalpha(al);im=im.crop(al.getbbox())
    k=300/max(im.size);im=im.resize((int(im.width*k),int(im.height*k)),0)
    o=Image.new('RGBA',(im.width+50,im.height+50));y=Image.new('RGBA',im.size,(255,240,0,255));y.putalpha(im.getchannel('A'))
    for j in range(24,0,-6): o.alpha_composite(y,(10+j,10+j))
    for dx in(-6,0,6):
        for dy in(-6,0,6): o.alpha_composite(y,(10+dx,10+dy))
    o.alpha_composite(im,(10,10));return o
@functools.lru_cache(4)
def base(f):
    if not os.path.exists(f): return None
    return Image.open(f).convert('RGB').resize((1536,2688),0)  # x3 nearest keeps pixels crisp
def back(x):x=min(max(x,0),1);c=1.70158;return 1+(c+1)*(x-1)**3+c*(x-1)**2
def ease(x):x=min(max(x,0),1);return x*x*(3-2*x)
def paste(fr,im,cx,cy,sc=1,rot=0,al=1):
    if sc<=0.02 or al<=0:return
    if sc!=1:im=im.resize((max(1,int(im.width*sc)),max(1,int(im.height*sc))),2)
    if rot:im=im.rotate(rot,3,expand=True)
    if al<1:im=im.copy();im.putalpha(im.getchannel('A').point(lambda v:int(v*al)))
    x,y=int(cx-im.width/2),int(cy-im.height/2)
    fr.paste(im,(x,y),im)
yy,xx=np.mgrid[0:H_,0:W_];vig=1-0.42*np.clip((((xx-540)/760)**2+((yy-960)/1250)**2)-.35,0,1)
scan=np.where(yy%6<1,.93,1);MASK=(vig*scan*256).astype('uint16')[...,None]
POSE=[.0,.52]
def frame(t):
    k=next((i for i,(a,e,_) in enumerate(T) if t<e),len(T)-1);a,e,ws=T[k];s=SC[k];u=(t-a)/(e-a);d=t-a
    n=s[0];A_=base(f'img/a{n}.png');B_=base(f'img/b{n}.png') or A_
    im=B_ if u>.5 else A_
    z=(1.0+.22*ease(u)) if s[4]=='in' else (1.22-.22*ease(u))
    if d<.18:z+=.12*(1-d/.18)**2
    q=(u-.5)*(e-a)
    if 0<=q<.12:z+=.03*(1-q/.12)
    w,h=1536/z,2688/z;cx=768;cy=1344+ (150*(z-1)/.22 if 1 else 0)
    cy=min(max(cy,h/2),2688-h/2)
    ox=oy=0
    if s[2] and .35<d<.6: ox=14*math.sin(d*90)*(1-(d-.35)/.25);oy=10*math.cos(d*80)*(1-(d-.35)/.25)
    cx=min(max(cx+ox,w/2),1536-w/2);cy=min(max(cy+oy,h/2),2688-h/2)
    fr=im.resize((W_,H_),Image.BILINEAR if z>1.42 else Image.LANCZOS,box=(cx-w/2,cy-h/2,cx+w/2,cy+h/2))
    fr=Image.fromarray((np.asarray(fr).astype('uint16')*MASK>>8).astype('uint8'))
    # flash at cut
    if d<.1 and k>0: fr=Image.blend(fr,Image.new('RGB',fr.size,'white'),.35*(1-d/.1))
    # title, letter by letter
    out=min(1,max(0,(e-.12-t)/.12)) if k<len(T)-1 else 1
    j=0;y=270 
    for line,col in s[2]:
        g,sz=glyphs(line,col)
        for i,x,gi in g:
            p=(d-.35-j*.045)/.22;j+=1
            if p>0: paste(fr,gi,540+x+gi.width/2,y+(1-back(p))*-60+4*math.sin(t*3+i*.5),.4+.6*back(p),(1-min(p,1))*25,min(1,p*2)*out)
        y+=sz*1.18
    ni=len(s[3])
    if ni:
        yi=(y+110) if s[2] else 330
        for i,nm in enumerate(s[3]):
            p=(d-(1.2 if s[2] else .5)-i*.5)/.28
            if p>0:
                ic=icon(nm);paste(fr,ic,540+(i-(ni-1)/2)*380,yi+8*math.sin(t*2.5+i),back(p),4*math.sin(t*2+i*2),out)
    for w_,x,y_ in ws:
        if x<=t<y_+(.0 if (w_,x,y_)!=ws[-1] else .35):
            p=(t-x)/.13;paste(fr,sub(w_),540,1235,.55+.45*back(p) if p<1 else 1)
    if t>END-.5: fr=Image.blend(fr,Image.new('RGB',fr.size),min(1,(t-END+.5)/.45))
    return fr
if __name__=='__main__':
    if sys.argv[1]=='still':
        ts=[float(x) for x in sys.argv[3:]];fs=[frame(x).resize((360,640)) for x in ts]
        c=min(6,len(fs));o=Image.new('RGB',(360*c,640*((len(fs)+c-1)//c)))
        for i,f in enumerate(fs):o.paste(f,(i%c*360,i//c*640))
        o.save(sys.argv[2]);sys.exit()
    p,n=int(sys.argv[2]),int(sys.argv[3]);F=int(END*FPS);r=range(F*p//n,F*(p+1)//n)
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-threads','1','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',sys.argv[1]],stdin=subprocess.PIPE)
    for i in r: ff.stdin.write(frame(i/FPS).tobytes())
    ff.stdin.close();sys.exit(ff.wait())
