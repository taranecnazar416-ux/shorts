import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from story import *
sr=44100;N=int(END*sr);rng=np.random.default_rng(1)
mus=np.zeros(N+sr*3);fx=np.zeros(N+sr*3)
def add(b,x,t,g=1):
    i=int(t*sr); x=x[:max(0,len(b)-i)]; b[i:i+len(x)]+=x*g
def f(n):return 440*2**((n-69)/12)
def filt(x,c,k='low'):return sosfilt(butter(2,c,k,fs=sr,output='sos'),x)
def pluck(n,d=.5,br=2500):   # Karplus-like pizzicato via decaying harmonics
    t=np.arange(int(d*sr))/sr;x=0
    for h in range(1,9): x=x+np.sin(2*np.pi*f(n)*h*t+h)*np.exp(-t*(6+4*h))/h**1.1
    x[:200]*=np.linspace(0,1,200); x[-200:]*=np.linspace(1,0,200); return x
def piano(n,d=.35):
    t=np.arange(int(d*sr))/sr;x=0
    for h in range(1,7):
        for det in(-.0015,.0018): x=x+np.sin(2*np.pi*f(n)*h*(1+det)*t)*np.exp(-t*(3+2.2*h))/h**1.3
    x[:60]*=np.linspace(0,1,60); x[-300:]*=np.linspace(1,0,300); return x*.5
def noise(d,c,k,dec):
    n=int(d*sr);return filt(rng.normal(size=n),c,k)*np.exp(-np.arange(n)/sr*dec)
# original sneaky silent-film ragtime in A minor, 126 bpm, swung 8ths
b=60/126
prog=[(45,[57,60,64]),(45,[57,60,64]),(50,[57,62,65]),(52,[56,59,62]),(45,[57,60,64]),(41,[57,60,65]),(47,[57,62,65]),(52,[56,59,64])]
mel=[[69,0,72,71,69,0,64,0],[69,71,72,76,75,0,76,0],[77,0,74,77,76,74,72,71],[71,0,68,71,64,0,0,0],
     [69,0,72,71,69,0,76,0],[77,76,75,76,72,0,69,0],[74,0,71,74,77,0,74,71],[68,71,76,74,71,0,64,0]]
bar=0
while bar*4*b<END+1:
    t0=bar*4*b;ro,ch=prog[bar%8];sec=(bar//8)
    for q in range(4):
        t=t0+q*b
        if q%2==0:
            add(mus,pluck(ro if q==0 else ro+7 if ro<45 else ro-5,.6),t,.55); add(mus,noise(.12,120,'low',30),t,1.6)
        else:
            for c in ch: add(mus,piano(c,.22),t,.20)
            add(mus,noise(.09,2500,'high',45),t,.10)
        add(mus,noise(.03,7000,'high',120),t+b*.66,.07)
    for e,n in enumerate(mel[bar%8]):
        if n:
            t=t0+(e//2)*b+(b*.66 if e%2 else 0)
            add(mus,pluck(n,.45),t,.42)
            if sec%2: add(mus,piano(n+12,.3),t,.22)
    bar+=1
# fx
def whoosh():
    n=int(.35*sr);x=rng.normal(size=n);e=np.sin(np.linspace(0,np.pi,n))**2
    return filt(filt(x,3500),500,'high')*e
def pop(p=1):
    t=np.arange(int(.09*sr))/sr;return np.sin(2*np.pi*(500*p*t+1800*t*t))*np.exp(-t*45)
def boom():
    t=np.arange(int(.7*sr))/sr;return np.sin(2*np.pi*(45*t+9*(1-np.exp(-t*18))))*np.exp(-t*6)
def typ():return noise(.03,3000,'high',160)
def ring():
    t=np.arange(int(.9*sr))/sr;return (np.sin(2*np.pi*1330*t)+.7*np.sin(2*np.pi*1680*t))*(np.sin(2*np.pi*22*t)>0)*np.minimum(1,(.9-t)*20)*np.minimum(1,t*200)
def siren():
    t=np.arange(int(1.6*sr))/sr;fr=np.where((t//.4)%2==0,435,580);return filt(np.sign(np.sin(2*np.pi*np.cumsum(fr)/sr)),1500)*np.minimum(1,(1.6-t)*4)
def shovel():return noise(.25,[900,5000],'band',14)
def clap():
    x=np.zeros(int(2.4*sr))
    for _ in range(260): add(x,noise(.03,[900,4000],'band',140),rng.uniform(0,2.3),rng.uniform(.3,1))
    return x*np.minimum(1,np.linspace(0,6,len(x)))*np.linspace(1,.1,len(x))
def meow(): 
    t=np.arange(int(.55*sr))/sr;fr=520+330*np.sin(np.pi*np.minimum(t/.5,1));ph=2*np.pi*np.cumsum(fr)/sr
    return sum(np.sin(ph*h)*a for h,a in((1,1),(2,.7),(3,.5),(4,.2)))*np.sin(np.pi*t/.55)**.7
ti={}
for s,(a,e,ws) in zip(SC,T):
    if a>0: add(fx,whoosh(),a-.17,.5)
    for w,x,y in ws: add(fx,typ(),x,.10)
    if s[2]:
        add(fx,boom(),a+.35,.55)
        n=sum(len(q[0]) for q in s[2])
        for i in range(n): add(fx,typ(),a+.35+i*.045,.22)
    for i,_ in enumerate(s[3]): add(fx,pop(1+.25*i),a+ICT(s,i) if 0 else a+(1.2 if s[2] else .5)+i*.5,.6)
    ti[s[0]]=(a,e)
for k in(.3,1.1,1.9): add(fx,shovel(),ti['01'][0]+k,.35)
add(fx,ring(),ti['05'][0]+.3,.13);add(fx,meow(),ti['03'][0]+1.9,.13)
add(fx,siren(),ti['08'][0]+.1,.10);add(fx,shovel(),ti['11'][0]+.6,.4)
add(fx,clap(),ti['12'][0]+1.6,.35)
mus=mus/np.abs(mus).max();fx=fx
x=mus*.6+fx*.8
# small room
r=np.zeros_like(x)
for d,g in((.031,.16),(.047,.12),(.071,.08)): k=int(d*sr);r[k:]+=x[:-k]*g
x=np.tanh((x+r)*1.3)[:N];m=int(.8*sr);x[-m:]*=np.linspace(1,0,m)
wavfile.write('out/a.wav',sr,(x/np.abs(x).max()*.9*32767).astype('int16'))
