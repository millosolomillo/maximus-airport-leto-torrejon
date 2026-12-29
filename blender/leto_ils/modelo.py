"""ILS de la pista 22 de Torrejon (ITJA): LETO_ILS_LOC (localizador), LETO_ILS_GP (senda, DME y su caseta), LETO_ILS_Caseta (la del localizador) y LETO_ILS_Equipos.
X = hacia la 22 (43.38), Y = noroeste (313.38), Z arriba, a ras de suelo. Origenes: centro de las 14 antenas, en el eje de pista; pie del mastil de la senda; centro de la caseta; centro de los equipos.
Plantas y sitios, de la imagen aerea; separacion entre antenas, de la FAA Order 6750.54, figura 2-15. Todo sale de este archivo: python hornea.py REPO"""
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
        s.cara(p,[atlas.uv(n,*q) for q in((u0,v0),(u1,v0),(u1,v1),(u0,v1))],m or 'LETO_ILS_'+h)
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
            a,b,c=[F[i] for i in t]; t=t if (b-a).cross(c-a).dot(nor)>0 else t[::-1]; s.cara([F[i] for i in t],[atlas.uv(n,*U[i]) for i in t],'LETO_ILS_'+atlas.P[n][0])
    def tubo(s,a,b,d,n,lados=10,tapas=False):
        a,b=V(a),V(b); L=(b-a).length; w,h=atlas.P[n][1:3]; g=[lados,max(3,lados//2),3,3][s.l]; e=(b-a)/L; x=e.orthogonal().normalized(); y=e.cross(x); s.k+=1; l=min(L,w); u=(s.k*.377%1)*(w-l); c=min(h,math.pi*d); v=(s.k*.619%1)*(h-c)
        R=[(x*math.cos(t)+y*math.sin(t))*d/2 for t in (2*math.pi*i/g for i in range(g+1))]
        for i in range(g): s.quad([a+R[i+1],a+R[i],b+R[i],b+R[i+1]][::-1] if False else [a+R[i],a+R[i+1],b+R[i+1],b+R[i]],n,u,v,u+l,v+c) if False else s.cara([a+R[i],a+R[i+1],b+R[i+1],b+R[i]],[atlas.uv(n,*q) for q in((u,v+c*i/g),(u,v+c*(i+1)/g),(u+l,v+c*(i+1)/g),(u+l,v+c*i/g))],'LETO_ILS_'+atlas.P[n][0])
        if tapas and s.l<2:
            for p,k in((a,-1),(b,1)): q=[p+R[i] for i in range(g)]; q=q if k>0 else q[::-1]; s.cara(q,[atlas.uv(n,.1+(r-p).dot(x),.1+(r-p).dot(y)) for r in q],'LETO_ILS_'+atlas.P[n][0])
    def torno(s,c,perfil,g,n,m=None):                      # superficie de giro: perfil [(r,z)], con zona propia desenrollada
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w,a=atlas.P[n][1:3] if m is None else (1,1); A=[0]; [A.append(A[-1]+math.dist(p,q)) for p,q in zip(perfil,perfil[1:])]
        for (r0,z0),(r1,z1),c0,c1 in zip(perfil,perfil[1:],A,A[1:]):
            for i in range(g):
                P=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for r,z,t in((r0,z0,2*math.pi*i/g),(r0,z0,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*i/g))]
                q=[(w*i/g,a*c0/A[-1]),(w*(i+1)/g,a*c0/A[-1]),(w*(i+1)/g,a*c1/A[-1]),(w*i/g,a*c1/A[-1])]
                if r1<1e-6: P,q=P[:3],q[:3]
                s.cara(P,[atlas.uv(n,*k) for k in q] if m is None else [(k[0],k[1]) for k in q],m or 'LETO_ILS_'+atlas.P[n][0])
    def disco(s,c,r,z,n,g,arriba=True,r0=0,z0=None):       # disco o cono visto desde arriba, zona plana
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w=atlas.P[n][1]; k=w/2-.01; T=[2*math.pi*i/g for i in range(g)]; e=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for t in T]; q=[atlas.uv(n,w/2+min(r,k)*math.cos(t),w/2+min(r,k)*math.sin(t)) for t in T]; M='LETO_ILS_'+atlas.P[n][0]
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

LED='LETO_TACAN_Baliza_LED'
def suelo(s,a,b,c,d,h,k=-.6):                              # losa grande: repite la zona sin estirarla
    n=max(1,math.ceil((b-a)/6)); m=max(1,math.ceil((d-c)/5.6))
    for i in range(n):
        for j in range(m):
            x0,x1,y0,y1=a+(b-a)*i/n,a+(b-a)*(i+1)/n,c+(d-c)*j/m,c+(d-c)*(j+1)/m; s.quad([(x0,y0,h),(x1,y0,h),(x1,y1,h),(x0,y1,h)],'l_horm',u1=x1-x0,v1=y1-y0)
    for p,q in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))):
        L=(V((*q,0))-V((*p,0))).length; g=max(1,math.ceil(L/6))
        for i in range(g): u=[V((*p,0)).lerp(V((*q,0)),t/g) for t in(i,i+1)]; muro(s,(u[0].x,u[0].y),(u[1].x,u[1].y),k,h,'c_horm',u1=L/g,v1=h-k)
def luces(s,x,y,z):                                        # luz de obstaculo doble: poste sujeto a la pata de atras, horquilla y dos fanales
    n='t_galva'
    if s.l<2:
        s.tubo((x,y,.08),(x,y,z-.13),.042,n,10); s.tubo((x,y,z-.2),(x,y,z-.1),.06,n,10,True); W=[(-.115,z),(-.1,z-.07),(-.05,z-.11),(.05,z-.11),(.1,z-.07),(.115,z)]
        for a,b in zip(W,W[1:]): s.tubo((x,y+a[0],a[1]),(x,y+b[0],b[1]),.045,n,8)
        for k in(-.115,.115): s.torno((x,y+k),[(.03,z-.01),(.062,z+.03),(.066,z+.07)],14,n); s.torno((x,y+k),[(.066,z+.07),(.066,z+.085),(.052,z+.086)],14,'t_rojo'); s.torno((x,y+k),[(.052,z+.086),(.056,z+.13),(.054,z+.19),(.038,z+.225),(0,z+.24)],14,'t_rojo',LED)
        for h in(.75,1.45): s.caja(x-.03,x+.13,y-.03,y+.03,h,h+.035,n)                                        # abrazaderas
    elif s.l==2: s.tubo((x,y,0),(x,y,z),.06,n,6); s.torno((x,y),[(.09,z),(.08,z+.18),(0,z+.24)],8,'t_rojo',LED)

GRADOS=(108,378,648,918,1187,1457,1727)                    # de cada par al centro, en grados electricos; a 109,50 MHz la onda mide 2,738 m
SITIOS=sorted(k*g*2.738/360 for g in GRADOS for k in(-1,1))
XA,ZA,LA,HA,GA=.45,1.80,2.74,.22,.065                      # antena: parte de atras, cara de abajo, largo, canto y medio grueso (FAA 6750.54: a 6 pies del suelo, 9 pies de largo y dos patas)
PATAS=(XA+.09,XA+1.8)
def antena(s,y):                                           # caja cerrada de morro redondo, con siete varillas por lado a dos alturas (foto del ILS Selex 2100)
    l=s.l; n='t_naranja'; r=HA/2; g=[7,4,3,1][l]; x1=XA+LA-r
    N=[(x1+r*math.sin(math.pi*i/g),r-r*math.cos(math.pi*i/g)) for i in range(g+1)] if l<3 else [(XA+LA,0),(XA+LA,HA)]; C=[(XA,0)]+N+[(XA,HA)]
    for k in(-1,1):
        q=[(x,y+k*GA,ZA+z) for x,z in C]; t=[(x-XA,z) for x,z in C]; s.poli(q if k<0 else q[::-1],t if k<0 else t[::-1],'lpd')
    for (a,b),(c,d) in zip(C,C[1:]): s.tira([(a,y-GA,ZA+b),(a,y+GA,ZA+b),(c,y+GA,ZA+d),(c,y-GA,ZA+d)],n)
    s.quad([(XA,y+GA,ZA),(XA,y-GA,ZA),(XA,y-GA,ZA+HA),(XA,y+GA,ZA+HA)],'t_naranja',0,0,.13,.22)
    if l==0:
        s.caja(XA-.012,XA,y-GA-.012,y+GA+.012,ZA-.01,ZA+HA+.012,n); s.caja(XA,x1,y-GA-.008,y+GA+.008,ZA+HA-.001,ZA+HA+.007,n,B=None,O=None)      # tapa de atras y pestana de arriba
    largo=[1.36,1.31,1.25,1.18,1.11,1.04,.97]; I=range(7) if l<2 else(0,2,4,6) if l==2 else(1,5)
    for i in I:
        x=XA+atlas.DIP[i]; w=largo[i]/2
        for k in(-1,1):
            z=ZA+(HA*.74 if (i%2==0)==(k>0) else HA*.3)
            if l==0: s.tubo((x,y+k*GA,z),(x,y+k*w,z),.028,n,6); q=[V((x,y+k*w,z))+V((math.cos(t),0,k*-math.sin(t)))*.014 for t in[math.pi/3*u for u in range(6)]]; s.cara(q[::-1] if 0 else q,[atlas.uv(n,.1+.01*u,.1) for u in range(6)],'LETO_ILS_Equipo')
            elif l==1: s.tubo((x,y+k*GA,z),(x,y+k*w,z),.03,n,6)
            else: s.caja(x-.02,x+.02,min(y+k*GA,y+k*w),max(y+k*GA,y+k*w),z-.02,z+.02,n,B=n if l==2 else None,O=n if l==2 else None)
    for x in PATAS:
        if l==3: s.caja(x-.05,x+.05,y-.05,y+.05,.08,ZA,n,T=None,B=None); continue
        s.tubo((x,y,.08),(x,y,ZA),.095,n,12)
        if l<2:
            s.torno((x,y),[(.12,.08),(.12,.1),(.055,.105)],12,n); s.caja(x-.09,x+.09,y-.062,y+.062,ZA-.022,ZA,n)
            if l==0:
                s.torno((x,y),[(.055,.105),(.055,.16),(.048,.18)],12,n); s.torno((x,y),[(.0475,ZA-.12),(.056,ZA-.1),(.056,ZA-.022)],12,n)
                for t in range(4): u,v=x+.092*math.cos(rad(45+90*t)),y+.092*math.sin(rad(45+90*t)); s.caja(u-.01,u+.01,v-.01,v+.01,.1,.13,'t_galva',B=None)
    if l==0:                                               # cable de la antena: del canal, por la pata de atras, a la tapa
        x=PATAS[0]-.075; s.tubo((x,y+.02,.45),(x,y+.02,ZA+.03),.026,'t_negro',5); s.tubo((x,y+.02,ZA+.03),(XA+.01,y+.02,ZA+.07),.026,'t_negro',5)
        for z in(.85,1.45): s.torno((PATAS[0],y),[(.053,z),(.053,z+.02)],12,'t_galva')
def loc(l):
    s=Malla(l); suelo(s,-1.35,4.6,-13.9,13.9,.08)
    for y in SITIOS: antena(s,y)
    a0,a1,z0,z1=.1,.42,.24,.5                              # canal blanco de cables, detras de las patas, y armario de reparto
    if l<2:
        e=[-13.4]+[(a+b)/2 for a,b in zip(SITIOS,SITIOS[1:])]+[13.4]
        for i,(a,b) in enumerate(zip(e,e[1:])):
            s.caja(a0,a1,a,b,z0,z1,'t_blanco',S=None if i else 't_blanco',N=None if i<13 else 't_blanco')
            if l==0:
                s.caja(a0-.012,a1+.012,a+.004,b-.004,z1-.03,z1+.012,'t_blanco')
                for y in(a+.35,b-.35): s.caja(a0-.006,a0,y-.02,y+.02,z0+.06,z1-.06,'t_galva',E=None)
        for y in SITIOS:
            for x in(a0+.05,a1-.05): s.caja(x-.02,x+.02,y-.02,y+.02,.08,z0,'t_galva',T=None,B=None)
            if l==0: s.caja(a0+.01,a1-.01,y-.05,y+.05,.08,.092,'t_galva',B=None)
    else:
        for i in range(7 if l==2 else 1): L=26.8/(7 if l==2 else 1); s.caja(a0,a1,-13.4+L*i,-13.4+L*(i+1),z0 if l==2 else .08,z1,'t_blanco')
    s.caja(-.52,a0-.02,-.65,.65,.2,1.0,'t_blanco',O='caja_f')
    if l<2:
        s.caja(-.57,a0,-.69,.69,1.0,1.035,'t_blanco')
        for x in(-.45,.0):
            for y in(-.55,.55): s.caja(x-.03,x+.03,y-.03,y+.03,.08,.2,'t_galva',T=None,B=None); s.caja(x-.06,x+.06,y-.06,y+.06,.08,.095,'t_galva',B=None)
        s.quad([(-.531,.26,.4),(-.531,-.26,.4),(-.531,-.26,.747),(-.531,.26,.747)],'placa_loc'); s.caja(-.53,-.52,-.26,.26,.4,.747,'t_galva',O=None,E=None)
    for y in(SITIOS[0]-.14,SITIOS[-1]+.14): luces(s,PATAS[0]-.1,y,2.3)
    return s

X2,Y2,H2=3.1,2.85,2.95                                     # media planta de las casetas y su alto
def caseta(s,cx,cy,placa):
    l=s.l; x0,x1,y0,y1=cx-X2,cx+X2,cy-Y2,cy+Y2
    muro(s,(x0,y0),(x1,y0),-.6,H2,'muro_l',v1=3.55); muro(s,(x1,y1),(x0,y1),-.6,H2,'muro_l',v1=3.55); muro(s,(x1,y0),(x1,y1),-.6,H2,'muro_c',v1=3.55); muro(s,(x0,y1),(x0,y0),-.6,H2,'muro_c',v1=3.55)
    cubierta(s,x0-.25,x1+.25,y0-.25,y1+.25,H2,.17,'techo','t_blanco','t_blanco')
    suelo(s,x0-.95,x1+.3,y0-1.0,y1+.3,.1,-1.3)       # el terreno baja hasta 1 m bajo la del localizador
    p=cy+.6; k=.055 if l<2 else .012
    s.quad([(x0-k,p+.5,.11),(x0-k,p-.5,.11),(x0-k,p-.5,2.2),(x0-k,p+.5,2.2)],'puerta')
    if l<2:
        s.caja(x0-.05,x0,p-.57,p+.57,.1,2.27,'t_gris',E=None); s.caja(x0-.7,x0,p-.8,p+.8,2.42,2.48,'t_blanco')
        for z,n in((1.62,'rayo'),(1.43,'radio')): s.quad([(x0-.06,p+.085,z),(x0-.06,p-.085,z),(x0-.06,p-.085,z+.15),(x0-.06,p+.085,z+.15)],n)
        a,b,c=p-.85,p-1.57,1.42; s.caja(x0-.012,x0,b,a,c,c+.48,'t_galva',O=None,E=None); s.quad([(x0-.013,a,c),(x0-.013,b,c),(x0-.013,b,c+.48),(x0-.013,a,c+.48)],placa)
    if l<3:
        for y in(cy-2.1,cy+2.1): s.caja(x0-.34,x0,y-.42,y+.42,.35 if y<cy else 2.0,1.0 if y<cy else 2.65,'t_blanco',O='ac',E=None)      # aparatos de aire
        for x in(cx-1.4,cx+1.4): s.caja(x-.45,x+.45,y0-.03,y0,2.1,2.7,'t_gris',S='rejilla',N=None)
    if l<2:
        for y in(cy-2.1,): s.caja(x0-.3,x0-.05,y-.3,y+.3,.1,.35,'t_galva',B=None,T=None)
        s.tubo((x1+.05,y1-.3,.1),(x1+.05,y1-.3,H2),.08,'t_blanco',8); s.caja(x0-.14,x0,p-.1,p+.1,2.55,2.72,'t_gris',E=None)

def bandas(z0,z1,n): return [(z0+(z1-z0)*i/n,z0+(z1-z0)*(i+1)/n,'t_naranja' if i%2==0 else 't_blanco') for i in range(n)]
ALT,ANT=17.0,(6.7,11.0,15.3)
def senda(s,z):                                            # antena de la senda: reflector en V de varillas y dipolos en un tubo cerrado, abierta a la aproximacion de la 22
    l=s.l; n='t_naranja'; x0=.46; ang=rad(48); B=.78; w=.72
    if l<2:
        s.caja(x0-.05,x0,-.05,.05,z-.85,z+.85,n)                                             # montante, con dos garras al mastil
        for h in(-.7,.7): s.caja(.18,x0-.05,-.32,.32,z+h-.03,z+h+.03,'t_galva'); s.caja(x0-.055,x0-.05,-.12,.12,z+h-.05,z+h+.05,'t_galva',E=None) if l==0 else None
        s.tubo((x0,0,z),(x0+.42,0,z),.05,n,8)
    for k in(-1,1):
        P=lambda d:(x0+d*math.cos(ang),z+k*d*math.sin(ang))
        for y in((-.42,.42) if l<3 else (0,)):
            a,b=P(0),P(B); s.tubo((a[0],y,a[1]),(b[0],y,b[1]),.045 if l<3 else .1,n,6,True)
        for d in([.12,.28,.44,.6,.76] if l<2 else [.2,.48,.76] if l==2 else [.4,.76]): p=P(d); s.tubo((p[0],-w,p[1]),(p[0],w,p[1]),.024 if l<2 else .05,n,6,l==0)
    if l<2: s.tubo((x0,-.42,z),(x0,.42,z),.05,n,8,True)
    s.tubo((x0+.4,-.66,z),(x0+.4,.66,z),.13,n,12,True)
    if l==0:
        for y in(-.66,.66): s.tubo((x0+.4,y-.012,z),(x0+.4,y+.012,z),.15,n,12,True)
def gp(l):
    s=Malla(l); r=.36; P=[(r*math.cos(rad(g)),r*math.sin(rad(g))) for g in(60,180,300)]; B=bandas(.25,ALT,7); color=lambda z:next((n for a,b,n in B if z<b),B[-1][2])
    s.caja(-.8,.8,-.8,.8,-.6,.25,'c_horm',B=None)
    if l<3:
        for a,b,n in B:
            for x,y in P: s.tubo((x,y,a),(x,y,b),.07 if l<2 else .1,n,8)
        paso=[.6,1.2,2.4][l]; k=round((ALT-.3)/paso); paso=(ALT-.3)/k
        for i in range(k):
            z=.3+paso*i; n=color(z+paso/2)
            for j in range(3):
                a,b=P[j],P[(j+1)%3]; a,b=(a,b) if i%2 else (b,a); s.tubo((*a,z),(*b,z+paso),.028 if l==0 else .036 if l==1 else .05,n,4)
                if l==0: s.tubo((*a,z+paso),(*b,z+paso),.028,n,4)
        if l==0:                                           # tramos embridados, escalera por dentro y cables
            for a,b,n in B[:-1]:
                for x,y in P: s.tubo((x,y,b-.02),(x,y,b+.02),.13,'t_galva',8,True)
            for x,y in P: s.caja(x-.09,x+.09,y-.09,y+.09,.25,.275,'t_galva',B=None)
            for a,b,n in B: [s.tubo((-.1,y,a),(-.1,y,b),.032,n,4) for y in(-.17,.17)]
            for i in range(int((ALT-.8)/.33)): z=.7+.33*i; s.tubo((-.1,-.17,z),(-.1,.17,z),.022,color(z),3)
        if l<2:
            for i,z in enumerate(ANT): y=-.05+.05*i; s.tubo((.12,y,.25),(.12,y,z),.034,'t_negro',5); s.tubo((.12,y,z),(.46,0,z),.034,'t_negro',5)
    else:
        for a,b,n in B: s.tubo((0,0,a),(0,0,b),.42,n,3)
    for z in ANT: senda(s,z)
    if l<2:
        s.caja(-.5,-.42,-.22,.22,1.3,1.75,'t_gris'); s.tubo((-.36,.0,ALT),(-.36,.0,ALT+1.2),.022,'t_galva',6,True)      # caja de conexiones y pararrayos
    if l<3:
        z=ALT+.12
        if l<2: s.tubo((P[0][0],P[0][1],ALT),(P[0][0],P[0][1],z),.045,'t_galva',8); s.caja(P[0][0]-.02,P[0][0]+.02,P[0][1]-.14,P[0][1]+.14,z-.02,z+.02,'t_galva')
        for k in((-.12,.12) if l<2 else (0,)):
            c=(P[0][0],P[0][1]+k); s.torno(c,[(.03,z),(.062,z+.03),(.066,z+.08),(.052,z+.082)],14,'t_galva'); s.torno(c,[(.052,z+.082),(.056,z+.13),(.054,z+.19),(.038,z+.225),(0,z+.24)],14,'t_rojo',LED)
    # mastil corto de la esquina: el DME, por el sitio y la forma (deducido)
    x,y=-3.05,3.6; s.caja(x-.3,x+.3,y-.3,y+.3,-.5,.12,'c_horm',B=None)
    for a,b,n in(bandas(.12,4.75,5) if l<3 else [(.12,4.75,'t_blanco')]): s.tubo((x,y,a),(x,y,b),.1 if l<2 else .12,n,10)
    s.torno((x,y),[(.05,4.75),(.1,4.8),(.1,6.3),(.06,6.38),(0,6.4)] if l<2 else [(.1,4.75),(.1,6.35),(0,6.4)],14,'t_blanco')
    if l<2: s.tubo((x,y,2.4),(-3.45,2.8,2.4),.05,'t_galva',6); s.caja(-3.45,-.6,-.4,-.2,.02,.16,'t_gris',B=None); s.caja(-3.5,-3.44,-.42,-.18,.0,.5,'t_gris',B=None)
    caseta(s,-6.55,.2,'placa_gp'); return s
def caseta_loc(l): s=Malla(l); caseta(s,0,0,'placa_loc'); return s
def equipos(l):                                            # tres equipos bajos junto a la senda: planta y alto de la imagen aerea, aspecto inventado
    s=Malla(l); suelo(s,-5.4,1.4,.7,4.7,.08); suelo(s,1.4,6.6,-2.3,2.6,.07)
    for x0,x1,y0,y1,h in((-4.9,.4,1.7,4.3,1.75),(2.8,5.3,1.9,4.0,1.9),(-5.0,-2.1,-7.7,-6.0,1.5)):
        (s.caja(x0-.12,x1+.12,y0-.12,y1+.12,-.4,.16,'c_horm',B=None) if l<3 else None); g=x1-x0>4; z=.16 if l<3 else -.4
        s.caja(x0,x1,y0,y1,z,h,'eq_l',S='eq_f' if g else 'eq_l',N='eq_f' if g else 'eq_l',T='eq_t',B=None)
        if l<2: s.caja(x0-.05,x1+.05,y0-.05,y1+.05,h,h+.05,'t_gris',T='eq_t')
        if l==0:
            for x in(x0+.25,x1-.25): s.caja(x-.05,x+.05,y0+.2,y1-.2,h+.05,h+.09,'t_gris',B=None)      # perfiles del techo
    return s

NOMBRES={'LETO_ILS_LOC':loc,'LETO_ILS_GP':gp,'LETO_ILS_Caseta':caseta_loc,'LETO_ILS_Equipos':equipos}
COL={'LETO_ILS_LOC':[(-.5,3.2,-13.6,13.6,-.3,2.0)],'LETO_ILS_GP':[(-.45,.5,-.45,.45,-.5,17),(-9.65,-3.45,-2.65,3.05,-.5,3.1),(-3.2,-2.9,3.45,3.75,-.3,6.3)],'LETO_ILS_Caseta':[(-X2,X2,-Y2,Y2,-.5,3.1)],
 'LETO_ILS_Equipos':[(-4.9,.4,1.7,4.3,-.3,1.8),(2.8,5.3,1.9,4.0,-.3,1.95),(-5,-2.1,-7.7,-6,-.3,1.55)]}
def todo():
    r=[]
    for n,f in NOMBRES.items():
        for l in range(4): o=f(l).objeto(f'{n}_LOD{l:02d}'); r.append(o); print(o.name,len(o.data.polygons))
        s=Malla(3); [s.caja(*c) for c in COL[n]]; s.m=['LETO_ILS_Colision']*len(s.m); r.append(s.objeto('COL_'+n))
    return r
