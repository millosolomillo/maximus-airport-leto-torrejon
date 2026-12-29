"""Radar PAR de Torrejon (AN/GPN-22) y sus casetas: LETO_PAR, LETO_PAR_Caseta_Blanca, _Beis y _Ladrillo.
X = hacia la 22 (43.38), Y = hacia la pista (313.38), Z arriba. Origen del PAR: eje de la antena; de las casetas, el centro de su planta. A ras de suelo.
Medidas de las fotos (+-5 %) y de la imagen aerea. Todo sale de este archivo: python hornea.py REPO"""
import bpy, bmesh, math, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector as V, Matrix
from mathutils.geometry import tessellate_polygon
import atlas
rad=math.radians
class Malla:
    def __init__(s,lod): s.l=lod; s.v=[]; s.f=[]; s.uv=[]; s.m=[]; s.k=0
    def cara(s,pts,uvs,m,ab=None):
        i=len(s.v); s.v+= [tuple(p) for p in pts]; s.f.append(tuple(range(i,i+len(pts)))); s.uv.append(uvs); s.m.append(m)
    def quad(s,p,n,u0=0,v0=0,u1=None,v1=None,m=None):      # p: abajo izq, abajo der, arriba der, arriba izq, vistos desde fuera
        h,w,a=atlas.P[n][:3]; u1=w if u1 is None else u1; v1=a if v1 is None else v1
        s.cara(p,[atlas.uv(n,*q) for q in((u0,v0),(u1,v0),(u1,v1),(u0,v1))],m or 'LETO_PAR_'+h)
    def tira(s,p,n):                                       # tira comun: a escala real y con otro trozo cada vez
        w,a=atlas.P[n][1:3]; L=(V(p[1])-V(p[0])).length; H=(V(p[3])-V(p[0])).length
        if H>L: p=[p[1],p[2],p[3],p[0]]; L,H=H,L
        L=min(L,w); H=min(H,a); s.k+=1; u=(s.k*.377%1)*(w-L); v=(s.k*.619%1)*(a-H); s.quad(p,n,u,v,u+L,v+H)
    def caja(s,x0,x1,y0,y1,z0,z1,zona='t_gris',M=None,**c):   # c: zona propia por cara (s, n, e, o, t, b) o None
        q={'s':((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)),'e':((x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)),'n':((x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)),
           'o':((x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)),'t':((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)),'b':((x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0))}
        for k,p in q.items():
            z=c.get(k.upper(),zona)
            if z is None: continue
            p=[M@V(r) for r in p] if M else p
            s.tira(p,z) if z.startswith('t_') else s.quad(p,z)
    def poli(s,pts,uvs,n,hoyos=()):                        # poligono plano con agujeros; pts en sentido antihorario visto desde fuera
        A=[V(p) for p in pts]; nor=(A[1]-A[0]).cross(A[2]-A[0]).normalized(); loops=[A]+[[V(q) for q in h[0]] for h in hoyos]; U=list(uvs)+[q for h in hoyos for q in h[1]]; F=[q for l in loops for q in l]
        for t in tessellate_polygon(loops):
            a,b,c=[F[i] for i in t]; t=t if (b-a).cross(c-a).dot(nor)>0 else t[::-1]; s.cara([F[i] for i in t],[atlas.uv(n,*U[i]) for i in t],'LETO_PAR_'+atlas.P[n][0])
    def tubo(s,a,b,d,n,lados=10,tapas=False):
        a,b=V(a),V(b); L=(b-a).length; w,h=atlas.P[n][1:3]; g=[lados,max(5,lados//2),3,3][s.l]; e=(b-a)/L; x=e.orthogonal().normalized(); y=e.cross(x); s.k+=1; l=min(L,w); u=(s.k*.377%1)*(w-l); c=min(h,math.pi*d); v=(s.k*.619%1)*(h-c)
        R=[(x*math.cos(t)+y*math.sin(t))*d/2 for t in (2*math.pi*i/g for i in range(g+1))]
        for i in range(g): s.quad([a+R[i+1],a+R[i],b+R[i],b+R[i+1]][::-1] if False else [a+R[i],a+R[i+1],b+R[i+1],b+R[i]],n,u,v,u+l,v+c) if False else s.cara([a+R[i],a+R[i+1],b+R[i+1],b+R[i]],[atlas.uv(n,*q) for q in((u,v+c*i/g),(u,v+c*(i+1)/g),(u+l,v+c*(i+1)/g),(u+l,v+c*i/g))],'LETO_PAR_'+atlas.P[n][0])
        if tapas and s.l<2:
            for p,k in((a,-1),(b,1)): q=[p+R[i] for i in range(g)]; q=q if k>0 else q[::-1]; s.cara(q,[atlas.uv(n,.1+(r-p).dot(x),.1+(r-p).dot(y)) for r in q],'LETO_PAR_'+atlas.P[n][0])
    def torno(s,c,perfil,g,n,m=None):                      # superficie de giro: perfil [(r,z)], con zona propia desenrollada
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w,a=atlas.P[n][1:3] if m is None else (1,1); A=[0]; [A.append(A[-1]+math.dist(p,q)) for p,q in zip(perfil,perfil[1:])]
        for (r0,z0),(r1,z1),c0,c1 in zip(perfil,perfil[1:],A,A[1:]):
            for i in range(g):
                P=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for r,z,t in((r0,z0,2*math.pi*i/g),(r0,z0,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*i/g))]
                q=[(w*i/g,a*c0/A[-1]),(w*(i+1)/g,a*c0/A[-1]),(w*(i+1)/g,a*c1/A[-1]),(w*i/g,a*c1/A[-1])]
                if r1<1e-6: P,q=P[:3],q[:3]
                s.cara(P,[atlas.uv(n,*k) for k in q] if m is None else [(k[0],k[1]) for k in q],m or 'LETO_PAR_'+atlas.P[n][0])
    def disco(s,c,r,z,n,g,arriba=True,r0=0,z0=None):       # disco o cono visto desde arriba, zona plana
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w=atlas.P[n][1]; k=w/2-.01; T=[2*math.pi*i/g for i in range(g)]; e=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for t in T]; q=[atlas.uv(n,w/2+min(r,k)*math.cos(t),w/2+min(r,k)*math.sin(t)) for t in T]; M='LETO_PAR_'+atlas.P[n][0]
        if r0:
            e0=[V((c[0]+r0*math.cos(t),c[1]+r0*math.sin(t),z0)) for t in T]; q0=[atlas.uv(n,w/2+r0*math.cos(t),w/2+r0*math.sin(t)) for t in T]
            for i in range(g): j=(i+1)%g; s.cara([e[i],e[j],e0[j],e0[i]],[q[i],q[j],q0[j],q0[i]],M)
        else: s.cara(e if arriba else e[::-1],q if arriba else q[::-1],M)
    def objeto(s,nombre):
        me=bpy.data.meshes.new(nombre); me.from_pydata(s.v,[],s.f); mats=sorted(set(s.m))
        for x in mats: me.materials.append(bpy.data.materials.get(x) or bpy.data.materials.new(x))
        l=me.uv_layers.new(name='UVMap'); i=0
        for p,u,x in zip(me.polygons,s.uv,s.m):
            p.material_index=mats.index(x)
            for q in u: l.data[i].uv=q; i+=1
        o=bpy.data.objects.new(nombre,me); bpy.context.scene.collection.objects.link(o); b=bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5); bmesh.ops.triangulate(b,faces=b.faces)
        z=[f for f in b.faces if f.calc_area()<1e-9]; bmesh.ops.delete(b,geom=z,context='FACES') if z else None
        for f in b.faces: f.smooth=True
        for e in b.edges: e.smooth=len(e.link_faces)==2 and e.calc_face_angle(9)<rad(38 if s.l<2 else 75 if s.l==2 else 62)
        b.to_mesh(me); b.free(); return o
def giro(p,g): return Matrix.Rotation(rad(g),3,'Z')@V(p)
def cuad(l,g): return [giro((a*l/2,b*l/2,0),g) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
def z(p,h): return V((p[0],p[1],h))


A=Matrix.Rotation(rad(-3.7),4,'Z')                         # la antena mira a la aproximacion de la 22, casi paralela a la pista (foto e imagen aerea): X local = hacia donde emite
W,WP,ZT,OX=5.2,3.85,4.7,-.48                               # reflector: ancho (y el de su dibujo), alto del borde de arriba y su distancia al eje de giro
CH,SH=math.cos(rad(15.5)),math.sin(rad(15.5))              # el eje del hiperboloide cae 15.5 grados bajo la horizontal
def hip(Y,z): x=162.1*(math.sqrt(1+(Y*Y+z*z)/47010)-1); return x*CH+Y*SH,-x*SH+Y*CH      # superficie en pulgadas (DTIC ADA048964, ec. 12)
D0,N0_=hip(-13,0)
def L_(d,w,z): return A@V((d,w,z))
def pan(u,t,e=0):                                          # u -1..1 a lo ancho, t 0 abajo..1 arriba; concavo; e = metros hacia atras
    d,n=hip(145.8-158.8*t,u*W/2/.0254); p=V((OX+(d-D0)*.0254,u*W/2,ZT-(n-N0_)*.0254)); return p+V((-.89,0,-.45))*e
def convexo(s,caras,c,n,M=None):                           # caras planas de un solido convexo, orientadas hacia fuera
    for k,f in enumerate(caras):
        f=[V(p) for p in f]; q=sum(f,V())/len(f); z=n[k] if isinstance(n,(list,tuple)) else n
        if (f[1]-f[0]).cross(f[2]-f[1]).dot(q-V(c))<0: f=[f[1],f[0],f[3],f[2]] if len(f)==4 else f[::-1]
        f=[M@p for p in f] if M else f
        if z is None: continue
        s.tira(f,z) if z[1]=='_' else s.quad(f,z)
def viga(s,p,q,w,h,n,tapas=False):                         # viga de caja en el plano vertical de la antena
    p,q=V(p),V(q); e=(q-p).normalized(); u=V((-e.z,0,e.x)); a=[p+V((0,i*w/2,0))+u*j*h/2 for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; b=[c+q-p for c in a]
    convexo(s,[(a[i],a[(i+1)%4],b[(i+1)%4],b[i]) for i in range(4)]+([a,b] if tapas else []),(p+q)/2,n,A)
def muro(s,p,q,z0,z1,n,**k): s.quad([(*p,z0),(*q,z0),(*q,z1),(*p,z1)],n,**k)
def losa(s,a,b,c,d,h,n,k=-.6):
    s.quad([(a,c,h),(b,c,h),(b,d,h),(a,d,h)],n)
    for p,q in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))): muro(s,p,q,k,h,'c_horm',v1=h-k)
def cubierta(s,a,b,c,d,z,g,n,canto,bajo):                  # tejado plano con su canto
    s.quad([(a,c,z+g),(b,c,z+g),(b,d,z+g),(a,d,z+g)],n); s.tira([(a,d,z),(b,d,z),(b,c,z),(a,c,z)],bajo)
    for p,q in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))): s.tira([(*p,z),(*q,z),(*q,z+g),(*p,z+g)],canto)

def antena(s):
    L=s.l; g=[10,6,3,2][L]
    for a in range(g):
        for b in range(g):
            u0,u1,t0,t1=-1+2*a/g,-1+2*(a+1)/g,b/g,(b+1)/g; uv=[atlas.uv('panel',(u+1)/2*WP,t*4.55) for u,t in((u0,t0),(u1,t0),(u1,t1),(u0,t1))]
            s.cara([A@pan(u,t) for u,t in((u0,t0),(u1,t0),(u1,t1),(u0,t1))],uv,'LETO_PAR_Equipo')
            uv=[atlas.uv('panel_t',(u+1)/2*WP,t*4.55) for u,t in((u1,t0),(u0,t0),(u0,t1),(u1,t1))]; s.cara([A@pan(u,t,.09) for u,t in((u1,t0),(u0,t0),(u0,t1),(u1,t1))],uv,'LETO_PAR_Equipo')
    if L<3:
        for i in range(g):
            a,b=i/g,(i+1)/g
            for u in(-1,1): f=[A@pan(u,a,.09),A@pan(u,a),A@pan(u,b),A@pan(u,b,.09)]; s.tira(f if u<0 else [f[1],f[0],f[3],f[2]],'t_rojo')
            for t in(0,1): f=[A@pan(-1+2*a,t,.09),A@pan(-1+2*b,t,.09),A@pan(-1+2*b,t),A@pan(-1+2*a,t)]; s.tira(f if t==0 else f[::-1],'t_rojo')
    # celosia de detras: dos cerchas que se juntan arriba, donde nace el brazo
    z0,z1=1.42,4.2; ca=lambda k,h:V((-.65-.6*(h-z0)/(z1-z0),k*1.5*(1-.4*(h-z0)/(z1-z0)),h)); H=[z0,2.35,3.3,z1]; T=[.05,.36,.67,.97]
    if L<3:
        for k in(-1,1):
            s.tubo(A@ca(k,z0),A@ca(k,z1),.11,'t_rojo',12)
            for i in range(4):
                p=pan(k*.72,T[i],.09); s.tubo(A@p,A@ca(k,H[i]),.07,'t_rojo',8)
                if i: s.tubo(A@p,A@ca(k,H[i-1]),.06,'t_rojo',8)
            if L<2: q=[A@pan(k*.72,t,.12) for t in(0.02,.25,.5,.75,.98)]; [s.tubo(a,b,.09,'t_rojo',8) for a,b in zip(q,q[1:])]
        for i in range(4): s.tubo(A@ca(-1,H[i]),A@ca(1,H[i]),.07,'t_rojo',8)
        if L<2:
            for i in range(3): s.tubo(A@ca(-1 if i%2 else 1,H[i]),A@ca(1 if i%2 else -1,H[i+1]),.055,'t_rojo',8)
            for t in(.2,.5,.8): q=[A@pan(u,t,.13) for u in(-.95,-.72,-.36,0,.36,.72,.95)]; [s.tubo(a,b,.06,'t_rojo',8) for a,b in zip(q,q[1:])]
    else:
        for k in(-1,1): s.tubo(A@ca(k,z0),A@ca(k,z1),.16,'t_rojo')
        viga(s,(-.7,0,1.5),(-.1,0,2.6),.3,.2,'t_rojo')
    # brazo y cabeza: cotas sacadas de dos fotos de la misma antena (camara resuelta con los cruces del reflector) y de la foto de Torrejon.
    B=A@Matrix.Translation((OX,0,-.05)); G=lambda *p:B@V(p)  # origen: centro del borde de arriba del reflector, z desde el suelo
    N0,N1,N2=V((-.95,0,4.86)),V((-.14,0,5.38)),V((1.93,0,6.04)); Nm=N1.lerp(N2,.51); ha,hz=.49,.26     # medio ancho y medio canto
    def cuna(P,ya,yb,n):                                    # cuatro puntos del perfil (abajo ini, abajo fin, arriba fin, arriba ini) entre dos y
        a,b=[V((p.x,ya,p.z)) for p in P],[V((p.x,yb,p.z)) for p in P]; convexo(s,[(a[i],a[(i+1)%4],b[(i+1)%4],b[i]) for i in range(4)]+[a,b],sum(a+b,V())/8,n,B)
    nor=lambda p,q:V((-(q-p).z,0,(q-p).x)).normalized(); u0,u1=nor(N0,N1),nor(N1,N2); w=(u0+u1).normalized(); w=w*(hz/w.dot(u0))    # codo a inglete: las dos vigas comparten el corte
    K=[(N0-u0*hz,N0+u0*hz),(N1-w,N1+w),(Nm-u1*hz,Nm+u1*hz),(N2-u1*hz,N2+u1*hz)]; e1=(N2-N1).normalized(); K[3]=tuple(p+e1*((1.91-p.x)/e1.x) for p in K[3])      # el extremo, a plomo con la brida
    for k,n,nerv in((0,'t_blanco',(.03,.5,.96)),(1,'t_rojo',(.62,)),(2,'t_blanco',(.62,.97))):
        (p,pt),(q,qt)=K[k],K[k+1]; P=[p,q,qt,pt]
        if L>1: cuna(P,-ha,ha,n); continue
        e=.03/(2*hz); f0,f1=(lambda a,b,t:a.lerp(b,t)),1-e
        cuna([p,q,q.lerp(qt,e),p.lerp(pt,e)],-ha,ha,n); cuna([p.lerp(pt,f1),q.lerp(qt,f1),qt,pt],-ha,ha,n); cuna([p.lerp(pt,e),q.lerp(qt,e),q.lerp(qt,f1),p.lerp(pt,f1)],-ha+.09,ha-.09,n)
        for t in nerv:
            g=.011 if .1<t<.9 else .025; m=(q-p).length; a,b=max(0,t-g/m),min(1,t+g/m); R_=[p.lerp(pt,e).lerp(q.lerp(qt,e),a),p.lerp(pt,e).lerp(q.lerp(qt,e),b),p.lerp(pt,f1).lerp(q.lerp(qt,f1),b),p.lerp(pt,f1).lerp(q.lerp(qt,f1),a)]
            for k_ in(-1,1): ya,yb_=sorted((k_*(ha-.09),k_*(ha-.004))); cuna(R_,ya,yb_,n)
    def eje(p,q): e=(q-p).normalized(); return B@Matrix.Translation(p)@Matrix.Rotation(-math.atan2(e.z,e.x),4,'Y'),(q-p).length
    M1,m1=eje(N1,Nm); M2,m2=eje(Nm,N2)
    if L<2:
        def hueco(M,x,l,barra):                             # aberturas de la chapa de abajo, con las esquinas redondeadas
            z=-hz-.004; h=.09; c_=.028; P=[(-l/2+c_,-h),(-l/2,-h+c_),(-l/2,h-c_),(-l/2+c_,h),(l/2-c_,h),(l/2,h-c_),(l/2,-h+c_),(l/2-c_,-h)]
            s.cara([M@V((x+a,b,z)) for a,b in P],[atlas.uv('t_negro',.24+a,.12+b) for a,b in P],'LETO_PAR_Equipo')
            if barra and L==0: s.caja(x-.028,x+.028,-h,h,-hz-.007,-hz,'t_galva',M,T=None)
        hueco(M1,m1*.46,.38,1); hueco(M2,m2*.40,.38,1); hueco(M2,m2*.80,.19,0)
        for k in(-.085,0,.085): s.tubo(M1@V((.22,k,-hz)),A@pan(k*.4,.965,.16),.036,'t_rojo',8)   # tubos que bajan al reflector
        s.caja(-.30,.10,-ha,ha,5.05,5.09,'t_blanco',B)                                         # mensula blanca bajo el codo
        for k in(-1,1): s.tubo(G(-.12,k*(ha-.05),5.06),A@pan(k*.24,.93,.15),.055,'t_galva',8)
        if L==0: s.tubo(M2@V((0,-.25,hz+.02)),M2@V((m2,-.25,hz+.02)),.04,'t_negro',8); s.tubo(M1@V((.12,-.25,hz+.02)),M1@V((m1,-.25,hz+.02)),.04,'t_negro',8)
    for k in(-1,1): s.tubo(A@ca(k,z1),G(-.86,k*.42,4.80),.1 if L<3 else .14,'t_rojo',10)
    if L<2: s.tubo(G(-.88,-.5,4.72),G(-.88,.5,4.72),.1,'t_rojo',10,True)
    # cabeza emisora: caja alta con el frente inclinado y nervios; cuerpo bajo que sale hacia -Y y se cierra en diagonal hasta el brazo; tomas de aire a los dos lados
    c0=V((2.6,-.1,5.9)); c1=V((2.65,-.8,5.5)); y0,y1,yb=-.54,.29,-1.16; af=.51; T0,T1=5.78,6.31
    def cs(P,c,n='t_rojo',sep=0):                          # cara plana orientada hacia fuera de c
        P=[V(p) for p in P]; nr=sum(((P[i]-P[0]).cross(P[i+1]-P[0]) for i in range(1,len(P)-1)),V()).normalized(); q=sum(P,V())/len(P)
        if nr.dot(q-c)<0: P=P[::-1]; nr=-nr
        P=[p+nr*sep for p in P]; k=max(range(3),key=lambda i:abs(nr[i])); h={0:(1,2),1:(0,2),2:(1,0)}[k]; w_,a_=atlas.P[n][1:3]; o=[min(p[i] for p in P) for i in h]; l=[max(max(p[i] for p in P)-m_,1e-6) for i,m_ in zip(h,o)]
        g=[min(1,(w_-.02)/l[0]),min(1,(a_-.02)/l[1])]
        s.cara([B@p for p in P],[atlas.uv(n,*[.01+(p[h[j]]-o[j])*g[j] for j in(0,1)]) for p in P],'LETO_PAR_Equipo')
    F=[(2.93,5.15),(3.15,5.35),(3.29,5.56),(3.17,6.07),(2.90,6.60),(2.12,6.60)]; f=lambda i,y:(F[i][0],y,F[i][1]); Am,Ap_,Tm,Tp=(1.93,-af,T0),(1.93,af,T0),(1.93,-af,T1),(1.93,af,T1)
    cs([Am,Ap_,f(0,y1),f(0,yb)],c0,'foco_f'); cs([f(0,yb),f(0,y1),f(1,y1),f(1,yb)],c0)                    # rampa de abajo y labio
    for i in(1,2,3,4): cs([f(i,y0),f(i,y1),f(i+1,y1),f(i+1,y0)],c0)
    cs([f(5,y0),f(5,y1),Tp,Tm],c0)
    cs([f(i,y1) for i in range(6)],c0,'foco_l'); cc=V((1.95,-.1,6.0)); cs([Ap_,f(0,y1),f(5,y1)],cc); cs([Ap_,f(5,y1),Tp],cc)     # con c0 la union quedaba del reves: un agujero
    cs([(1.93,y0,T1)]+[f(i,y0) for i in(5,4,3,2,1,0)]+[(1.93,y0,T0)],c0,'foco_l')
    a,b,c,d=(2.47,-1.41,5.44),(2.68,-1.41,5.635),(2.77,yb,5.60),(2.56,yb,5.405); a_,b_=(2.45,-1.41,5.54),(2.67,-1.41,5.735); t1,q5,mm=(2.77,yb,5.80),(3.15,yb,5.78),(2.42,y0,5.82)
    cs([f(0,yb),f(1,yb),q5,t1,c,d],c1); cs([f(1,yb),f(1,y0),(3.15,y0,5.78),q5],c1); cs([t1,q5,(3.15,y0,5.78),mm],c1)
    if L<3:
        def boca(P,c,k=.82): cs(P,c); q=sum((V(p) for p in P),V())/len(P); cs([q+(V(p)-q)*k for p in P],c,'t_negro',.004)
        (boca if L<2 else cs)([a,b,c,d],c1); cs([a,d,f(0,yb)],V((2.6,-1.3,5.0))); cs([a,b,b_,a_],c1); cs([b,c,t1,b_],c1); cs([a_,b_,t1],c1); cs([a_,t1,mm],c1)
        cs([Am,f(0,yb),a],c1); cs([Am,a,a_],c1); cs([Am,a_,Tm],c1); cs([Tm,a_,mm],c1)
        lo=[(2.55,y1,5.68),(3.05,y1,5.76),(3.05,.62,5.86),(2.55,.62,5.78)]; m=V((2.8,.42,5.85)); up=[(2.55,.62,5.93),(3.05,.62,5.95),(3.05,y1,6.24),(2.55,y1,6.24)]      # toma de +Y
        (boca if L<2 else cs)(lo,m); cs([lo[3],lo[2],up[1],up[0]],m); cs(up,m); cs([lo[1],lo[2],up[1],up[2]],m); cs([lo[0],lo[3],up[0],up[3]],m)
    else: cs([Am,f(0,yb),d],c1); cs([Am,d,t1,Tm],c1); cs([Tm,t1,mm],c1)
    if L>1: cs([Am,Ap_,Tp,Tm],c0)                                                              # tapa de atras: de lejos no hay brida
    if L<2:
        s.caja(1.89,1.94,-ha-.04,ha+.04,T0-.05,T1+.02,'t_rojo',B)                                  # brida de union
        ye=-.75; m=V((2.85,-.65,6.05)); xa,xb=2.62,3.05                                            # registro lateral: tapa redondeada y frente oscuro
        p=[(ye,5.80),(ye,6.24),(ye+.05,6.32),(y0,6.32),(y0,5.80)]
        for x,n in((xa,'t_rojo'),(xb,'t_rojo')): cs([(x,*q) for q in p],m,n)
        for i in(0,1,2): cs([(xa,*p[i]),(xb,*p[i]),(xb,*p[i+1]),(xa,*p[i+1])],m)
        cs([(xb,ye+.02,5.81),(xb,y0,5.81),(xb,y0,6.13),(xb,ye+.02,6.13)],m,'t_negro',.004)
        s.caja(2.08,2.94,y0-.03,y1+.05,6.595,6.65,'t_rojo',B)                                      # tapa con su ala
        for y in(y0+.012,-.375,-.135,.105,y1-.012):                                                # nervios y pestanas del frente
            for i in(2,3):
                p_,q_=V(f(i,y)),V(f(i+1,y)); q_=p_.lerp(q_,1 if i==2 else .86); M,l=eje(p_,q_); s.caja(0,l,-.01,.01,-.022,.0,'t_rojo',M,T=None)
        s.caja(2.10,2.22,y1-.16,y1-.04,6.65,6.74,'t_blanco',B); s.tubo(G(2.14,y1-.1,6.74),G(1.74,y1-.02,7.26),.03,'t_blanco',8)      # luz roja en su mastil, con la base en la esquina del techo: fotos de Torrejon
        t=G(1.74,y1-.02,0); s.torno((t.x,t.y),[(0,7.18),(.045,7.19),(.05,7.24),(.04,7.30),(0,7.33)],12,'t_rojo','LETO_TACAN_Baliza_LED')
    elif L==2:
        s.tubo(G(2.14,y1-.1,6.62),G(1.74,y1-.02,7.2),.04,'t_blanco',6); t=G(1.74,y1-.02,0); s.torno((t.x,t.y),[(.055,7.18),(.05,7.28),(0,7.33)],12,'t_rojo','LETO_TACAN_Baliza_LED')
    if L==0:
        for y in(-.66,-.41,-.14,.13): s.caja(3.13,3.19,y-.018,y+.018,5.33,5.40,'t_galva',B)         # cierres del labio
        n_=V((F[1][1]-F[0][1],0,-(F[1][0]-F[0][0]))).normalized(); p=V(f(0,-1.0)).lerp(V(f(1,-1.0)),.5); s.tubo(B@p,B@(p+n_*.05),.06,'t_galva',6,True)
        s.tubo(G(3.155,yb,5.36),G(3.155,y0,5.36),.025,'t_rojo',6); s.tubo(G(3.155,yb+.05,5.36),G(3.155,yb+.05,5.78),.025,'t_rojo',6)      # pestanas del cuerpo bajo
        for p,q in((a,f(0,yb)),(f(0,yb),f(0,y1))): s.tubo(G(*p),G(*q),.025,'t_rojo',6)
        s.tubo(G(2.95,yb-.01,5.47),G(3.10,yb-.01,5.67),.022,'t_rojo',6)
    # giro: bancada de hormigon, tambor y mesa
    c=A@V((-.3,0,0)); c=(c.x,c.y); s.caja(-1.75,1.15,-1.45,1.45,-.6,.32,'c_horm',A,B=None); s.torno(c,[(.95,.32),(.95,1.17)],[32,20,12,8][L] if 0 else 36,'tambor')
    if L<2:
        s.torno(c,[(1.06,.32),(1.06,.37),(.95,.37)],36,'t_rojo')
        if L==0:
            for i in range(12): t=2*math.pi*i/12; x,y=c[0]+1.01*math.cos(t),c[1]+1.01*math.sin(t); s.tubo((x,y,.37),(x,y,.43),.05,'t_galva',6,True)
        s.torno(c,[(.95,1.06),(1.1,1.1),(1.1,1.17)],36,'t_rojo')
    s.caja(-1.65,1.0,-1.12,1.12,1.17,1.45,'t_rojo',A)
    if L<2:
        s.caja(-1.95,-1.65,-.7,.7,1.05,1.65,'t_rojo',A); s.caja(-1.5,-.75,-1.6,-1.12,1.0,1.55,'t_gris',A); s.caja(-.55,.05,-1.5,-1.12,1.0,1.5,'t_gris',A)
        for k in(-1,1): s.caja(.80,1.02,k*1.0-.09,k*1.0+.09,1.14,1.42,'t_rojo',A); s.tubo(L_(.95,k*1.0,1.3),A@pan(k*.40,.10,.17),.09,'t_rojo',10)

def servicio(s):                                           # plataforma para llegar a la cabeza emisora
    L=s.l; a,b,c,d=-2.4,.5,-7.0,-5.0; z=4.22; n='t_marron'; Q=[(a+.12,c+.12),(b-.12,c+.12),(b-.12,d-.12),(a+.12,d-.12)]; e=.13 if L<3 else .17
    for x,y in Q:
        s.tubo((x,y,0),(x,y,z-.1),e,n,12)
        if L==0: s.caja(x-.15,x+.15,y-.15,y+.15,.06,.09,n,B=None); [s.tubo((x+i,y+j,.09),(x+i,y+j,.12),.03,'t_galva',6,True) for i in(-.1,.1) for j in(-.1,.1)]
    s.quad([(a,c,z),(b,c,z),(b,d,z),(a,d,z)],'piso'); s.quad([(a,d,z-.02),(b,d,z-.02),(b,c,z-.02),(a,c,z-.02)],'piso')
    s.caja(a,b,c-.03,c,z-.16,z+.02,n); s.caja(a,b,d,d+.03,z-.16,z+.02,n); s.caja(a-.03,a,c-.03,d+.03,z-.16,z+.02,n); s.caja(b,b+.03,c-.03,d+.03,z-.16,z+.02,n)
    if L==3: return
    for i in range(4):
        p,q=Q[i],Q[(i+1)%4]
        if L<2: s.tubo((*p,.5),(*q,z-.4),.05,n,8); s.tubo((*q,.5),(*p,z-.4),.05,n,8)
        s.tubo((*p,z-.3),(*q,z-.3),.06,n,8)
    R=[(a,c),(b,c),(b,d),(a,d)]; al=lambda x:6.55 if x==b else 5.5
    for x,y in R: s.tubo((x,y,z-.1),(x,y,al(x)),.05,n,8,True)
    for i in range(4):
        p,q=R[i],R[(i+1)%4]
        for h in((.55,1.1) if L<2 else (1.1,)): s.tubo((*p,z+h),(*q,z+h),.045,n,8)
        if L<2: m=((p[0]+q[0])/2,(p[1]+q[1])/2); s.tubo((*m,z),(*m,z+1.1),.045,n,8)
    for h in(5.9,6.45): s.tubo((b,c,h),(b,d,h),.045,n,8)
    x0,x1,y=-1.75,-1.3,c-.12                               # escalera por el lado de la caseta
    for x in(x0,x1):
        s.tubo((x,y,0),(x,y,z+1.1),.05,n,8,True)
        if L==0: s.caja(x-.02,x+.02,y,c,z-.12,z-.06,n)
    if L<2: [s.tubo((x0,y,.35+i*.29),(x1,y,.35+i*.29),.028,n,6) for i in range(14)]

def caseta_par(s):
    L=s.l; x0,x1,y0,y1,b,h=-5.0,0.0,-17.9,-12.6,-.55,3.35
    muro(s,(x1,y0),(x1,y1),b,h,'h_ne'); muro(s,(x0,y1),(x0,y0),b,h,'h_so'); muro(s,(x1,y1),(x0,y1),b,h,'h_no'); muro(s,(x0,y0),(x1,y0),b,h,'h_se')
    cubierta(s,x0-.15,x1+.15,y0-.15,y1+.15,h,.13,'h_techo','t_marron','t_gris')
    y=-15.0; s.caja(x0-.05,x0,y-.55,y+.55,0.06,2.3,'t_gris',E=None) if L<2 else None; k=.055 if L<2 else .01
    s.quad([(x0-k,y+.475,.08),(x0-k,y-.475,.08),(x0-k,y-.475,2.18),(x0-k,y+.475,2.18)],'h_puerta')
    if L<2:
        for z,n in((1.62,'rayo'),(1.43,'radio')): s.quad([(x0-.06,y+.085,z),(x0-.06,y-.085,z),(x0-.06,y-.085,z+.15),(x0-.06,y+.085,z+.15)],n)
        s.caja(x0-.55,x0,y-.75,y+.75,2.42,2.47,'t_marron')
        a,b,c=-16.53,-17.25,1.42; s.caja(x0-.012,x0,b,a,c,c+.48,'t_galva',O=None,E=None); s.quad([(x0-.012,a,c),(x0-.012,b,c),(x0-.012,b,c+.48),(x0-.012,a,c+.48)],'placa')      # placa, en la franja blanca
        s.caja(-2.78,-2.72,y1,y1+.03,.35,2.87,'t_gris'); s.caja(x0,x1,y1,y1+.05,2.84,2.90,'t_marron')

def armarios(s):                                           # equipos claros de la losa: se ven en la imagen aerea; su forma es inventada
    L=s.l
    for x0,x1,y0,y1,h in((-7.3,-5.2,-6.2,-3.95,1.5),(-7.2,-5.0,-9.6,-7.35,1.5),(-3.9,-2.95,-8.6,-6.0,1.2)):
        s.caja(x0-.08,x1+.08,y0-.08,y1+.08,-.1,.14,'c_horm',B=None) if L<2 else None
        s.caja(x0,x1,y0,y1,.14 if L<2 else 0,h,'arm_l',O='arm_f' if x1-x0>1 else 'arm_l',E='arm_f',T='arm_t',B=None)
        if L<2: s.caja(x0-.04,x1+.04,y0-.04,y1+.04,h,h+.04,'t_gris')
    if L<3: # canaleta de cables de la caseta a la antena
        s.caja(-3.1,-2.75,-12.6,-1.1,.02,.16,'t_gris',B=None); s.caja(-3.1,-1.2,-1.35,-1.1,.02,.16,'t_gris',B=None)
def par(l):
    s=Malla(l); antena(s); servicio(s); caseta_par(s); armarios(s); losa(s,-8.4,1.0,-18.4,-1.2,.06,'l_par'); losa(s,-5.5,2.2,-1.2,5.0,.05,'l_ant'); return s

def blanca(l):                                             # caseta junto al camino y su deposito. Origen: centro de la caseta
    s=Malla(l); x0,x1,y0,y1,b,h=-1.3,1.3,-2.5,2.5,-.6,2.55
    muro(s,(x1,y0),(x1,y1),b,h,'bl_l',v1=3.15); muro(s,(x0,y1),(x0,y0),b,h,'bl_l',v1=3.15); muro(s,(x1,y1),(x0,y1),b,h,'bl_f',v1=3.15); muro(s,(x0,y0),(x1,y0),b,h,'bl_f',v1=3.15)
    cubierta(s,x0-.18,x1+.18,y0-.18,y1+.18,h,.12,'tejado','c_oscuro','c_claro'); losa(s,-2.4,2.2,-3.0,7.3,.05,'l_bl')
    if l<3:
        for a,c in((-.95,-.1),(.1,.85)): convexo(s,[((a,y1+.012,1.5),(c,y1+.012,1.5),(c,y1+.012,2.2),(a,y1+.012,2.2))],(0,0,1),'c_oscuro')
        if l<2: s.caja(-1.0,.9,y1,y1+.06,1.44,1.5,'c_claro'); s.caja(-1.0,.9,y1,y1+.03,2.2,2.25,'c_claro'); s.caja(-.1,.1,y1,y1+.03,1.5,2.2,'c_claro')
    k=.03; y=.8; s.quad([(x0-k,y+.5,.06),(x0-k,y-.5,.06),(x0-k,y-.5,2.12),(x0-k,y+.5,2.12)],'p_osc')
    if l<2: s.caja(x0-.028,x0,y-.55,y+.55,.05,2.17,'c_oscuro',E=None)
    c=(.3,6.3,1.32); r=.625; g=[24,14,8,6][l]               # deposito amarillo tumbado sobre dos cunas
    P=[(c[1]+r*math.cos(2*math.pi*i/g),c[2]+r*math.sin(2*math.pi*i/g)) for i in range(g+1)]
    for i in range(g):
        u0,u1=3.93*i/g,3.93*(i+1)/g; s.cara([(c[0]+1.1,*P[i]),(c[0]-1.1,*P[i]),(c[0]-1.1,*P[i+1]),(c[0]+1.1,*P[i+1])],[atlas.uv('dep',u,v) for u,v in((u0,0),(u0,2.2),(u1,2.2),(u1,0))],'LETO_PAR_Casetas')
    for k in(-1,1):
        o=(c[0]+k*(1.1+(.16 if l<2 else 0)),c[1],c[2])
        q=[(c[0]+k*1.1,*p) for p in P[:-1]]; m=[(c[0]+k*1.22,c[1]+(p[0]-c[1])*.72,c[2]+(p[1]-c[2])*.72) for p in P[:-1]]; U=lambda p:atlas.uv('dep_t',.625+(p[1]-c[1])*.99,.625+(p[2]-c[2])*.99)
        an=[(q,m)] if l<2 else []; ult=m if l<2 else q
        for A0,B0 in an:
            for i in range(g): f=[A0[i],A0[(i+1)%g],B0[(i+1)%g],B0[i]]; f=f if k>0 else f[::-1]; s.cara(f,[U(p) for p in f],'LETO_PAR_Casetas')
        f=ult if k>0 else ult[::-1]; s.cara(f,[U(p) for p in f],'LETO_PAR_Casetas')
        s.caja(c[0]+k*.7-.12,c[0]+k*.7+.12,c[1]-.5,c[1]+.5,0,.95,'c_horm',B=None)
    if l<2: s.torno((c[0]-.3,c[1]),[(.17,c[2]+.58),(.17,c[2]+.7),(0,c[2]+.72)],14,'c_amarillo'); s.tubo((c[0]+.6,c[1],c[2]+.55),(c[0]+.6,c[1],c[2]+1.05),.05,'c_metal',8,True); s.tubo((c[0]-.8,c[1]-.3,.75),(c[0]-.8,2.5,.75),.05,'c_metal',8); s.tubo((c[0]-.8,c[1]-.3,.75),(c[0]-.8,c[1]-.3,1.0),.05,'c_metal',8)
    return s

def beis(l):                                               # caseta beis de dos puertas (una por foso). Origen: centro
    s=Malla(l); x0,x1,y0,y1,b,h=-1.45,1.45,-3.5,3.5,-.6,2.5
    muro(s,(x1,y0),(x1,y1),b,h,'be_l',v1=3.1); muro(s,(x0,y1),(x0,y0),b,h,'be_l',v1=3.1); muro(s,(x1,y1),(x0,y1),b,h,'be_f',v1=3.1); muro(s,(x0,y0),(x1,y0),b,h,'be_f',v1=3.1)
    cubierta(s,x0-.12,x1+.12,y0-.12,y1+.12,h,.1,'tejado','c_oscuro','c_oscuro'); losa(s,-3.05,1.95,-4.45,4.15,.1,'l_be')
    for y in(-1.55,1.3):
        k=.012; s.quad([(x1+k,y-.475,.11),(x1+k,y+.475,.11),(x1+k,y+.475,2.14),(x1+k,y-.475,2.14)],'p_teal')
        if l<2: s.caja(x1,x1+.05,y-.535,y-.475,.05,2.2,'c_oscuro',O=None); s.caja(x1,x1+.05,y+.475,y+.535,.05,2.2,'c_oscuro',O=None); s.caja(x1,x1+.05,y-.535,y+.535,2.14,2.2,'c_oscuro',O=None)
    if l<3: s.caja(-1.0,-.45,y1,y1+.04,1.95,2.2,'c_claro',S=None)
    if l<2: s.caja(-.9,-.1,y0-.04,y0,1.9,2.2,'c_metal',N=None); s.tubo((x1+.04,3.3,.05),(x1+.04,3.3,h),.07,'c_claro',10)
    return s

def ladrillo(l):                                           # caseta de ladrillo con alero y jaula de equipos (una por foso). Origen: centro
    s=Malla(l); x0,x1,y0,y1,b,h=-1.8,1.8,-4.05,4.05,-.6,2.95
    muro(s,(x1,y0),(x1,y1),b,h,'la_l',v1=3.55); muro(s,(x0,y1),(x0,y0),b,h,'la_l',v1=3.55); muro(s,(x1,y1),(x0,y1),b,h,'la_f',v1=3.55); muro(s,(x0,y0),(x1,y0),b,h,'la_f',v1=3.55)
    cubierta(s,x0-.65,x1+.65,y0-.9,y1+.9,h,.12,'tejado','c_oscuro','c_oscuro')
    k=.012; y=-2.75; s.quad([(x1+k,y-.5,.06),(x1+k,y+.5,.06),(x1+k,y+.5,2.12),(x1+k,y-.5,2.12)],'p_osc')
    if l<3:
        for f in([(x1+k,3.0,.7),(x1+k,3.75,.7),(x1+k,3.75,2.0),(x1+k,3.0,2.0)],[(.55,y1+k,1.0),(-.55,y1+k,1.0),(-.55,y1+k,2.35),(.55,y1+k,2.35)]): s.tira(f,'c_oscuro')
    if l<2:
        s.caja(x1,x1+.08,2.92,3.83,.64,.7,'c_horm',O=None); s.caja(-.63,.63,y1,y1+.09,.93,1.0,'c_horm',S=None)
        for y in(-2.05,.1): s.caja(x1,x1+.015,y,y+.55,1.35,1.75,'c_claro',O=None)
        for x in(-.33,-.11,.11,.33): s.caja(x-.012,x+.012,y1+.02,y1+.045,1.0,2.35,'c_metal')
        s.caja(x1,x1+.05,y-0-2.95,y-2.95+.06,.05,2.18,'c_oscuro',O=None) if 0 else None
    # jaula de equipos junto a la fachada
    a,c,d=x1+3.3,-2.15,3.4; n='c_oscuro'; e=.07 if l<2 else .09
    Y=[c+(d-c)*i/3 for i in range(4)] if l<2 else [c,d]
    for y in Y: s.tubo((a,y,-.3),(a,y,2.25),e,n,8,l<2)
    s.tubo((x1+.12,c,-.3),(x1+.12,c,2.25),e,n,8); s.tubo((x1+.12,d,-.3),(x1+.12,d,2.25),e,n,8)
    if l<3:
        for z in((.25,1.2,2.2) if l<2 else (1.2,2.2)):
            s.tubo((a,c,z),(a,d,z),.05,n,8)
            for y in(c,d): s.tubo((x1+.12,y,z),(a,y,z),.05,n,8)
    s.caja(x1+1.6,x1+2.85,c+.25,c+1.95,.9 if l<2 else 0,2.15,'equipo',B='c_oscuro' if l<2 else None)
    if l<2: [s.caja(x-.05,x+.05,y-.05,y+.05,-.3,.9,'c_oscuro',B=None) for x in(x1+1.7,x1+2.75) for y in(c+.35,c+1.85)]; s.tubo((x1+2.2,c+1.1,2.15),(x1+2.2,c+1.1,2.45),.1,'c_metal',10,True); s.tubo((x1+2.2,c+1.1,2.4),(x1,c+1.1,2.4),.06,'c_metal',8)
    return s

NOMBRES={'LETO_PAR':par,'LETO_PAR_Caseta_Blanca':blanca,'LETO_PAR_Caseta_Beis':beis,'LETO_PAR_Caseta_Ladrillo':ladrillo}
COL={'LETO_PAR':[(-5,0,-17.9,-12.6,-.5,3.4),(-1.9,1.3,-1.6,1.6,-.5,1.4),(-2,1.9,-1.9,1.9,1.4,4.8),(-2.2,3,-.6,.6,4.8,6.5),(-2.4,.5,-7,-5,-.5,5.3),(-7.3,-5,-9.6,-3.95,-.5,1.5)],
 'LETO_PAR_Caseta_Blanca':[(-1.4,1.4,-2.6,2.6,-.5,2.65),(-.9,1.5,5.65,6.95,-.3,1.95)],'LETO_PAR_Caseta_Beis':[(-1.5,1.5,-3.6,3.6,-.5,2.6)],'LETO_PAR_Caseta_Ladrillo':[(-1.8,1.8,-4.1,4.1,-.5,3.05),(1.8,5.1,-2.15,3.4,-.3,2.25)]}
def todo():
    r=[]
    for n,f in NOMBRES.items():
        for l in range(4): o=f(l).objeto(f'{n}_LOD{l:02d}'); r.append(o); print(o.name,len(o.data.polygons))
        s=Malla(3); [s.caja(*c) for c in COL[n]]; s.m=['LETO_PAR_Colision']*len(s.m); r.append(s.objeto('COL_'+n))
    return r
