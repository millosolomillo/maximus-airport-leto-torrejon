"""Dos hojas de 2048 dibujadas por codigo. Cada zona (patch) mide ancho x alto en metros; la caseta y el radomo tienen sitio propio y el resto son tiras comunes."""
import numpy as np, math, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as gf, zoom
N=2048
P={}                                                       # nombre: (hoja, ancho m, alto m, px por metro)
def add(h,n,w,a,d): P[n]=[h,w,a,d]
C,E='Caseta','Equipo'
add(C,'m_so',5.2,3.1,155); add(C,'m_ne',5.2,3.1,155); add(C,'m_se',5.3,2.6,155); add(C,'m_no',5.3,3.1,155); add(C,'techo',5.9,5.9,120)
for k in ('so','ne'): add(C,'f_'+k,5.83,.3,150)
for k in ('se','no'): add(C,'f_'+k,5.9,.3,150)
for k in ('so','se','ne','no'): add(C,'b_'+k,1.7,1.65,190)
add(C,'b_top',1.7,1.7,110); add(C,'acera',6.4,.9,100); add(C,'visera',1.7,.75,190); add(C,'caja_f',1.7,1.2,230); add(C,'caja_l',.5,1.7,190); add(C,'puerta',.95,2.05,240)
add(C,'cajon_f',.7,1.85,170); add(C,'cajon_l',.67,1.85,170); add(C,'cajon_t',.7,.7,120); add(C,'placa',.72,.48,900); add(C,'rayo',.17,.15,900); add(C,'radio',.17,.15,900)
add(E,'radomo',3.142,2.45,330); add(E,'faldon',2.985,.71,330); add(E,'aro',3.3,.2,330); add(E,'cono',1.04,1.04,330); add(E,'brida',1.56,1.56,190); add(E,'piso',2.66,2.66,260)
add(E,'armario_f',.65,.85,420); add(E,'armario_l',.27,.85,420); add(E,'losa',15.0,7.1,80); add(E,'zocalo',2.6,.25,300)
for k in ('rojo','blanco','galva','negro','gris','hormigon','ambar'): add(E,'t_'+k,2.0 if k in('rojo','blanco','galva') else 1.0,.42,300)
def pack(h):
    L=sorted((n for n in P if P[n][0]==h),key=lambda n:-P[n][2]*P[n][3]); G=6; sky=[(0,0,N)]                  # skyline
    for n in L:
        w,a=[int(round(x*P[n][3])) for x in P[n][1:3]]; W,H=w+G,a+G; best=None
        for i,(x,y,l) in enumerate(sky):
            if x+W>N: continue
            j,yy,r=i,0,W
            while r>0: yy=max(yy,sky[j][1]); r-=sky[j][2] if j>i else sky[j][2]; j+=1
            if yy+H<=N and (best is None or yy+H<best[0]): best=(yy+H,x,yy)
        assert best,f'no cabe {n} en {h}'
        _,x,y=best; P[n]+=[(x+G//2,y+G//2,w,a)]; new=[]
        for sx,sy,sl in sky:
            if sx+sl<=x or sx>=x+W: new.append((sx,sy,sl)); continue
            if sx<x: new.append((sx,sy,x-sx))
            if sx+sl>x+W: new.append((x+W,sy,sx+sl-x-W))
        new.append((x,y+H,W)); sky=sorted(new)
for h in (C,E): pack(h)
def uv(n,u,v):                                             # metros dentro de la zona, v hacia arriba -> UV de Blender
    h,w,a,d,(x,y,pw,pa)=P[n]; return ((x+min(max(u/w,0),1)*pw)/N,1-(y+(1-min(max(v/a,0),1))*pa)/N)
R=np.random.default_rng(72)
def ruido(h,w,s): 
    k=max(1,int(s/3)); a=gf(R.standard_normal((h//k+3,w//k+3)),s/k,mode='wrap'); a/=a.std()+1e-9; return zoom(a,k,order=1)[:h,:w] if k>1 else a[:h,:w]
S=lambda *c:np.array(c,float)/255
ROJO,BLANCO,GALVA,NEGRO,GRIS,HORM,AMBAR=S(176,30,30),S(222,219,210),S(150,154,156),S(34,34,35),S(158,161,158),S(150,144,133),S(214,150,26)
F=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',n)
def pinta(n):
    h,w,a,d,(x,y,pw,pa)=P[n]; V,U=np.mgrid[0:pa,0:pw].astype(float); U=(U+.5)/pw*w; V=a-(V+.5)/pa*a                 # V hacia arriba
    col=np.zeros((pa,pw,3)); ro=np.full((pa,pw),.62); me=np.zeros((pa,pw)); H=np.zeros((pa,pw)); g=ruido(pa,pw,min(d*.35,pa*.3)); f=ruido(pa,pw,d*.05); m=ruido(pa,pw,1.2)
    chor=gf(R.standard_normal((pa,pw)),(min(d*.45,pa*.25),max(1,d*.012))); chor/=chor.std()
    def rayas(k,first=ROJO,second=BLANCO,largo=w,u=U):
        t=u/largo*k; q=np.round(t).clip(1,k-1); e=np.clip((t-q)*largo/k*d+.5,0,1); par=(q%2==1); m1=np.where(par,e,1-e)[...,None]; c=first*(1-m1)+second*m1   # rectas, con el borde limpio; franjas 0,2,4.. = first
        return c
    def suelo(alto=.45,fuerza=.6):                         # salpicaduras de tierra abajo
        q=np.clip(1-V/alto+.35*f,0,1)**1.6*fuerza; return q[...,None]
    def pared(c,sucio=.4):
        c=c*(1+.016*g+.012*f)[...,None]; s=np.clip(chor-.9,0,2)*np.clip((V-a*.35)/a,0,1)*.22; c=c*(1-s[...,None])+S(95,85,72)*s[...,None]
        q=suelo(.45,sucio); return c*(1-q)+S(132,112,88)*q
    if n[:2]=='m_':
        col=pared(rayas(7)); H=.0007*m+.0007*f; ro+=.15
    elif n=='techo':
        i,j=np.floor(U/w*3).astype(int),np.floor(V/a*3).astype(int); col=np.where(((i+j)%2==0)[...,None],ROJO*.92,BLANCO*.97); col=col*(1+.03*g+.025*f)[...,None]
        q=np.clip(.5*g+.3*f-.5,0,1)[...,None]*.25; col=col*(1-q)+S(120,108,92)*q
        for k in range(1,6): t=np.abs(U-w*k/6); H-=.004*np.exp(-(t/.006)**2); col*=(1-.3*np.exp(-(t/.008)**2))[...,None]
        H+=.0006*m; ro+=.05
    elif n[:2]=='f_': col=pared(rayas(7),0)*.98; H=.0006*m
    elif n in('b_so','b_se','b_ne','b_no'): col=pared(rayas(3),.5); H=.0011*m+.0011*f; ro+=.18
    elif n=='losa':                                        # hormigon claro, juntas cada 3,75 x 3,55 m, manchas suaves
        col=S(146,139,127)*(1+.045*g+.03*f+.02*m)[...,None]; H=.0009*m+.0006*f; ro+=.25
        for t in [np.abs(U-w*k/4) for k in(1,2,3)]+[np.abs(V-a/2)]: H-=.006*np.exp(-(t/.012)**2); col*=(1-.4*np.exp(-(t/.014)**2))[...,None]
        q=np.clip(.6*g+.5*f-.9,0,1)[...,None]*.3; col=col*(1-q)+S(104,92,76)*q; b=np.minimum(np.minimum(U,w-U),np.minimum(V,a-V)); q=np.clip(1-b/.35+.4*f,0,1)[...,None]*.3; col=col*(1-q)+S(128,106,80)*q
    elif n in('b_top','acera','t_hormigon'): col=HORM*(.95 if n=='acera' else 1.0)*(1+.03*g+.025*f+.03*m)[...,None]; H=.0009*m+.0006*f; ro+=.25
    elif n=='visera':
        c=np.where(((U>.62)&(U<1.45))[...,None],BLANCO,ROJO); col=pared(c,0); H=.001*m
    elif n=='caja_f':
        col=pared(np.broadcast_to(ROJO,(pa,pw,3)),.4); dr=(U>.25)&(U<1.38)&(V<1.12)&(V>.06); lama=((V/.045)%1); hoja=dr&(np.abs(U-.815)>.045)&(U>.3)&(U<1.33)&(V>.62)&(V<1.05)
        col=np.where(dr[...,None],pared(np.broadcast_to(BLANCO*.96,(pa,pw,3)),.4),col); H=np.where(dr,.012,0)+.001*m; H=np.where(hoja,.004+.01*lama,H); col=np.where(hoja[...,None],col*(.62+.38*lama)[...,None],col)
        ln=dr&(np.abs(U-.815)<.006); col[ln]*=.35
    elif n=='caja_l': col=pared(np.broadcast_to(ROJO,(pa,pw,3)),.45); H=.0016*m
    elif n=='puerta':
        col=pared(np.broadcast_to(GRIS*1.05,(pa,pw,3)),.4); ro-=.1; b=np.minimum(np.minimum(U,w-U),np.minimum(V,a-V)); H=np.where(b<.05,.006,0); lama=((V/.04)%1); r=(U>.25)&(U<.7)&(V>.3)&(V<.62)
        H=np.where(r,.008*lama,H); col=np.where(r[...,None],col*(.6+.4*lama)[...,None],col)
    elif n[:5]=='cajon':
        col=pared(np.broadcast_to(BLANCO,(pa,pw,3)),.45); H=.0008*m
        if n=='cajon_f':
            b=np.minimum(np.minimum(U,w-U),np.minimum(V-.08,a-V)); e=np.abs(b-.05)<.005; col[e]*=.45; H[e]-=.004
    elif n in('placa','rayo','radio'):
        k=2; im=Image.new('RGB',(pw*k,pa*k),(233,231,224)); dd=ImageDraw.Draw(im); W2,H2=pw*k,pa*k
        if n=='placa':
            az,q=(25,45,110),W2/720
            dd.rounded_rectangle([14*q,14*q,W2-14*q,H2-14*q],16*q,outline=az,width=int(6*q)); dd.rounded_rectangle([20*q,20*q,W2-20*q,132*q],10*q,fill=az)
            for t,yy,s,c in (('TACAN',76,72,(238,236,228)),('TJZ',216,140,(38,38,40)),('112.50 MHz   CH 72X',338,50,(38,38,40)),('PROHIBIDO EL PASO',410,48,(170,28,28))): dd.text((W2/2,yy*q),t,font=F(int(s*q)),fill=c,anchor='mm')
        else:
            q=W2/170; im.paste((222,219,210),(0,0,W2,H2)); dd.polygon([(85*q,6*q),(164*q,143*q),(6*q,143*q)],fill=(25,25,25)); dd.polygon([(85*q,24*q),(148*q,134*q),(22*q,134*q)],fill=(238,182,20)); rayo=n=='rayo'
            if rayo: dd.polygon([(92*q,44*q),(66*q,92*q),(84*q,92*q),(74*q,128*q),(106*q,80*q),(88*q,80*q)],fill=(25,25,25))
            else:                                          # radiaciones no ionizantes: antena con ondas a los lados
                cx,cy=85*q,84*q; ng=(25,25,25); dd.polygon([(cx,cy),(cx+13*q,128*q),(cx-13*q,128*q)],fill=ng); dd.ellipse([cx-7*q,cy-7*q,cx+7*q,cy+7*q],fill=ng)
                for R2 in(15,25,35):
                    for z0 in(-32,148): dd.arc([cx-R2*q,cy-R2*q,cx+R2*q,cy+R2*q],z0,z0+64,fill=ng,width=int(5*q))
        col=np.asarray(im.resize((pw,pa),Image.LANCZOS)).astype(float)/255; col*=(1+.02*g+.012*f)[...,None]; q=np.clip(chor-1.3,0,1)[...,None]*.12; col=col*(1-q)+S(120,105,85)*q; ro-=.22
    elif n in('radomo','faldon','cono','aro'):
        col=S(229,226,216)*(1+.018*g+.012*f)[...,None]; q=np.clip(chor-.7,0,2)[...,None]*.075; col=col*(1-q)+S(130,120,100)*q; ro-=.2; H=.0003*f
        if n=='radomo':
            e=np.abs(U-1.57)<.004; col[e]*=.86; H[e]-=.002; q=np.clip(1-V/.25+.3*f,0,1)[...,None]*.12; col=col*(1-q)+S(125,115,98)*q
        if n=='faldon':
            for uu in np.arange(.37,2.985,.746):
                e=np.abs(U-uu)<.004; col[e]*=.6; H[e]-=.003
                for s in(-.045,.045):
                    for vv in np.arange(.08,.7,.135): r=np.hypot(U-uu-s,V-vv); H+=.004*np.clip(1-(r/.011)**2,0,1)**.5; col*=(1-.35*np.exp(-((r-.013)/.004)**2))[...,None]
        if n=='aro': e=((U/w*16)%1>.32)&(V>.045)&(V<.165); col[e]=S(60,22,20); ro[e]=.8
    elif n=='piso':
        gx,gy=(U/.034)%1,(V/.1)%1; b=(gx<.24)|(gy<.08); col=np.where(b[...,None],S(120,24,22),S(24,20,19)); H=np.where(b,.004,0); mg=np.minimum(np.minimum(U,w-U),np.minimum(V,a-V)); e=mg<.05; col[e]=ROJO; H[e]=.004; col*=(1+.05*g)[...,None]
    elif n[:7]=='armario':
        col=pared(np.broadcast_to(GRIS*.74,(pa,pw,3)),.2); ro-=.12
        if n=='armario_f':
            b=np.minimum(np.minimum(U,w-U),np.minimum(V,a-V)); e=np.abs(b-.03)<.004; col[e]*=.4; H[e]-=.003
            e=(np.abs(U-.09)<.016)&((np.abs(V-.2)<.03)|(np.abs(V-.65)<.03)); col[e]*=.35; e=(np.abs(U-.36)<.07)&(np.abs(V-.76)<.018); col[e]=S(60,60,62)
    else:
        b={'t_rojo':ROJO,'zocalo':ROJO,'brida':ROJO,'t_blanco':BLANCO,'t_galva':GALVA,'t_negro':NEGRO,'t_gris':GRIS,'t_ambar':AMBAR}[n]
        col=b*(1+.035*g+.03*f+.015*m)[...,None]; H=.0004*f+.0002*m; ro-=.08
        if n in('t_rojo','t_blanco','zocalo','brida'):                                                             # saltones de oxido
            q=np.clip((f+.6*m-(3.1 if n=='t_blanco' else 2.45))*1.6,0,1)[...,None]; col=col*(1-q)+S(104,58,34)*q; ro=ro+.25*q[...,0]
        if n=='t_galva': me[:]=.75; ro[:]=.48+.05*f
    return np.clip(col,0,1),np.clip(ro,.15,.95),me,H
def hojas(ao=None):
    out={}
    for h in(C,E):
        A=np.zeros((N,N,3)); Ro=np.full((N,N),.7); Me=np.zeros((N,N)); No=np.zeros((N,N,3)); No[...,2]=1; O=np.ones((N,N)); A[:]=S(120,110,100)
        for n in [n for n in P if P[n][0]==h]:
            d=P[n][3]; x,y,w,a=P[n][4]; c,r,m,H=pinta(n); gy,gx=np.gradient(H*d); q=np.dstack([-gx,gy,np.ones_like(gx)]); q/=np.linalg.norm(q,axis=2,keepdims=True); o=np.ones((a,w))
            if ao is not None and not n.startswith('t_') and n not in('placa','rayo','radio','zocalo','brida','piso','acera','t_hormigon'):
                o=np.clip(ao[h][y:y+a,x:x+w],0,1); k=np.clip(1-o,0,1)[...,None]; c=c*(1-.38*k)*(1-.0*k)
            G=3; iy=np.clip(np.arange(-G,a+G),0,a-1); ix=np.clip(np.arange(-G,w+G),0,w-1); sl=(slice(y-G,y+a+G),slice(x-G,x+w+G)); ii=np.ix_(iy,ix)
            A[sl],Ro[sl],Me[sl],No[sl],O[sl]=c[ii],r[ii],m[ii],q[ii],o[ii]
        out[h]=dict(ALBD=A,COMP=np.dstack([O,Ro,Me]),NORM=No*.5+.5)
    return out
def guarda(d,ao=None):
    os.makedirs(d,exist_ok=True)
    for h,k in hojas(ao).items():
        for s,a in k.items(): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{d}/LETO_TACAN_{h}_{s}.png')
    v=np.linspace(1,0,64)[:,None]*np.ones((64,64)); one=np.ones((64,64,3))
    for s,a in dict(ALBD=one*S(150,12,10),COMP=one*np.array([1,.25,0]),NORM=one*np.array([.5,.5,1]),EMIS=one*np.array([1,.05,.02])*(.55+.45*v)[...,None]).items(): Image.fromarray((a*255+.5).astype(np.uint8)).save(f'{d}/LETO_TACAN_Baliza_LED_{s}.png')
if __name__=='__main__':
    import sys,time; t=time.time(); guarda(sys.argv[1]); print('ok',round(time.time()-t,1),'s')
