"""Dos hojas de 2048 dibujadas por codigo para el PAR y sus casetas. Cada zona mide ancho x alto en metros."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as gf, zoom
N=2048; P={}                                               # nombre: (hoja, ancho m, alto m, px por metro)
def add(h,n,w,a,d): P[n]=[h,w,a,d]
E,C='Equipo','Casetas'
add(E,'panel',3.85,4.55,225); add(E,'panel_t',3.85,4.55,80); add(E,'tambor',5.97,.85,140); add(E,'foco_l',1.5,1.5,150); add(E,'foco_f',1.55,1.2,130); add(E,'piso',2.9,2.0,190)
add(E,'h_ne',5.3,3.9,115); add(E,'h_so',5.3,3.9,115); add(E,'h_no',5.0,3.9,115); add(E,'h_se',5.0,3.9,115); add(E,'h_techo',5.3,5.6,70); add(E,'h_puerta',.95,2.1,200)
add(E,'arm_f',2.2,1.5,180); add(E,'arm_l',2.2,1.5,110); add(E,'arm_t',2.2,2.2,70); add(E,'rayo',.17,.15,700); add(E,'radio',.17,.15,700); add(E,'placa',.72,.48,700)
for k in('rojo','blanco','galva','negro','gris','marron'): add(E,'t_'+k,2.0,.36,220)
add(C,'l_par',9.4,17.2,55); add(C,'l_ant',7.7,6.2,55); add(C,'l_bl',4.6,10.3,55); add(C,'l_be',5.0,8.6,55); add(C,'c_horm',6.0,.8,80)
add(C,'bl_l',5.0,3.2,110); add(C,'bl_f',2.6,3.2,110); add(C,'be_l',7.0,3.2,120); add(C,'be_f',2.9,3.2,120); add(C,'la_l',8.1,3.6,130); add(C,'la_f',3.6,3.6,130)
add(C,'tejado',9.9,4.9,60); add(C,'p_teal',.95,2.1,190); add(C,'p_osc',1.0,2.1,190); add(C,'dep',3.93,2.2,120); add(C,'dep_t',1.25,1.25,120); add(C,'equipo',1.7,1.3,150)
for k in('metal','oscuro','claro','horm','amarillo'): add(C,'c_'+k,2.0,.42,200)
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
for h in(E,C): pack(h)
def uv(n,u,v):
    h,w,a,d,(x,y,pw,pa)=P[n]; return ((x+min(max(u/w,0),1)*pw)/N,1-(y+(1-min(max(v/a,0),1))*pa)/N)
R=np.random.default_rng(22)
def ruido(h,w,s):
    k=max(1,int(s/3)); a=gf(R.standard_normal((h//k+3,w//k+3)),s/k,mode='wrap'); a/=a.std()+1e-9; return zoom(a,k,order=1)[:h,:w] if k>1 else a[:h,:w]
S=lambda *c:np.array(c,float)/255
ROJO,BLANCO,GALVA,NEGRO,GRIS,HORM=S(146,24,30),S(212,209,200),S(150,154,156),S(34,34,35),S(150,153,149),S(130,125,115)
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
    if n=='panel':                                          # reflector: tres por tres cuadros, planchas y tornillos
        i,j=np.minimum(U/w*3,2.999),np.minimum(V/a*3,2.999); col=liso(ROJO); s=lambda t:np.clip((np.abs(((t-1.5)))-.5)*w/3*d+.5,0,1); X,Y=s(i),s(j); q=X*(1-Y)+Y*(1-X); col=mezcla(col,q,BLANCO)
        col*=(1+.008*g+.01*f)[...,None]; col=mezcla(col,np.clip(chor-1,0,2)*.05,S(110,95,80)); ro-=.14
        for t in(w/3,2*w/3): linea(np.abs(U-t),.82,.002)
        for t in(a/3,2*a/3): linea(np.abs(V-t),.82,.002)
    elif n=='panel_t':
        col=liso(ROJO*.93)*(1+.03*g+.03*f)[...,None]; col=mezcla(col,np.clip(chor-.8,0,2)*.15,S(80,60,50))
        for t in np.arange(.32,w,.4): linea(np.abs(U-t),.7,-.02,.02)
        for t in np.arange(.38,a,.75): linea(np.abs(V-t),.7,-.02,.02)
    elif n=='tambor':
        col=pared(liso(ROJO),.35,.2); H=.0005*f; ro-=.12
        for t in(.09,.74): H+=.012*np.clip(1-(np.abs(V-t)/.05)**4,0,1); linea(np.abs(np.abs(V-t)-.05),.6,0)
        for t in np.arange(.1,w,.3317): r=np.hypot(U-t,V-.09); H+=.008*np.clip(1-(r/.02)**2,0,1)**.5; col=mezcla(col,np.exp(-((r-.021)/.006)**2)*.5,S(40,14,14))
        e=(np.abs(U-1.5)<.3)&(np.abs(V-.42)<.17); b=np.abs(np.maximum(np.abs(U-1.5)-.3,np.abs(V-.42)-.17)); linea(b,.4,.004)
    elif n=='foco_l':
        col=pared(liso(ROJO),0); ro-=.12; H=.0004*f; linea(np.abs(U-.75),.6,.003)
        for t in(.35,1.1): linea(np.abs(V-t),.6,.003)
    elif n=='foco_f':                                       # cara plana que mira al reflector: chapa roja con su marco atornillado
        col=pared(liso(ROJO*.96),0); ro-=.12; H=.0004*f; linea(np.abs(borde-.07),.55,.004); linea(np.abs(V-a/2),.75,.002)
        for t in np.arange(.1,w,.183):
            for v in(.035,a-.035): q=np.hypot(U-t,V-v); H+=.006*np.clip(1-(q/.012)**2,0,1)**.5; col=mezcla(col,np.exp(-((q-.013)/.004)**2)*.5,S(40,14,14))
    elif n=='piso':
        gx,gy=(U/.034)%1,(V/.1)%1; b=(gx<.24)|(gy<.08); col=np.where(b[...,None],MARRON*.95,S(22,18,17)); H=np.where(b,.004,0); e=borde<.05; col[e]=MARRON; H[e]=.004; col=col*(1+.05*g)[...,None]
    elif n in('h_ne','h_so'):                               # franjas de la foto (nordeste); la otra cara, igual por suponerlo
        col=liso(BLANCO); u=U if n=='h_ne' else w-U
        for p,q in((-.1,.05),(.33,.43),(.53,.61),(.71,.965)): col=franja(col,ROJO,p*w,q*w,u)
        col=mezcla(col,np.clip((np.minimum(u-.17*w,.25*w-u))*d+.5,0,1)*np.clip((V-2.93)*d+.5,0,1),ROJO)      # franja corta de arriba, en las dos fotos
        col=pared(col,.45,.45,.55); H=.0009*m+.0008*f; ro+=.12
    elif n=='h_no':                                         # cara a la pista: panos beis con greca de cuadros arriba y zocalo oscuro
        col=liso(BEIS); gre=liso(BLANCO)
        for k in range(1,8,2): gre=franja(gre,ROJO,w*k/8,w*(k+1)/8)
        q=np.clip((V-3.45)*d+.5,0,1); col=mezcla(col,q,gre); col=pared(col,.35,.45,.9); q=np.clip((.9-V)*d+.5,0,1); col=mezcla(col,q,S(66,64,66)*(1+.03*f)[...,None]); H=.0007*m
        linea(np.where((V>.9)&(V<3.45),np.abs(U-w*.55),9),.5,.005,.012); col=mezcla(col,np.clip(.045-np.abs(V-3.42),0,.03)*33,S(92,40,40)); linea(np.abs(V-.9),.55,.004)
    elif n=='h_se':
        col=liso(BLANCO)
        for k in range(0,7,2): col=franja(col,ROJO,w*k/7,w*(k+1)/7)
        col=pared(col,.45,.45,.55); H=.0009*m+.0008*f; ro+=.12
    elif n in('h_techo','tejado'):                          # chapa ondulada: las ondas van hacia el alero
        c=S(84,94,84) if n=='h_techo' else TEJA; t=(U/.19)%1; o=np.clip(1-np.abs(t-.5)/.18,0,1); H=.022*o; col=liso(c)*(1+.05*g+.04*f)[...,None]*(.86+.14*o)[...,None]; ro-=.05; col=mezcla(col,np.clip(.6*g+.5*f-.8,0,1)*.4,S(120,110,95))
        for t in(a*.33,a*.67): linea(np.abs(V-t),.6,.002)
    elif n in('h_puerta','p_teal','p_osc'):
        col=pared(liso({'h_puerta':GRIS*1.02,'p_teal':TEAL,'p_osc':S(58,44,42)}[n]),.4,.35); ro-=.1; H=np.where(borde<.05,.006,0); linea(np.abs(borde-.05),.6,0); lamas((U>.22)&(U<w-.22)&(V>.28)&(V<.62),.04,.008)
        e=(np.abs(U-(w-.1))<.02)&(np.abs(V-1.05)<.08); col[e]=GALVA; H[e]=.02
    elif n[:4]=='arm_':
        col=pared(liso(S(176,178,170)),.35,.3); ro-=.1; H=.0005*m
        if n=='arm_f':
            for t in(.73,1.47): linea(np.abs(U-t),.3,.004,.005)
            linea(np.abs(borde-.04),.5,.003); lamas((np.abs((U%.733)-.366)<.24)&(V>.95)&(V<1.25),.05,.01)
            for t in(.62,1.36,2.1): e=(np.abs(U-t)<.012)&(np.abs(V-.72)<.07); col[e]*=.3
        elif n=='arm_t': linea(np.abs(borde-.05),.6,.003)
    elif n=='placa':                                        # mismo formato que la del TACAN y la del VOR
        k=2; im=Image.new('RGB',(pw*k,pa*k),(233,231,224)); dd=ImageDraw.Draw(im); az,q=(25,45,110),pw*k/720; W2,H2=pw*k,pa*k
        dd.rounded_rectangle([14*q,14*q,W2-14*q,H2-14*q],16*q,outline=az,width=int(6*q)); dd.rounded_rectangle([20*q,20*q,W2-20*q,132*q],10*q,fill=az)
        for t,yy,c_,c in(('TORREJÓN GCA',76,66,(238,236,228)),('RADAR PAR',202,104,(38,38,40)),('RAYTHEON AN/GPN-22',300,46,(38,38,40)),('BANDA X   9.0-9.2 GHz',356,44,(38,38,40)),('PROHIBIDO EL PASO',416,46,(170,28,28))): dd.text((W2/2,yy*q),t,font=F(int(c_*q)),fill=c,anchor='mm')
        col=np.asarray(im.resize((pw,pa),Image.LANCZOS)).astype(float)/255*(1+.012*f)[...,None]; ro-=.22
    elif n in('rayo','radio'): col=np.asarray(tri(2*pw/170,2*pw,n=='rayo').resize((pw,pa),Image.LANCZOS)).astype(float)/255; ro-=.2
    elif n[:2]=='l_':                                       # losas, con juntas cada 3,5 m aprox.
        col=liso(HORM)*(1+.02*g+.02*f+.02*m)[...,None]; H=.0009*m+.0006*f; ro+=.25
        for L,u in((w,U),(a,V)):
            k=max(1,round(L/3.5))
            for t in range(1,k): linea(np.abs(u-L*t/k),.6,.006,.014)
        col=mezcla(col,np.clip(.6*g+.5*f-1.2,0,1)*.15,S(104,92,76)); col=mezcla(col,np.clip(1-borde/.35+.4*f,0,1)*.3,S(128,106,80))
    elif n in('bl_l','bl_f'): col=pared(liso(CLARO),.5,.5,.6); H=.0012*m+.0012*f; ro+=.2
    elif n in('be_l','be_f'): col=pared(liso(TOSTADO),.45,.5,.6); H=.0012*m+.0012*f; ro+=.2; e=np.clip((V-2.98)*d+.5,0,1); col=mezcla(col,e,TOSTADO*.8)
    elif n in('la_l','la_f'):                               # ladrillo visto a soga: hiladas de 7 cm, piezas de 25 cm
        fi=np.floor(V/.07).astype(int); uu=U/.25+.5*(fi%2); co=np.floor(uu).astype(int); fv,fu=(V/.07)%1,uu%1; j=np.minimum(np.minimum(fv,1-fv)*.07,np.minimum(fu,1-fu)*.25); t=R.standard_normal((fi.max()+2,co.max()+2))[fi,co]
        col=liso(LADR)*(1+.075*t+.03*g+.02*m)[...,None]; q=np.clip(1.4-j/.0045,0,1); col=mezcla(col,q*.75,S(150,128,108)); H=.004*(1-q)+.0006*m; ro+=.22; col=mezcla(col,np.clip(1-(V-.6)/.5+.35*f,0,1)**1.6*.4,S(118,96,76)); col=mezcla(col,np.clip(chor-.9,0,2)*np.clip((V-1.4)/2.2,0,1)*.22,S(80,62,54))
    elif n in('dep','dep_t'):
        col=pared(liso(AMAR),0); ro-=.2; col=mezcla(col,np.clip(chor-.6,0,2)*.1,S(120,80,40)); H=.0003*f
        if n=='dep':
            for t in(.55,1.1,1.65): linea(np.abs(V-t),.75,-.002,.008)
        q=(f+.6*m-2.6)*1.5; col=mezcla(col,q,S(120,70,35))
    elif n=='equipo':
        col=pared(liso(S(74,82,88)),.3,.3); H=.0005*m; lamas((U>.15)&(U<w-.15)&(V>.25)&(V<a-.2),.08,.03)
    else:
        b={'t_rojo':ROJO,'t_blanco':BLANCO,'t_galva':GALVA,'t_negro':NEGRO,'t_gris':GRIS,'t_marron':MARRON,'c_metal':GALVA,'c_oscuro':S(72,48,42),'c_claro':CLARO,'c_horm':HORM,'c_amarillo':AMAR}[n]
        col=liso(b)*(1+(.035 if n[0]=='c' or n=='t_marron' else .012)*g+.015*f+.01*m)[...,None]; H=.0004*f+.0002*m; ro-=.08
        if n in('t_marron','c_oscuro'): q=(f+.6*m-2.8)*1.6; col=mezcla(col,q,S(104,58,34)); ro=ro+.25*np.clip(q,0,1)
        if n in('t_galva','c_metal'): me[:]=.75; ro[:]=.48+.05*f
        if n=='c_horm': ro[:]=.88; H=.0009*m+.0006*f
    return np.clip(col,0,1),np.clip(ro,.15,.95),me,H
SIN={'rayo','radio','placa','c_horm','panel','l_par','l_ant','l_bl','l_be','foco_l','bl_l','bl_f','be_l','be_f','la_l','la_f'}   # zonas repetidas o con la sombra dada por el simulador
def RELIEVE(n): return 0 if n in('t_rojo','t_blanco','t_galva','t_gris','t_negro') else .3 if n=='c_horm' or n[:2] in('l_','bl','be') or n[:3] in('h_n','h_s','arm') else .12 if n[:2] in('t_','c_') else 1      # visto en el simulador: con mas, la chapa parece martillada
def hojas(ao=None):
    out={}
    for h in(E,C):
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
        for s,a in k.items(): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{d}/LETO_PAR_{h}_{s}.png')
if __name__=='__main__':
    import sys,time; t=time.time(); guarda(sys.argv[1]); print('ok',round(time.time()-t,1),'s')
