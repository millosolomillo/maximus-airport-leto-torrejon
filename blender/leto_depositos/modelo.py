"""Puestos de combustible: recinto con equipos (3 o 4 depositos por lado), losa vacia, tapas, poste y tubo en cuello de cisne.
X = hacia la 22, Y = hacia la pista, Z arriba, a ras de suelo; origen en el centro de cada pieza. El frente (-Y) mira a la plataforma.
VOLUMEN SIMPLE: formas y medidas, sin texturas ni biseles."""
import bpy, bmesh, math
from mathutils import Vector as V
import datos as d
HUNDE = -.45                                # lo que entra la base en el terreno
class Malla:
    def __init__(s): s.v=[]; s.f=[]; s.m=[]
    def cara(s,p,m): i=len(s.v); s.v+=[tuple(q) for q in p]; s.f.append(tuple(range(i,i+len(p)))); s.m.append(m)
    def prisma(s,planta,z0,z1,m,arriba=None,base=False):         # planta en sentido antihorario
        n=len(planta)
        for i in range(n): a,b=planta[i],planta[(i+1)%n]; s.cara([(*a,z0),(*b,z0),(*b,z1),(*a,z1)],m)
        s.cara([(*p,z1) for p in planta],arriba or m)
        if base: s.cara([(*p,z0) for p in planta[::-1]],m)
    def caja(s,x0,x1,y0,y1,z0,z1,m,**k): s.prisma([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,m,**k)
    def torno(s,c,perfil,g,m):                                   # perfil [(r,z)] de abajo arriba por fuera
        for (r0,z0),(r1,z1) in zip(perfil,perfil[1:]):
            for i in range(g):
                t,u=2*math.pi*i/g,2*math.pi*(i+1)/g; q=[(c[0]+r*math.cos(w),c[1]+r*math.sin(w),z) for r,z,w in((r0,z0,t),(r0,z0,u),(r1,z1,u),(r1,z1,t))]
                if r1<1e-6: q=q[:3]
                elif r0<1e-6: q=[q[0],q[2],q[3]]
                s.cara(q,m)
    def tubo(s,P,D,g,m,puntas=True):                             # tubo por una linea de puntos; D: diametro o uno por punto
        P=[V(p) for p in P]; D=D if isinstance(D,(list,tuple)) else [D]*len(P); T=[(b-a).normalized() for a,b in zip(P,P[1:])]
        dirs=[T[0]]+[(a+b).normalized() for a,b in zip(T,T[1:])]+[T[-1]]; x=T[0].orthogonal().normalized(); R=[]
        for i,(p,t) in enumerate(zip(P,dirs)):
            x=(x-t*x.dot(t)).normalized(); y=t.cross(x); k=1 if i in(0,len(P)-1) else 1/max(.5,t.dot(T[i])); R.append([p+(x*math.cos(w)+y*math.sin(w))*D[i]/2*k for w in(2*math.pi*j/g for j in range(g))])
        for A,B in zip(R,R[1:]):
            for j in range(g): k=(j+1)%g; s.cara([A[j],A[k],B[k],B[j]],m)
        if puntas: s.cara(R[0][::-1],m); s.cara(R[-1],m)
    def brida(s,p,t,D,m,e=.05,g=8): p,t=V(p),V(t).normalized(); s.tubo([p-t*e/2,p+t*e/2],D,g,m)
    def objeto(s,nombre):
        me=bpy.data.meshes.new(nombre); me.from_pydata(s.v,[],s.f); M=sorted(set(s.m)); [me.materials.append(bpy.data.materials.get(x) or bpy.data.materials.new(x)) for x in M]
        for p,x in zip(me.polygons,s.m): p.material_index=M.index(x)
        b=bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5); bmesh.ops.triangulate(b,faces=b.faces)
        for f in b.faces: f.smooth=True
        for e in b.edges: e.smooth=len(e.link_faces)==2 and e.calc_face_angle(9)<math.radians(38)
        b.to_mesh(me); b.free(); return bpy.data.objects.new(nombre,me)
HOR,BLA,GRI,ROJ='JP_Hormigon','JP_Blanco','JP_Gris','JP_Rojo'
SUELO=.1                                    # suelo del recinto sobre el terreno
def bomba(s,x,y,z):                          # bomba vertical de deposito: motor arriba, descarga hacia +X
    s.caja(x-.4,x+.4,y-.4,y+.4,z,z+.12,HOR); z+=.12
    s.torno((x,y),[(.3,z),(.3,z+.05),(.17,z+.05),(.17,z+.5),(.27,z+.5),(.27,z+.56),(.23,z+.56),(.23,z+1.12),(.25,z+1.14),(.25,z+1.2),(.16,z+1.33),(0,z+1.37)],10,BLA)
    s.caja(x-.36,x-.2,y-.09,y+.09,z+.7,z+.95,BLA,base=True); return z+.3
def filtro(s,x,y,z):                         # filtro separador vertical: cuerpo, tapa atornillada y patas
    for i in range(3):
        t=2*math.pi*(i/3+.25); px,py=x+.36*math.cos(t),y+.36*math.sin(t); s.caja(px-.16,px+.16,py-.16,py+.16,z,z+.08,HOR); s.tubo([(px,py,z+.08),(px,py,z+.62)],.09,6,GRI,puntas=False)
    s.torno((x,y),[(0,z+.33),(.25,z+.36),(.42,z+.48),(.45,z+.6),(.45,z+1.42),(.53,z+1.42),(.53,z+1.52),(.45,z+1.52),(.42,z+1.58),(.25,z+1.66),(0,z+1.69)],14,BLA)
def valvula(s,p,t,D):                        # valvula de compuerta con volante, sobre el tubo
    p,t=V(p),V(t); [s.brida(p+t*k*.13,t,D+.12,GRI) for k in(-1,1)]; s.tubo([p-t*.12,p+t*.12],D+.05,8,GRI); s.tubo([p,p+V((0,0,.34))],.09,6,GRI,puntas=False); s.tubo([p+V((0,0,.34)),p+V((0,0,.37))],.24,10,ROJ)
def tumbado(s):                              # fila de la plataforma del puesto 2: deposito tumbado, tubos bajos y dos tomas (foto e imagen aerea)
    y,x0,x1,r=-1.6,.1,4.0,.47; z=SUELO+.12+r; P=[(x0,0),(x0+.05,.6),(x0+.2,.9),(x0+.38,1),(x1-.38,1),(x1-.2,.9),(x1-.05,.6),(x1,0)]
    s.tubo([(x,y,z) for x,_ in P],[max(.02,2*r*k) for _,k in P],16,BLA,puntas=False)
    for x in(x0+.9,x1-.9): s.caja(x-.12,x+.12,y-.36,y+.36,SUELO,z-r*.6,HOR)
    Z=SUELO+.62; s.tubo([(-3.3,y+.55,Z),(-.7,y+.55,Z),(-.7,y-.6,Z),(-3.3,y-.6,Z),(-3.3,y+.5,Z)],.14,8,BLA)
    for a in(-3.3,-.7):
        for b in(.55,-.6): s.tubo([(a,y+b,SUELO),(a,y+b,Z)],.1,6,BLA,puntas=False)
    s.tubo([(-.7,y,Z),(x0+.1,y,Z)],.14,8,BLA); valvula(s,(-2,y-.6,Z),(1,0,0),.14); bomba(s,-4.4,y,SUELO)
    s.tubo([(-.8,y-.6,Z),(-.8,-d.FONDO/2-.12,Z+.12),(-.8,-d.FONDO/2-.22,Z+.02),(-.8,-d.FONDO/2-.22,HUNDE)],.12,8,BLA)       # el que salta el murete
    for a,h in((5.3,1.42),(5.75,1.1)): s.tubo([(a,-2.4,SUELO),(a,-2.4,h-.28),(a,-2.4,h-.27),(a,-2.4,h)],[.11,.11,.2,.2],8,BLA)
def equipos(n):
    s=Malla(); X,Y=d.LARGO[n]/2,d.FONDO/2; m=d.MURO
    s.cara([(-X+m,-Y+m,SUELO),(X-m,-Y+m,SUELO),(X-m,Y-m,SUELO),(-X+m,Y-m,SUELO)],HOR)
    for x0,x1,y0,y1 in((-X,X,-Y,-Y+m),(-X,X,Y-m,Y),(-X,-X+m,-Y+m,Y-m),(X-m,X,-Y+m,Y-m)): s.caja(x0,x1,y0,y1,HUNDE,d.ALTO,HOR,arriba=BLA)
    xi=-X+d.BOMBA0; xf=xi+d.PASO*(n-1)+d.FILTRO; zc=SUELO+.32
    s.tubo([(xi+.6,0,zc),(xf+.35,0,zc)],.22,10,GRI)              # colector entre las dos filas
    for x in(xi+.6,xf+.35): s.brida((x,0,zc),(1,0,0),.34,GRI)
    for i in range(n+1): x=xi+1.1+d.PASO*i-(.7 if i==n else 0); s.caja(x-.12,x+.12,-.16,.16,SUELO,zc-.1,HOR) if x<xf+.3 else None
    for i in range(n):
        for y in (d.FILAS if n==4 else d.FILAS[:1]):
            xb=xi+d.PASO*i; k=-1 if y>0 else 1; z=bomba(s,xb,y,SUELO); xf_=xb+d.FILTRO; filtro(s,xf_,y,SUELO)
            z2=SUELO+.62; s.tubo([(xb+.15,y,z),(xb+.35,y,z),(xb+.45,y,z),(xf_-.44,y,z)],.17,8,GRI,puntas=False); valvula(s,(xb+.95,y,z),(1,0,0),.17); s.brida((xb+.3,y,z),(1,0,0),.29,GRI)
            s.tubo([(xf_,y+k*.4,z2),(xf_,y+k*.72,z2),(xf_,y+k*.82,z2-.06),(xf_,y+k*.86,z2-.16),(xf_,y+k*.86,zc+.1),(xf_,y+k*.96,zc),(xf_,k*.05*-1,zc)],.17,8,GRI,puntas=False); s.brida((xf_,y+k*.56,z2),(0,1,0),.29,GRI)
    if n==3: tumbado(s)
    return s
def losa():
    s=Malla(); X,Y,c=d.LOSA[0]/2,d.LOSA[1]/2,d.LOSA[2]; s.prisma([(-X+c,-Y),(X,-Y),(X,Y),(-X+c,Y),(-X,Y-c),(-X,-Y+c)],HUNDE,.12,HOR)
    for i in range(4):                                           # restos: bancadas de las bombas, con la boca tapada
        for y in d.FILAS: x=-X+d.BOMBA0+.3+d.PASO*i; s.caja(x-.4,x+.4,y-.4,y+.4,.12,.22,HOR); s.torno((x,y),[(.22,.22),(.22,.27),(0,.27)],14,GRI)
    return s
def tapa(m):
    s=Malla(); r=d.TAPA_D/2; h=d.TAPA_H; s.torno((0,0),[(r+.3,HUNDE),(r+.3,.06),(r-.08,.08),(r-.08,h-.12),(r,h-.12),(r,h-.05),(r-.05,h-.02),(0,h+.06)],28,m)
    for f in range(28*2): s.m[f]=HOR
    s.caja(-.09,.09,-.02,.02,h,h+.12,m); return s
def poste():
    s=Malla(); s.torno((0,0),[(.2,HUNDE),(.2,.08),(0,.08)],12,HOR); s.torno((0,0),[(d.POSTE_D/2,.08),(d.POSTE_D/2,d.POSTE_H-.06),(d.POSTE_D/2+.03,d.POSTE_H-.06),(d.POSTE_D/2+.03,d.POSTE_H-.01),(0,d.POSTE_H)],12,BLA); return s
def cuello():                                # sube, gira 180 grados hacia -Y y acaba en una boca acampanada
    s=Malla(); r=d.CUELLO_V/2; z=d.CUELLO_H-r-.055; s.torno((0,0),[(.2,HUNDE),(.2,.08),(0,.08)],12,HOR)
    P=[(0,0,.08),(0,0,z)]+[(0,-r+r*math.cos(t),z+r*math.sin(t)) for t in(math.pi*i/8 for i in range(1,8))]+[(0,-2*r,z),(0,-2*r,z-.12),(0,-2*r,z-.32),(0,-2*r,z-.36)]
    s.tubo(P,[.11]*(len(P)-2)+[.27,.27],14,BLA); return s
MODELOS={'Equipos_4':lambda:equipos(4),'Equipos_3':lambda:equipos(3),'Losa':losa,'Tapa_Blanca':lambda:tapa(BLA),'Tapa_Gris':lambda:tapa(HOR),'Poste':poste,'Cuello':cuello}
