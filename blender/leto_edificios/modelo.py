"""Recinto de radio del INTA, al noroeste de la pista: LETO_INTA_Torre (se pone tres veces), LETO_INTA_Nave y LETO_INTA_Caseta.
X = hacia la 22 (43.38), Y = noroeste (313.38), Z arriba, a ras de suelo. Origen: centro de cada planta.
Medidas de una foto hecha desde la C5, con la camara resuelta, y de la imagen aerea. Todo sale de este archivo: python hornea.py REPO"""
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
        s.cara(p,[atlas.uv(n,*q) for q in((u0,v0),(u1,v0),(u1,v1),(u0,v1))],m or 'LETO_EDI_'+h)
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
            a,b,c=[F[i] for i in t]; t=t if (b-a).cross(c-a).dot(nor)>0 else t[::-1]; s.cara([F[i] for i in t],[atlas.uv(n,*U[i]) for i in t],'LETO_EDI_'+atlas.P[n][0])
    def tubo(s,a,b,d,n,lados=10,tapas=False):
        a,b=V(a),V(b); L=(b-a).length; w,h=atlas.P[n][1:3]; g=[lados,max(3,lados//2),3,3][s.l]; e=(b-a)/L; x=e.orthogonal().normalized(); y=e.cross(x); s.k+=1; l=min(L,w); u=(s.k*.377%1)*(w-l); c=min(h,math.pi*d); v=(s.k*.619%1)*(h-c)
        R=[(x*math.cos(t)+y*math.sin(t))*d/2 for t in (2*math.pi*i/g for i in range(g+1))]
        for i in range(g): s.quad([a+R[i+1],a+R[i],b+R[i],b+R[i+1]][::-1] if False else [a+R[i],a+R[i+1],b+R[i+1],b+R[i]],n,u,v,u+l,v+c) if False else s.cara([a+R[i],a+R[i+1],b+R[i+1],b+R[i]],[atlas.uv(n,*q) for q in((u,v+c*i/g),(u,v+c*(i+1)/g),(u+l,v+c*(i+1)/g),(u+l,v+c*i/g))],'LETO_EDI_'+atlas.P[n][0])
        if tapas and s.l<2:
            for p,k in((a,-1),(b,1)): q=[p+R[i] for i in range(g)]; q=q if k>0 else q[::-1]; s.cara(q,[atlas.uv(n,.1+(r-p).dot(x),.1+(r-p).dot(y)) for r in q],'LETO_EDI_'+atlas.P[n][0])
    def torno(s,c,perfil,g,n,m=None):                      # superficie de giro: perfil [(r,z)], con zona propia desenrollada
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w,a=atlas.P[n][1:3] if m is None else (1,1); A=[0]; [A.append(A[-1]+math.dist(p,q)) for p,q in zip(perfil,perfil[1:])]
        for (r0,z0),(r1,z1),c0,c1 in zip(perfil,perfil[1:],A,A[1:]):
            for i in range(g):
                P=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for r,z,t in((r0,z0,2*math.pi*i/g),(r0,z0,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*i/g))]
                q=[(w*i/g,a*c0/A[-1]),(w*(i+1)/g,a*c0/A[-1]),(w*(i+1)/g,a*c1/A[-1]),(w*i/g,a*c1/A[-1])]
                if r1<1e-6: P,q=P[:3],q[:3]
                s.cara(P,[atlas.uv(n,*k) for k in q] if m is None else [(k[0],k[1]) for k in q],m or 'LETO_EDI_'+atlas.P[n][0])
    def disco(s,c,r,z,n,g,arriba=True,r0=0,z0=None):       # disco o cono visto desde arriba, zona plana
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w=atlas.P[n][1]; k=w/2-.01; T=[2*math.pi*i/g for i in range(g)]; e=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for t in T]; q=[atlas.uv(n,w/2+min(r,k)*math.cos(t),w/2+min(r,k)*math.sin(t)) for t in T]; M='LETO_EDI_'+atlas.P[n][0]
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
def muro(s,p,q,z0,z1,n,**k): s.quad([(*p,z0),(*q,z0),(*q,z1),(*p,z1)],n,**k)
def losa(s,a,b,c,d,h,n,k=-.6):
    s.quad([(a,c,h),(b,c,h),(b,d,h),(a,d,h)],n)
    for p,q in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))): muro(s,p,q,k,h,'c_horm',v1=h-k)
def cubierta(s,a,b,c,d,z,g,n,canto,bajo):                  # tejado plano con su canto
    s.quad([(a,c,z+g),(b,c,z+g),(b,d,z+g),(a,d,z+g)],n); s.tira([(a,d,z),(b,d,z),(b,c,z),(a,c,z)],bajo)
    for p,q in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))): s.tira([(*p,z),(*q,z),(*q,z+g),(*p,z+g)],canto)

def suelo(s,a,b,c,d,h,k=-.6):                              # losa grande: repite la zona sin estirarla
    n=max(1,math.ceil((b-a)/6)); m=max(1,math.ceil((d-c)/5.6))
    for i in range(n):
        for j in range(m):
            x0,x1,y0,y1=a+(b-a)*i/n,a+(b-a)*(i+1)/n,c+(d-c)*j/m,c+(d-c)*(j+1)/m; s.quad([(x0,y0,h),(x1,y0,h),(x1,y1,h),(x0,y1,h)],'l_horm',u1=x1-x0,v1=y1-y0)
    for p,q in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))):
        L=(V((*q,0))-V((*p,0))).length; g=max(1,math.ceil(L/6))
        for i in range(g): u=[V((*p,0)).lerp(V((*q,0)),t/g) for t in(i,i+1)]; muro(s,(u[0].x,u[0].y),(u[1].x,u[1].y),k,h,'c_horm',u1=L/g,v1=h-k)

# ---- torre: cuatro patas, celosia y cabeza con cuatro brazos
FR=[(0,3.1,'t_rojo'),(3.1,6.2,'t_blanco'),(6.2,9.95,'t_rojo'),(9.95,13.3,'t_blanco'),(13.3,16.4,'t_rojo')]
COD,ALT=5.3,16.4                                           # donde se abren las patas, y alto del cuerpo
def medio(z): return 1.23-(1.23-.89)*z/COD if z<COD else .89-(.89-.725)*(z-COD)/(ALT-COD)
def color(z): return next((n for a,b,n in FR if z<b),'t_rojo')
E4=((-1,-1),(1,-1),(1,1),(-1,1))
def pt(k,z,g=0): h=medio(z)-g; return (E4[k%4][0]*h,E4[k%4][1]*h,z)
def torre(l):
    s=Malla(l); t=lambda a,b,d,n,q=4,tapas=False: s.tubo(a,b,d,n,q,tapas)
    if l<3:
        for x,y in E4: s.caja(x*1.23-.4,x*1.23+.4,y*1.23-.4,y*1.23+.4,-.6,.14,'c_horm',B=None)
    for a,b,n in FR:                                       # patas
        for c,d in(((a,COD),(COD,b)) if a<COD<b else ((a,b),)):
            for k in range(4): t(pt(k,c),pt(k,d),[.14,.145,.17,.21][l],n,8 if l<2 else 4)
    N=[COD+(ALT-COD)*i/[12,8,5,4][l] for i in range([13,9,6,5][l])]; e=[.068,.075,.1,.14][l]
    for i,(a,b) in enumerate(zip(N,N[1:])):
        n=color((a+b)/2)
        for k in range(4):
            if l==0 or (l==1): t(pt(k,a),pt(k+1,b),e,n); t(pt(k+1,a),pt(k,b),e,n)
            else: t(pt(k+(i%2),a),pt(k+1-(i%2),b),e,n)
            if l<2: t(pt(k,b),pt(k+1,b),e,n)
    for k in range(4):                                     # tramo de abajo: V invertida en cada cara, con sus riostras
        p,q=V(pt(k,.14)),V(pt(k+1,.14)); c=(V(pt(k,COD))+V(pt(k+1,COD)))/2; t(pt(k,COD),pt(k+1,COD),e*1.2,'t_blanco')
        for f in(p,q):
            m=f.lerp(c,(3.1-.14)/(COD-.14)); t(f,m,e*1.2,'t_rojo'); t(m,c,e*1.2,'t_blanco')
            if l<2:
                kk=k if f==p else k+1
                for z in(1.6,3.1,4.2): t(f.lerp(c,(z-.14)/(COD-.14)),pt(kk,z),e*.8,color(z-.05))
        if l<3: t(pt(k,3.1),pt(k+1,3.1),e,'t_blanco')
    z1,za,B=ALT+.25,ALT+1.25,2.6                            # collar y cabeza
    for k in range(4):
        h=.86; a,b=[(E4[j%4][0]*h,E4[j%4][1]*h,z1) for j in(k,k+1)]
        if l<3: t(a,b,.12 if l<2 else .16,'t_rojo',6); t(pt(k,ALT),a,.12,'t_rojo',6)
        x,y=E4[k]; d=V((x,y,0)).normalized(); p=V((x*h,y*h,z1)) if l<3 else V(pt(k,ALT)); m=d*1.75+V((0,0,za)); f=d*B+V((0,0,za)); t(p,m,[.1,.1,.13,.2][l],'t_rojo',6)
        o=d*.12+V((0,0,za)); t(o if l<2 else m-d*1.6,f,[.1,.1,.13,.18][l],'t_rojo',6,l<2)
        if l==0: t(p.lerp(m,.5),d*.95+V((0,0,za)),.055,'t_rojo'); s.caja(f.x-.09,f.x+.09,f.y-.09,f.y+.09,za+.05,za+.065,'t_galva')
        if k%2==0: P=[(.03,za+.05),(.03,za+.2),(.095,za+.22),(.105,za+.3),(.105,za+.82),(.07,za+.88),(0,za+.9)] if l<2 else [(.11,za+.1),(.11,za+.85),(0,za+.9)]; s.torno((f.x,f.y),P,14,'t_blanco')     # UHF: cilindro cerrado
        elif l<3:                                          # VHF: dipolo de varilla en un tubo
            t(f,f+V((0,0,.55)),.045,'t_galva',6); s.torno((f.x,f.y),[(.045,za+.5),(.045,za+.68),(0,za+.7)],10,'t_blanco'); t(f+V((0,0,.68)),f+V((0,0,1.3)),.03 if l<2 else .05,'t_blanco',6,l<2)
        if l==0: g=[f+V((0,0,.05)),m-V((0,0,.08)),p.lerp(m,.4)+V((.05,0,0)),V(pt(k,ALT,.08))]; [t(u,v,.022,'t_negro') for u,v in zip(g,g[1:])]
    if l<2:
        for k in range(4): a,b=[V((E4[j%4][0],E4[j%4][1],0)).normalized()*1.75+V((0,0,za)) for j in(k,k+1)]; t(a,b,.07,'t_rojo')
        s.torno((0,0),[(.09,za-.08),(.09,za+.1),(0,za+.1)],10,'t_rojo'); t((0,0,za),(0,0,ALT+2.9),.035,'t_galva',6,True)                                      # pararrayos
    if l<2:                                                # escalera por dentro de la cara que mira a la pista, y mazo de cables
        for a,b,n in FR:
            for c,d in(((a,COD),(COD,b)) if a<COD<b else ((a-.1 if a==0 else a,b),)):
                for x in(-.2,.2): t((x,-medio(c)+.14,c),(x,-medio(d)+.14,d),.045,n)
                t((.45,-medio(c)+.1,c),(.45,-medio(d)+.1,d),.07,'t_negro',6)
        if l==0:
            for i in range(int((ALT-.5)/.32)): z=.5+.32*i; t((-.2,-medio(z)+.14,z),(.2,-medio(z)+.14,z),.026,color(z),3)
    return s

# ---- nave de cubierta curva
NL,NA,ZS,RI=9.75,3.2,1.85,2.2                               # medio largo, medio ancho, arranque de la curva y su altura
def curva(g): return [(-NA*math.cos(math.pi*i/g),ZS+RI*math.sin(math.pi*i/g)) for i in range(g+1)]
def nave(l):
    s=Malla(l); C=curva([28,16,10,6][l]); W=atlas.P['bov']
    A=[0]; [A.append(A[-1]+math.dist(p,q)) for p,q in zip(C,C[1:])]; K=W[2]/A[-1]; v=.1 if l<2 else 0
    def piel(x0,x1,dz,u0,u1):
        for (y0,z0),(y1,z1),a,b in zip(C,C[1:],A,A[1:]): s.quad([(x0,y0*(1+dz/3),z0+dz),(x1,y0*(1+dz/3),z0+dz),(x1,y1*(1+dz/3),z1+dz),(x0,y1*(1+dz/3),z1+dz)],'bov',u0,a*K,u1,b*K)
    n=4
    for i in range(n): x0=-NL-v+(2*NL+2*v)*i/n; x1=-NL-v+(2*NL+2*v)*(i+1)/n; piel(x0,x1,.07 if l<2 else 0,*((0,4.9) if i%2==0 else (4.9,0)))
    for k in(-1,1):                                        # hastiales, con el canto de la cubierta encima
        x=k*NL; p=[(-NA,-.6)]+C+[(NA,-.6)]; p=p[::-1] if k>0 else p
        q=[(x,y,z) for y,z in p]; u=[((y+NA) if k>0 else NA-y,z+.6) for y,z in p]
        [s.cara([V(q[i]) for i in t],[atlas.uv('hastial',*u[i]) for i in t],'LETO_EDI_Equipo') for t in orden(q,k)]
        def cara(r,w): s.tira(r if (V(r[1])-V(r[0])).cross(V(r[2])-V(r[0])).dot(V(w))>0 else r[::-1],'t_gris')
        if l<2:
            for (y0,z0),(y1,z1) in zip(C,C[1:]): f=1+.07/3; xe=k*(NL+v); cara([(xe,y0,z0),(xe,y1,z1),(xe,y1*f,z1+.07),(xe,y0*f,z0+.07)],(k,0,0)); cara([(x,y0,z0),(x,y1,z1),(xe,y1,z1),(xe,y0,z0)],(0,-y0-y1,-1.5))
    for i in range(3):                                     # muros largos, de ladrillo
        a,b=-NL+6.5*i,-NL+6.5*(i+1); muro(s,(a,-NA),(b,-NA),-.6,ZS,'ladr',v1=2.45); muro(s,(b,NA),(a,NA),-.6,ZS,'ladr',v1=2.45)
    if l<2:
        for k in(-1,1): y=k*(NA+.07); s.caja(-NL-v,NL+v,min(y,k*NA-k*.02),max(y,k*NA-k*.02),ZS-.06,ZS+.07,'t_gris')        # alero
    g=.05 if l<2 else .015
    def pon(x,w,z,h,n,y=-NA):
        s.quad([(x-w/2,y-g,z),(x+w/2,y-g,z),(x+w/2,y-g,z+h),(x-w/2,y-g,z+h)],n)
        if l<2: s.caja(x-w/2-.05,x+w/2+.05,y-g+.004,y,z-.05,z+h+.05,'t_blanco',N=None)
    pon(-6.05,2.4,-.05 if l<2 else 0,1.75,'puerta_b'); pon(-.25,1.1,.7,.95,'vent2'); pon(4.55,1.1,.7,.95,'vent2')
    s.quad([(NL+g,-.67,.02),(NL+g,.28,.02),(NL+g,.28,1.92),(NL+g,-.67,1.92)],'puerta_r')
    if l<2: s.caja(NL,NL+g-.004,-.73,.34,.0,1.98,'t_gris',O=None); s.caja(NL,NL+.9,-.95,.55,-.4,.05,'c_horm',B=None)
    if l<3:
        for i in range(4): a,b=-NL+4.875*i,-NL+4.875*(i+1); s.quad([(a,-NA-1.05,.05),(b,-NA-1.05,.05),(b,-NA,.05),(a,-NA,.05)],'l_horm',u1=4.875,v1=1.05); muro(s,(a,-NA-1.05),(b,-NA-1.05),-.5,.05,'c_horm',u1=4.875,v1=.55)      # acera
        for k in(-1,1): s.quad([(NL,-NA-1.05,-.5),(NL,-NA,-.5),(NL,-NA,.05),(NL,-NA-1.05,.05)] if k>0 else [(-NL,-NA,-.5),(-NL,-NA-1.05,-.5),(-NL,-NA-1.05,.05),(-NL,-NA,.05)],'c_horm',u1=1.05,v1=.55)
    if l<2:
        for x in(-5.2,5.2): s.tubo((x,0,ZS+RI-.02),(x,0,ZS+RI+.32),.2,'t_galva',10); s.torno((x,0),[(.17,ZS+RI+.3),(.17,ZS+RI+.33),(0,ZS+RI+.44)],10,'t_galva')      # ventilacion de cumbrera
    return s
def orden(q,k):                                            # abanico plano, con la cara hacia fuera
    r=[]
    for t in tessellate_polygon([[V(p) for p in q]]):
        a,b,c=[V(q[i]) for i in t]; r.append(t if (b-a).cross(c-a).x*k>0 else t[::-1])
    return r

# ---- caseta de ladrillo
CX,CY,CH,CR=4.75,6.5,3.1,.38
def caseta(l):
    s=Malla(l); P=((-CX,-CY),(CX,-CY),(CX,CY),(-CX,CY))
    def pared(p,q,n):
        p,q=V((*p,0)),V((*q,0)); L=(q-p).length
        for i in range(n): a,b=p.lerp(q,i/n),p.lerp(q,(i+1)/n); muro(s,(a.x,a.y),(b.x,b.y),-.6,CH,'ladr',u1=L/n)
    pared(P[0],P[1],2); pared(P[1],P[2],2); pared(P[2],P[3],2); pared(P[3],P[0],2)
    for k in(-1,1):                                        # testeros bajo el tejado
        y=k*CY; q=[(-CX,y,CH),(CX,y,CH),(0,y,CH+CR)]; u=[(.2,2.2),(6.3,2.2),(3.2,2.6)]; s.cara(q if k<0 else [q[1],q[0],q[2]],[atlas.uv('ladr',*r) for r in u],'LETO_EDI_Equipo')
    v,g=.25,.08; zc=CH+CR+g; zb=CH+g-CR*v/CX
    for k in(-1,1):
        for i in range(2):
            y0,y1=-CY-v+(2*CY+2*v)*i/2,-CY-v+(2*CY+2*v)*(i+1)/2; x=k*(CX+v); q=[(x,y1,zb),(x,y0,zb),(0,y0,zc),(0,y1,zc)] if k<0 else [(x,y0,zb),(x,y1,zb),(0,y1,zc),(0,y0,zc)]; s.quad(q,'chapa',v1=5.0)
        if l<3:
            x=k*(CX+v); a,b=(-CY-v,CY+v) if k>0 else (CY+v,-CY-v); s.tira([(x,a,zb-.1),(x,b,zb-.1),(x,b,zb),(x,a,zb)],'t_gris'); s.tira([(x,b,zb-.1),(x,a,zb-.1),(k*CX,a,zb-.1),(k*CX,b,zb-.1)],'t_gris')
            for y,o in((-CY-v,-1),(CY+v,1)):
                q=[(x,y,zb-.1),(0,y,zc-.1),(0,y,zc),(x,y,zb)]; s.tira(q if k*o>0 else [q[1],q[0],q[3],q[2]],'t_gris')
                r=[(x,y,zb-.1),(0,y,zc-.1),(0,o*CY,zc-.1),(x,o*CY,zb-.1)]; s.tira(r if k*o<0 else r[::-1],'t_gris')
    if l<2: s.caja(-.16,.16,-CY-v,CY+v,zc-.02,zc+.03,'t_gris',B=None)
    g=.05 if l<2 else .015
    def pon(c,eje,sg,w,z,h,n):                             # hueco en la pared x=sg*CX (eje x) o y=sg*CY (eje y)
        f=(lambda t,k,z:(sg*(CX+k),t,z)) if eje=='x' else (lambda t,k,z:(t,sg*(CY+k),z)); r=1 if (eje=='x')==(sg>0) else -1; a,b=c-r*w/2,c+r*w/2
        s.quad([f(a,g,z),f(b,g,z),f(b,g,z+h),f(a,g,z+h)],n)
        if l<2:
            X=sorted((f(a,0,0)[0],f(b,g-.004,0)[0])); Y=sorted((f(a,0,0)[1],f(b,g-.004,0)[1])); X=(X[0]-(eje=='y')*.07,X[1]+(eje=='y')*.07); Y=(Y[0]-(eje=='x')*.07,Y[1]+(eje=='x')*.07)
            s.caja(*X,*Y,z-.07 if z>.2 else z,z+h+.07,'t_blanco' if n!='puerta' else 't_gris')
    pon(-CY+2.6,'x',1,1.4,.75,1.35,'vent'); pon(CY-3.2,'x',1,1.4,.75,1.35,'vent'); pon(.6,'y',-1,1.0,.12,2.1,'puerta'); pon(-2.6,'y',-1,1.4,.75,1.35,'vent')
    for y in(-3.4,3.0): pon(y,'x',-1,1.4,.75,1.35,'vent')
    if l<3: suelo(s,-.9,2.1,-CY-1.3,-CY,.1); 
    if l<2:
        s.caja(-.1,1.3,-CY-.8,-CY,2.42,2.5,'t_gris')                                                                  # marquesina
        for k in(-1,1):                                    # canalon y bajantes
            x=k*(CX+v+.06); s.tubo((x,-CY-v,zb-.05),(x,CY+v,zb-.05),.12,'t_gris',8,True)
            for y in(-CY+.25,): s.tubo((x,y,zb-.08),(k*(CX+.07),y,zb-.45),.08,'t_gris',8); s.tubo((k*(CX+.07),y,zb-.45),(k*(CX+.07),y,.05),.08,'t_gris',8)
        for y in(-1.2,.6): s.caja(CX,CX+.34,y-.42,y+.42,1.9,2.5,'t_blanco',O=None)                                     # aire acondicionado
    return s

NOMBRES={'LETO_INTA_Torre':torre,'LETO_INTA_Nave':nave,'LETO_INTA_Caseta':caseta}
COL={'LETO_INTA_Torre':[(-1.25,1.25,-1.25,1.25,-.5,16.5)],'LETO_INTA_Nave':[(-NL,NL,-NA,NA,-.5,3.9)],'LETO_INTA_Caseta':[(-CX,CX,-CY,CY,-.5,3.4)]}
def todo():
    r=[]
    for n,f in NOMBRES.items():
        for l in range(4): o=f(l).objeto(f'{n}_LOD{l:02d}'); r.append(o); print(o.name,len(o.data.polygons))
        s=Malla(3); [s.caja(*c) for c in COL[n]]; s.m=['LETO_EDI_Colision']*len(s.m); r.append(s.objeto('COL_'+n))
    return r
