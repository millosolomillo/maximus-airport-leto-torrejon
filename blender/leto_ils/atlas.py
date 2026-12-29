"""Una hoja de 2048 dibujada por codigo para el ILS: localizador, senda con su DME y casetas. Cada zona mide ancho x alto en metros."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as gf, zoom
DIP=(.25,.62,1.0,1.4,1.82,2.27,2.62)                       # varillas de cada antena, desde atras
N=2048; P={}                                               # nombre: (hoja, ancho m, alto m, px por metro)
def add(h,n,w,a,d): P[n]=[h,w,a,d]
E='Equipo'
add(E,'muro_l',6.2,3.6,135); add(E,'muro_c',5.7,3.6,135); add(E,'techo',6.7,6.2,70); add(E,'puerta',1.0,2.1,200); add(E,'rejilla',.9,.6,200); add(E,'ac',.85,.65,220)
add(E,'caja_f',1.3,.8,260); add(E,'lpd',2.74,.22,480); add(E,'eq_f',5.3,1.7,120); add(E,'eq_l',2.6,1.7,120); add(E,'eq_t',5.3,2.6,60); add(E,'l_horm',6.0,5.6,90)
add(E,'placa_loc',.72,.48,700); add(E,'placa_gp',.72,.48,700); add(E,'rayo',.17,.15,700); add(E,'radio',.17,.15,700); add(E,'c_horm',6.0,1.5,80)
for k in('rojo','naranja','blanco','galva','negro','gris'): add(E,'t_'+k,2.0,.36,220)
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
def tri(q,W,rayo):
    im=Image.new('RGB',(W,int(W*.15/.17)),(222,219,210)); d=ImageDraw.Draw(im); g=(25,25,25); d.polygon([(85*q,6*q),(164*q,143*q),(6*q,143*q)],fill=g); d.polygon([(85*q,24*q),(148*q,134*q),(22*q,134*q)],fill=(238,182,20))
    if rayo: d.polygon([(92*q,44*q),(66*q,92*q),(84*q,92*q),(74*q,128*q),(106*q,80*q),(88*q,80*q)],fill=g)
    else:
        cx,cy=85*q,84*q; d.polygon([(cx,cy),(cx+13*q,128*q),(cx-13*q,128*q)],fill=g); d.ellipse([cx-7*q,cy-7*q,cx+7*q,cy+7*q],fill=g)
        for r in(15,25,35):
            for z0 in(-32,148): d.arc([cx-r*q,cy-r*q,cx+r*q,cy+r*q],z0,z0+64,fill=g,width=int(5*q))
    return im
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
    if n[:4]=='muro': col=pared(liso(S(204,201,191)),.45,.5,.6); H=.0012*m+.001*f; ro+=.2; linea(np.abs(V-.72),.8,.002)
    elif n=='techo':                                        # tela asfaltica casi negra, con sus solapes
        col=liso(S(40,42,46))*(1+.05*g+.05*f+.03*m)[...,None]; ro+=.2; H=.0008*m; col=mezcla(col,np.clip(.7*g+.4*f-.9,0,1)*.25,S(92,88,80))
        for t in np.arange(1,w,1.0): linea(np.abs(U-t),.75,-.002,.02)
    elif n=='puerta':
        col=pared(liso(GRIS*.98),.4,.35); ro-=.1; H=np.where(borde<.05,.006,0); linea(np.abs(borde-.05),.6,0); lamas((U>.22)&(U<w-.22)&(V>.28)&(V<.62),.04,.008); e=(np.abs(U-(w-.1))<.02)&(np.abs(V-1.05)<.08); col[e]=GALVA; H[e]=.02
    elif n=='rejilla': col=pared(liso(GRIS*.95),.2); linea(np.abs(borde-.04),.5,.003); lamas(borde>.05,.05,.012)
    elif n=='ac':
        col=pared(liso(S(206,204,196)),.2); q=np.hypot(U-w*.4,V-a/2); r=q<.26; col=np.where(r[...,None],S(38,40,42)*(1+.5*(np.sin(q*2*np.pi/.03)>.3))[...,None],col); H=np.where(r,-.01,0); linea(np.abs(q-.265),.5,.004); linea(np.abs(borde-.02),.7,.002)
    elif n=='caja_f':                                      # armario de reparto: una puerta con dos cierres
        col=pared(liso(BLANCO),.25,.2); linea(np.abs(borde-.045),.4,.005); linea(np.abs(borde-.012),.75,.002)
        for x0,y0 in((w/2,.1),(w/2,.7),(.12,.68)): q=np.hypot(U-x0,V-y0); r=q<.022; col[r]=S(46,46,48); H[r]=.006
    elif n=='lpd':                                         # costado de la antena: chapa con la pestana de la tapa y sus tornillos
        col=mezcla(liso(NARANJA)*(1+.03*g+.02*f)[...,None],np.clip(chor-.8,0,2)*.3,NARANJA*.62); ro-=.12; H=.0003*m; linea(np.abs(V-(a-.022)),.45,.003,.003); linea(np.abs(V-.012),.6,.002,.003)
        for t in np.arange(.08,w,.129): q=np.hypot(U-t,V-(a-.011)); r=q<.0065; col[r]=S(196,176,150); H[r]=.004; linea(np.abs(q-.0085),.6,0,.002)
        for k in range(7): col=mezcla(col,np.exp(-((U-DIP[k])/.012)**2)*(V<a*.5)*.35*(1+.3*f),NARANJA*.45)      # churretes bajo cada varilla
    elif n[:3]=='eq_':
        col=pared(liso(S(178,174,160)),.35,.3); ro-=.05; H=.0005*m; linea(np.abs(borde-.04),.6,.003)
        if n!='eq_t':
            k=max(1,round(w/.88))
            for t in range(1,k): linea(np.abs(U-w*t/k),.35,.004)
            if n=='eq_f': lamas((np.abs((U%(w/k))-w/k/2)<.28)&(V>.95)&(V<1.4),.05,.01)
    elif n[:6]=='placa_':                                        # mismo formato que la del TACAN, la del VOR y la del PAR
        k=2; im=Image.new('RGB',(pw*k,pa*k),(233,231,224)); dd=ImageDraw.Draw(im); az,q=(25,45,110),pw*k/720; W2,H2=pw*k,pa*k
        dd.rounded_rectangle([14*q,14*q,W2-14*q,H2-14*q],16*q,outline=az,width=int(6*q)); dd.rounded_rectangle([20*q,20*q,W2-20*q,132*q],10*q,fill=az)
        T={'placa_loc':('LOCALIZADOR','ITJA','109.50 MHz','ILS CAT I   PISTA 22'),'placa_gp':('SENDA / DME','ITJA','GP 332.60 MHz   3.0°','DME CH 32X   PISTA 22')}[n]
        for t,yy,c_,c in((T[0],76,66,(238,236,228)),(T[1],202,122,(38,38,40)),(T[2],302,46,(38,38,40)),(T[3],356,42,(38,38,40)),('PROHIBIDO EL PASO',416,46,(170,28,28))): dd.text((W2/2,yy*q),t,font=F(int(c_*q)),fill=c,anchor='mm')
        col=np.asarray(im.resize((pw,pa),Image.LANCZOS)).astype(float)/255*(1+.012*f)[...,None]; ro-=.22
    elif n in('rayo','radio'): col=np.asarray(tri(2*pw/170,2*pw,n=='rayo').resize((pw,pa),Image.LANCZOS)).astype(float)/255; ro-=.2
    elif n[:2]=='l_':                                       # losas, con juntas cada 3,5 m aprox.
        col=liso(HORM)*(1+.02*g+.02*f+.02*m)[...,None]; H=.0009*m+.0006*f; ro+=.25
        for L,u in((w,U),(a,V)):
            k=max(1,round(L/3.5))
            for t in range(1,k): linea(np.abs(u-L*t/k),.6,.006,.014)
        col=mezcla(col,np.clip(.6*g+.5*f-1.2,0,1)*.15,S(104,92,76)); col=mezcla(col,np.clip(1-borde/.35+.4*f,0,1)*.3,S(128,106,80))
    else:
        b={'t_rojo':ROJO,'t_naranja':NARANJA,'t_blanco':BLANCO,'t_galva':GALVA,'t_negro':NEGRO,'t_gris':GRIS,'c_horm':HORM}[n]
        col=liso(b)*(1+(.035 if n[0]=='c' or n=='t_marron' else .012)*g+.015*f+.01*m)[...,None]; H=.0004*f+.0002*m; ro-=.08
        if n in('t_marron','c_oscuro'): q=(f+.6*m-2.8)*1.6; col=mezcla(col,q,S(104,58,34)); ro=ro+.25*np.clip(q,0,1)
        if n in('t_galva','c_metal'): me[:]=.75; ro[:]=.48+.05*f
        if n=='c_horm': ro[:]=.88; H=.0009*m+.0006*f
    return np.clip(col,0,1),np.clip(ro,.15,.95),me,H
SIN={'rayo','radio','placa_loc','placa_gp','c_horm','l_horm','muro_l','muro_c'}   # zonas repetidas o con la sombra dada por el simulador
def RELIEVE(n): return 0 if n[:2]=='t_' else .3 if n[:2] in('l_','c_','mu','eq','lp') else 1      # visto en el simulador: con mas, la chapa parece martillada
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
        for s,a in k.items(): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{d}/LETO_ILS_{h}_{s}.png')
if __name__=='__main__':
    import sys,time; t=time.time(); guarda(sys.argv[1]); print('ok',round(time.time()-t,1),'s')
