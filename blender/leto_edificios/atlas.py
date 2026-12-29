"""Una hoja de 2048 dibujada por codigo para las torres de radio, la nave y la caseta del recinto del INTA. Cada zona mide ancho x alto en metros."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as gf, zoom
N=2048; P={}                                               # nombre: (hoja, ancho m, alto m, px por metro)
def add(h,n,w,a,d): P[n]=[h,w,a,d]
E='Equipo'
add(E,'ladr',6.5,3.7,140); add(E,'hastial',6.4,4.65,140); add(E,'bov',4.9,8.6,95); add(E,'chapa',6.7,5.2,90); add(E,'puerta',1.0,2.1,200); add(E,'puerta_r',.95,1.9,200)
add(E,'puerta_b',2.4,1.95,190); add(E,'vent',1.4,1.35,200); add(E,'vent2',1.1,1.0,200); add(E,'l_horm',6.0,5.6,90); add(E,'c_horm',6.0,1.5,80)
for k in('rojo','blanco','galva','negro','gris'): add(E,'t_'+k,2.0,.36,220)
def pack(h):
    L=sorted((n for n in P if P[n][0]==h),key=lambda n:-P[n][2]*P[n][3]); G=6; sky=[(0,0,N)]
    for n in L:
        w,a=[int(round(x*P[n][3])) for x in P[n][1:3]]; W,H=w+G,a+G; best=None
        for i,(x,y,l) in enumerate(sky):
            if x+W>N: continue
            j,yy,r=i,0,W
            while r>0: yy=max(yy,sky[j][1]); r-=sky[j][2]; j+=1
            if yy+H<=N and (best is None or yy+H<best[0]): best=(yy+H,x,yy)
        assert best,f'no cabe {n} en {h}'
        _,x,y=best; P[n]+=[(x+G//2,y+G//2,w,a)]; new=[]
        for sx,sy,sl in sky:
            if sx+sl<=x or sx>=x+W: new.append((sx,sy,sl)); continue
            if sx<x: new.append((sx,sy,x-sx))
            if sx+sl>x+W: new.append((x+W,sy,sx+sl-x-W))
        new.append((x,y+H,W)); sky=sorted(new)
pack(E)
def uv(n,u,v):
    h,w,a,d,(x,y,pw,pa)=P[n]; return ((x+min(max(u/w,0),1)*pw)/N,1-(y+(1-min(max(v/a,0),1))*pa)/N)
R=np.random.default_rng(22)
def ruido(h,w,s):
    k=max(1,int(s/3)); a=gf(R.standard_normal((h//k+3,w//k+3)),s/k,mode='wrap'); a/=a.std()+1e-9; return zoom(a,k,order=1)[:h,:w] if k>1 else a[:h,:w]
S=lambda *c:np.array(c,float)/255
NARANJA,ROJO,BLANCO,GALVA,NEGRO,GRIS,HORM=S(176,44,22),S(152,26,28),S(216,214,206),S(150,154,156),S(34,34,35),S(150,153,149),S(130,125,115)
BEIS,MARRON,TOSTADO,LADR,TEAL,CLARO,AMAR,TEJA=S(140,124,102),S(86,42,35),S(142,121,104),S(152,86,62),S(28,82,86),S(214,208,194),S(214,146,22),S(112,72,58)
F=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',n)
def pinta(n):
    h,w,a,d,(x,y,pw,pa)=P[n]; V,U=np.mgrid[0:pa,0:pw].astype(float); U=(U+.5)/pw*w; V=a-(V+.5)/pa*a
    ro=np.full((pa,pw),.62); me=np.zeros((pa,pw)); H=np.zeros((pa,pw)); g=ruido(pa,pw,max(1.5,min(d*.35,pa*.3))); f=ruido(pa,pw,max(1,d*.05)); m=ruido(pa,pw,1.2)
    chor=gf(R.standard_normal((pa,pw)),(min(d*.45,pa*.25),max(1,d*.012))); chor/=chor.std(); borde=np.minimum(np.minimum(U,w-U),np.minimum(V,a-V))
    liso=lambda c:np.broadcast_to(c,(pa,pw,3)).copy()
    def mezcla(c,q,t): q=np.clip(q,0,1)[...,None]; return c*(1-q)+t*q
    def franja(c,t,u0,u1,u=U): return mezcla(c,np.clip((np.minimum(u-u0,u1-u))*d+.5,0,1),t)      # borde recto y limpio
    def pared(c,sucio=.4,tierra=.45,z0=0):
        c=c*(1+.016*g+.012*f)[...,None]; c=mezcla(c,np.clip(chor-.9,0,2)*np.clip((V-a*.35)/a,0,1)*.22,S(95,85,72)); return mezcla(c,np.clip(1-(V-z0)/tierra+.16*f,0,1)**1.6*sucio*.8,S(132,112,88))
    def lamas(r,paso=.045,p=.01):
        nonlocal H,col; l=(V/paso)%1; H=np.where(r,p*l,H); col=np.where(r[...,None],col*(.58+.42*l)[...,None],col)
    def linea(q,k=.4,p=.004,an=.004): 
        nonlocal H,col; e=np.exp(-(q/an)**2); col=col*(1-(1-k)*e)[...,None]; H=H-p*e
    def ladrillo(c,bl=.25,ba=.07,junta=S(120,108,96)):       # ladrillo a soga, con cada pieza de un tono
        nonlocal H
        fi=np.floor(V/ba).astype(int); uu=U+(fi%2)*bl/2; co=np.floor(uu/bl).astype(int); q=R.standard_normal((400,400)); t=q[fi%400,co%400]; e=np.minimum(np.minimum(uu%bl,bl-uu%bl),np.minimum(V%ba,ba-V%ba)); j=np.clip(1-(e-.004)*d*.8,0,1)
        H=.004*(1-j)+.0006*m; c=c*(1+.10*t+.03*m)[...,None]; return mezcla(c,j*.75,junta)
    def hueco(c,u0,u1,v0,v1,marco,cristal,p=.05):            # ventana: marco claro y cristal oscuro
        nonlocal H,ro
        q=(U>u0)&(U<u1)&(V>v0)&(V<v1); i=(U>u0+p)&(U<u1-p)&(V>v0+p)&(V<v1-p); c=np.where(q[...,None],marco*(1+.02*f)[...,None],c); c=np.where(i[...,None],cristal*(1+.10*g+.25*(V-v0)/(v1-v0))[...,None],c); H=np.where(q,.01,H); H=np.where(i,-.01,H); ro=np.where(i,.22,np.where(q,.5,ro)); return c
    if n=='ladr': col=pared(ladrillo(liso(S(126,62,44))),.5,.45,.6); ro+=.22
    elif n=='hastial':                                      # enfoscado gris claro, manchado bajo la curva
        col=pared(liso(S(178,170,156)),.6,.6,.6); H=.0012*m+.001*f; ro+=.22; col=mezcla(col,np.clip(.8*g+.5*f-.8,0,1)*.28,S(120,112,100))
        yy=.6+1.85+2.2*np.sqrt(np.clip(1-((U-3.2)/3.2)**2,0,1)); col=mezcla(col,np.clip(1-(yy-V)/.35+.35*f,0,1)*.4*(V>1.6),S(92,88,80))
    elif n=='bov':                                          # placas de fibrocemento viejas, con ondas finas a lo largo de la curva y liquenes; la cumbre, mas clara
        col=liso(S(104,106,104))*(1+.07*g+.07*f+.04*m)[...,None]; ro+=.25; H=.004*np.sin(2*np.pi*U/.177); col*=(1+.07*np.sin(2*np.pi*U/.177))[...,None]
        col=mezcla(col,np.clip(.8*ruido(pa,pw,d*.22)+.5*f-.45,0,1)*.55,S(58,60,56)); col=mezcla(col,np.clip(.8*ruido(pa,pw,d*.12)+.4*m-1.1,0,1)*.6,S(158,152,128))
        for t in np.arange(1.07,8.6,1.075): linea(np.abs(V-t),.55,.006,.012)
        col=mezcla(col,np.clip((.42-np.abs(V-4.3))*6,0,1)*.7,S(164,164,158))
    elif n=='chapa':                                        # chapa grecada azul oscura, gastada
        col=liso(S(40,74,94))*(1+.05*g+.04*f)[...,None]; ro+=.14; k=(U/.25)%1; H=.012*np.clip(np.minimum(k,1-k)*8-1.2,0,1); col*=(1-.10*np.exp(-((k-.12)/.05)**2)-.10*np.exp(-((k-.88)/.05)**2))[...,None]
        col=mezcla(col,np.clip(chor-.7,0,2)*.25,S(104,108,106)); col=mezcla(col,np.clip(.7*g+.6*f-1.1,0,1)*.3,S(112,98,80)); linea(np.abs(V-2.6),.7,.004,.008)
    elif n=='puerta':
        col=pared(liso(GRIS*.9),.4,.35); ro-=.1; H=np.where(borde<.05,.006,0); linea(np.abs(borde-.05),.6,0); lamas((U>.22)&(U<w-.22)&(V>.28)&(V<.62),.04,.008); e=(np.abs(U-(w-.1))<.02)&(np.abs(V-1.05)<.08); col[e]=GALVA; H[e]=.02
    elif n=='puerta_r':
        col=pared(liso(S(112,24,24)),.4,.3); H=np.where(borde<.05,.006,0); linea(np.abs(borde-.05),.6,0); e=(np.abs(U-(w-.1))<.02)&(np.abs(V-1.0)<.08); col[e]=GALVA; H[e]=.02
    elif n=='puerta_b':                                     # puerta blanca con dos vidrios, uno sobre otro
        col=pared(liso(BLANCO),.35,.3); 
        for t in(.55,1.85): linea(np.abs(U-t),.45,.006)
        for v0,v1 in((.35,.9),(1.1,1.75)): col=hueco(col,.75,1.65,v0,v1,BLANCO*.94,S(34,38,42))
    elif n in('vent','vent2'):
        col=hueco(liso(BLANCO*.95),0,w,0,a,BLANCO*.95,S(30,36,42),.07)
        q=np.abs(U-w/2)<.035; col[q]=BLANCO*.93; H[q]=.01; ro[q]=.5; linea(np.abs(borde-.07),.5,.002)
    elif n[:2]=='l_':                                       # losas, con juntas cada 3,5 m aprox.
        col=liso(HORM)*(1+.02*g+.02*f+.02*m)[...,None]; H=.0009*m+.0006*f; ro+=.25
        for L,u in((w,U),(a,V)):
            k=max(1,round(L/3.5))
            for t in range(1,k): linea(np.abs(u-L*t/k),.6,.006,.014)
        col=mezcla(col,np.clip(.6*g+.5*f-1.2,0,1)*.15,S(104,92,76)); col=mezcla(col,np.clip(1-borde/.35+.4*f,0,1)*.3,S(128,106,80))
    else:
        b={'t_rojo':ROJO,'t_blanco':BLANCO,'t_galva':GALVA,'t_negro':NEGRO,'t_gris':GRIS,'c_horm':HORM}[n]
        col=liso(b)*(1+(.035 if n[0]=='c' or n=='t_marron' else .012)*g+.015*f+.01*m)[...,None]; H=.0004*f+.0002*m; ro-=.08
        if n in('t_marron','c_oscuro'): q=(f+.6*m-2.8)*1.6; col=mezcla(col,q,S(104,58,34)); ro=ro+.25*np.clip(q,0,1)
        if n in('t_galva','c_metal'): me[:]=.75; ro[:]=.48+.05*f
        if n=='c_horm': ro[:]=.88; H=.0009*m+.0006*f
    return np.clip(col,0,1),np.clip(ro,.15,.95),me,H
SIN={'c_horm','l_horm','ladr','bov','chapa'}   # zonas repetidas o con la sombra dada por el simulador
def RELIEVE(n): return 0 if n[:2]=='t_' else .3 if n[:2] in('l_','c_','la','ha') else 1      # visto en el simulador: con mas, la chapa parece martillada
def hojas(ao=None):
    out={}
    for h in(E,):
        A=np.zeros((N,N,3)); A[:]=S(120,110,100); Ro=np.full((N,N),.7); Me=np.zeros((N,N)); No=np.zeros((N,N,3)); No[...,2]=1; O=np.ones((N,N))
        for n in [n for n in P if P[n][0]==h]:
            d=P[n][3]; x,y,w,a=P[n][4]; c,r,m,H=pinta(n); H=H*RELIEVE(n); gy,gx=np.gradient(H*d); q=np.dstack([-gx,gy,np.ones_like(gx)]); q/=np.linalg.norm(q,axis=2,keepdims=True); o=np.ones((a,w))
            if ao is not None and n[:2] not in('t_','c_') and n not in SIN: o=np.clip(ao[h][y:y+a,x:x+w],0,1); c=c*(1-.36*(1-o))[...,None]
            G=3; iy=np.clip(np.arange(-G,a+G),0,a-1); ix=np.clip(np.arange(-G,w+G),0,w-1); sl=(slice(y-G,y+a+G),slice(x-G,x+w+G)); ii=np.ix_(iy,ix)
            A[sl],Ro[sl],Me[sl],No[sl],O[sl]=c[ii],r[ii],m[ii],q[ii],o[ii]
        out[h]=dict(ALBD=A,COMP=np.dstack([O,Ro,Me]),NORM=No*.5+.5)
    return out
def guarda(d,ao=None):
    os.makedirs(d,exist_ok=True)
    for h,k in hojas(ao).items():
        for s,a in k.items(): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{d}/LETO_EDI_{h}_{s}.png')
if __name__=='__main__':
    import sys,time; t=time.time(); guarda(sys.argv[1]); print('ok',round(time.time()-t,1),'s')
