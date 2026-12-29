"""TACAN TJZ de Torrejon. blender -b --python modelo.py -> LETO_TACAN_LOD00..03 y COL_. Medidas de la foto del autor (+-5 %).
X = hacia la 22 (43.38), -Y = frente, hacia la pista (133.38). Origen = pie de la antena (coordenada de ENAIRE), a ras de suelo."""
import bpy, bmesh, math, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector as V, Matrix
from mathutils.geometry import tessellate_polygon
import atlas
D=.15; B=-.5                                               # D: lo que tapa la pista en la foto (estimado); B: hundido en el suelo
X0,X1,Y0,Y1=-10.4,-5.1,-2.7,2.5; EA,ET=2.29+D,2.83+D       # caseta: planta y altura del muro delante y detras
rad=math.radians
class Malla:
    def __init__(s,lod): s.l=lod; s.v=[]; s.f=[]; s.uv=[]; s.m=[]; s.k=0
    def cara(s,pts,uvs,m,ab=None):
        i=len(s.v); s.v+= [tuple(p) for p in pts]; s.f.append(tuple(range(i,i+len(pts)))); s.uv.append(uvs); s.m.append(m)
    def quad(s,p,n,u0=0,v0=0,u1=None,v1=None,m=None):      # p: abajo izq, abajo der, arriba der, arriba izq, vistos desde fuera
        h,w,a=atlas.P[n][:3]; u1=w if u1 is None else u1; v1=a if v1 is None else v1
        s.cara(p,[atlas.uv(n,*q) for q in((u0,v0),(u1,v0),(u1,v1),(u0,v1))],m or 'LETO_TACAN_'+h)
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
            a,b,c=[F[i] for i in t]; t=t if (b-a).cross(c-a).dot(nor)>0 else t[::-1]; s.cara([F[i] for i in t],[atlas.uv(n,*U[i]) for i in t],'LETO_TACAN_'+atlas.P[n][0])
    def tubo(s,a,b,d,n,lados=10,tapas=False):
        a,b=V(a),V(b); L=(b-a).length; w,h=atlas.P[n][1:3]; g=[lados,max(5,lados//2),3,3][s.l]; e=(b-a)/L; x=e.orthogonal().normalized(); y=e.cross(x); s.k+=1; l=min(L,w); u=(s.k*.377%1)*(w-l); c=min(h,math.pi*d); v=(s.k*.619%1)*(h-c)
        R=[(x*math.cos(t)+y*math.sin(t))*d/2 for t in (2*math.pi*i/g for i in range(g+1))]
        for i in range(g): s.quad([a+R[i+1],a+R[i],b+R[i],b+R[i+1]][::-1] if False else [a+R[i],a+R[i+1],b+R[i+1],b+R[i]],n,u,v,u+l,v+c) if False else s.cara([a+R[i],a+R[i+1],b+R[i+1],b+R[i]],[atlas.uv(n,*q) for q in((u,v+c*i/g),(u,v+c*(i+1)/g),(u+l,v+c*(i+1)/g),(u+l,v+c*i/g))],'LETO_TACAN_Equipo')
        if tapas and s.l<2:
            for p,k in((a,-1),(b,1)): q=[p+R[i] for i in range(g)]; q=q if k>0 else q[::-1]; s.cara(q,[atlas.uv(n,.1+(r-p).dot(x),.1+(r-p).dot(y)) for r in q],'LETO_TACAN_Equipo')
    def torno(s,c,perfil,g,n,m=None):                      # superficie de giro: perfil [(r,z)], con zona propia desenrollada
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w,a=atlas.P[n][1:3] if m is None else (1,1); A=[0]; [A.append(A[-1]+math.dist(p,q)) for p,q in zip(perfil,perfil[1:])]
        for (r0,z0),(r1,z1),c0,c1 in zip(perfil,perfil[1:],A,A[1:]):
            for i in range(g):
                P=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for r,z,t in((r0,z0,2*math.pi*i/g),(r0,z0,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*(i+1)/g),(r1,z1,2*math.pi*i/g))]
                q=[(w*i/g,a*c0/A[-1]),(w*(i+1)/g,a*c0/A[-1]),(w*(i+1)/g,a*c1/A[-1]),(w*i/g,a*c1/A[-1])]
                if r1<1e-6: P,q=P[:3],q[:3]
                s.cara(P,[atlas.uv(n,*k) for k in q] if m is None else [(k[0],k[1]) for k in q],m or 'LETO_TACAN_'+atlas.P[n][0])
    def disco(s,c,r,z,n,g,arriba=True,r0=0,z0=None):       # disco o cono visto desde arriba, zona plana
        g=max(6,int(g*[1,.6,.36,.2][s.l])); w=atlas.P[n][1]; k=w/2-.01; T=[2*math.pi*i/g for i in range(g)]; e=[V((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z)) for t in T]; q=[atlas.uv(n,w/2+min(r,k)*math.cos(t),w/2+min(r,k)*math.sin(t)) for t in T]; M='LETO_TACAN_'+atlas.P[n][0]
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

def caseta(s):
    L=s.l
    # muros: SE con ventana, NO con puerta (inventada)
    vx0,vx1,vz0,vz1=X0+2.27,X0+3.03,1.47+D,2.12+D; px0,px1,pz=-8.9,-7.95,2.12; f=.2
    rec=lambda x0,x1,z0,z1,y,inv: ([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[((x1-x if inv else x-X0),q-B-.5+.0) for x,q in((x0,z0),(x1,z0),(x1,z1),(x0,z1))])
    v=lambda h:max(0,h)
    s.poli([(X0,Y0,B),(X1,Y0,B),(X1,Y0,EA),(X0,Y0,EA)],[(0,0),(5.3,0),(5.3,EA),(0,EA)],'m_se',[([(vx0,Y0,vz0),(vx1,Y0,vz0),(vx1,Y0,vz1),(vx0,Y0,vz1)],[(vx0-X0,vz0),(vx1-X0,vz0),(vx1-X0,vz1),(vx0-X0,vz1)])] if L<2 else [])
    s.poli([(X1,Y1,B),(X0,Y1,B),(X0,Y1,ET),(X1,Y1,ET)],[(0,0),(5.3,0),(5.3,ET),(0,ET)],'m_no',[([(px0,Y1,.08),(px1,Y1,.08),(px1,Y1,pz),(px0,Y1,pz)],[(X1-px0,.08),(X1-px1,.08),(X1-px1,pz),(X1-px0,pz)])] if L<2 else [])
    s.poli([(X0,Y1,B),(X0,Y0,B),(X0,Y0,EA),(X0,Y1,ET)],[(0,0),(5.2,0),(5.2,EA),(0,ET)],'m_so'); s.poli([(X1,Y0,B),(X1,Y1,B),(X1,Y1,ET),(X1,Y0,EA)],[(0,0),(5.2,0),(5.2,ET),(0,EA)],'m_ne')
    if L<2:                                                # huecos: ventana con reja, puerta metida 8 cm
        y=Y0+f; s.tira([(vx0,y,vz0),(vx1,y,vz0),(vx1,y,vz1),(vx0,y,vz1)],'t_negro')
        s.tira([(vx0,Y0,vz0),(vx0,y,vz0),(vx0,y,vz1),(vx0,Y0,vz1)][::1],'t_rojo'); s.tira([(vx1,y,vz0),(vx1,Y0,vz0),(vx1,Y0,vz1),(vx1,y,vz1)],'t_rojo'); s.tira([(vx0,Y0,vz0),(vx1,Y0,vz0),(vx1,y,vz0),(vx0,y,vz0)],'t_blanco'); s.tira([(vx0,y,vz1),(vx1,y,vz1),(vx1,Y0,vz1),(vx0,Y0,vz1)],'t_rojo')
        if L==0:
            for i in range(1,7): x=vx0+(vx1-vx0)*i/7; s.tubo((x,Y0+.06,vz0),(x,Y0+.06,vz1),.016,'t_negro',6)
            for q in(vz0+.18,vz1-.18): s.caja(vx0,vx1,Y0+.052,Y0+.068,q-.012,q+.012,'t_negro')
            s.caja(vx0-.04,vx1+.04,Y0-.05,Y0+.02,vz0-.05,vz0,'t_blanco')
        y=Y1-.08; s.quad([(px1,y,.08),(px0,y,.08),(px0,y,pz),(px1,y,pz)],'puerta'); s.tira([(px1,Y1,.08),(px1,y,.08),(px1,y,pz),(px1,Y1,pz)],'t_gris'); s.tira([(px0,y,.08),(px0,Y1,.08),(px0,Y1,pz),(px0,y,pz)],'t_gris'); s.tira([(px0,y,pz),(px0,Y1,pz),(px1,Y1,pz),(px1,y,pz)],'t_gris')
        if L==0:
            q=px0+.1; s.caja(q-.02,q+.02,y,y+.012,.98,1.16,'t_galva'); s.tubo((q,y+.01,1.1),(q,y+.055,1.1),.018,'t_galva',8,True); s.tubo((q-.005,y+.055,1.1),(q+.115,y+.055,1.1),.018,'t_galva',8,True)
            for h in(.35,1.1,1.85): s.tubo((px1-.005,Y1-.065,h-.05),(px1-.005,Y1-.065,h+.05),.022,'t_galva',8,True)
    else: s.quad([(px1,Y1+.01,.08),(px0,Y1+.01,.08),(px0,Y1+.01,pz),(px1,Y1+.01,pz)],'puerta')
    if L<2:                                                # placa como la del VOR y aviso electrico, junto a la puerta
        a,b,h=-7.72,-7.0,1.42; s.caja(a,b,Y1,Y1+.012,h,h+.48,'t_galva',N=None,S=None); s.quad([(b,Y1+.012,h),(a,Y1+.012,h),(a,Y1+.012,h+.48),(b,Y1+.012,h+.48)],'placa')
        y=Y1-.08+.004; s.quad([(-8.34,y,1.45),(-8.51,y,1.45),(-8.51,y,1.6),(-8.34,y,1.6)],'rayo'); s.quad([(-8.34,y,1.25),(-8.51,y,1.25),(-8.51,y,1.4),(-8.34,y,1.4)],'radio')
        if L==0:
            for x in(a+.03,b-.03):
                for q in(h+.03,h+.45): s.tubo((x,Y1+.011,q),(x,Y1+.017,q),.014,'t_galva',6,True)
    if L<3: # visera sobre la puerta (inventada)
        s.caja(px0-.12,px1+.12,Y1,Y1+.42,pz+.1,pz+.15,'t_gris')
    # tejado: alero .3, 26 cm de canto
    o=.3; pte=(ET-EA)/(Y1-Y0); za=lambda y:EA-.05+(y-Y0)*pte; a,b,c,d=X0-o,X1+o,Y0-o,Y1+o; g=.26; zc,zd=za(c),za(d)
    s.quad([(a,c,zc+g),(b,c,zc+g),(b,d,zd+g),(a,d,zd+g)],'techo'); s.tira([(a,d,zd),(b,d,zd),(b,c,zc),(a,c,zc)],'t_blanco')
    s.quad([(a,c,zc),(b,c,zc),(b,c,zc+g),(a,c,zc+g)],'f_se'); s.quad([(b,d,zd),(a,d,zd),(a,d,zd+g),(b,d,zd+g)],'f_no'); s.quad([(a,d,zd),(a,c,zc),(a,c,zc+g),(a,d,zd+g)],'f_so'); s.quad([(b,c,zc),(b,d,zd),(b,d,zd+g),(b,c,zc+g)],'f_ne')
    if L==0:
        for i in(.25,.5,.75):
            for x,y in((a+i*(b-a),c+.3),(a+i*(b-a),d-.3),(a+.3,c+i*(d-c)),(b-.3,c+i*(d-c))): h=za(y)+g; s.torno((x,y),[(.06,h-.02),(.05,h+.04),(0,h+.055)],10,'t_negro')
        for q,n in(((a,c),0),((b,c),0)): pass
    if L<3:
        for x,y in((a+.38,c+.22),(b-.38,c+.22),(a+.38,d-.25),(b-.38,d-.25)):
            h=za(y)+g; s.torno((x,y),[(.165,h-.03),(.165,h+.085),(.15,h+.1),(0,h+.1)] if L<2 else [(.165,h-.03),(.165,h+.1),(0,h+.1)],20,'t_blanco'); s.tubo((x,y,h+.1),(x,y,h+.62),.018,'t_galva',6)
    # canalon y bajante
    y=c-.055; h=zc+.16
    if L<2:
        for p,q in(((a-.02,c-.11),(a-.02,c)),): pass
        s.caja(a-.03,b+.12,c-.11,c,h-.09,h-.08,'t_blanco'); s.caja(a-.03,b+.12,c-.115,c-.105,h-.09,h,'t_blanco'); s.caja(a-.035,a-.025,c-.11,c,h-.09,h,'t_blanco'); s.caja(b+.115,b+.125,c-.11,c,h-.09,h,'t_blanco')
    else: s.caja(a-.03,b+.12,c-.115,c,h-.09,h,'t_blanco')
    if L<3:
        x=X0+.17; R=[(x+.18,c-.055,h-.08),(x+.18,c-.055,h-.2),(x,Y0-.07,h-.5),(x,Y0-.07,.12)]
        for p,q in zip(R,R[1:]): s.tubo(p,q,.085,'t_blanco',14)
        if L==0:
            for p in R[1:3]: s.torno(p[:2],[(.03,p[2]-.045),(.046,p[2]-.03),(.046,p[2]+.03),(.03,p[2]+.045)],14,'t_blanco')
            for q in(.5,1.4): s.caja(x-.055,x+.055,Y0-.12,Y0,q-.015,q+.015,'t_galva')
    # caja con rejillas bajo la ventana y su visera inclinada
    a,b,c=X0+1.71,X0+3.41,Y0-.5; h,t=1.02+D,1.45+D
    s.quad([(a,c,h-1.2),(b,c,h-1.2),(b,c,h),(a,c,h)],'caja_f'); s.quad([(a,Y0,B),(a,c,B),(a,c,h),(a,Y0,h)],'caja_l',v1=1.6); s.quad([(b,c,B),(b,Y0,B),(b,Y0,h),(b,c,h)],'caja_l',v1=1.6)
    e=.07 if L<2 else 0; s.quad([(a-e,c-e,h),(b+e,c-e,h),(b+e,Y0,t),(a-e,Y0,t)],'visera')
    if e:
        k=.05; s.tira([(a-e,c-e,h-k),(b+e,c-e,h-k),(b+e,c-e,h),(a-e,c-e,h)],'t_rojo'); s.tira([(a-e,c-e,h-k),(a-e,Y0,h-k),(b+e,Y0,h-k),(b+e,c-e,h-k)],'t_rojo')
    for x,k in((a-e,1),(b+e,-1)):
        q=[(x,Y0,h-(.05 if e else 0)),(x,c-e,h-(.05 if e else 0)),(x,c-e,h),(x,Y0,t)]; s.tira(q if k>0 else [q[1],q[0],q[3],q[2]],'t_rojo')
    # armario electrico sobre dos tubos
    a,b,c=X0+.88,X0+1.5,Y0-.3; s.caja(a,b,c,c+.25,.48+D,1.29+D,'t_gris',S='armario_f',E='armario_l',O='armario_l')
    if L<3:
        for x in(a+.24,a+.38): s.tubo((x,c+.12,-.2),(x,c+.12,.5+D),.06,'t_gris',10)
        if L<2: s.caja(a-.02,b+.02,c-.03,c+.27,1.29+D,1.31+D,'t_gris'); [s.caja(a+.05,b-.05,c+.25,Y0,q,q+.04,'t_galva') for q in(.75,1.3)]
    # cajon blanco del lado SO, tuberias
    s.caja(X0-.67,X0,Y1-1.46,Y1-.76,B+.35,1.65+D,'t_blanco',O='cajon_f',S='cajon_l',N='cajon_l',T='cajon_t',E=None,B=None)
    if L==0: s.caja(X0-.7,X0,Y1-1.49,Y1-.73,1.65+D,1.68+D,'t_blanco')
    if L<2:
        for y0 in(1.02-.14,1.02-.24): s.tubo((X0-.04,y0,1.5),(X0-.04,y0,za(y0)),.04,'t_blanco',10)
        s.tubo((X0-.04,.6,1.5),(X0-.04,.9,1.5),.04,'t_blanco',8); s.tubo((X1-.73,Y0-.04,.1),(X1-.73,Y0-.04,1.0),.05,'t_blanco',10)
    # balizas rojas: SO en un mastil con antena, NE pegada al muro
    for x,y,b0 in((X0-.36,2.16,1.2),(X1+.36,.55,-.2)):
        s.tubo((x,y,b0),(x,y,3.5),.055 if L<3 else .08,'t_rojo',12)
        if L<2: [s.caja(min(x,X0 if x<X0 else X1),max(x,X0 if x<X0 else X1),y-.02,y+.02,q-.02,q+.02,'t_rojo') for q in(1.5,2.4)]
        s.torno((x,y),[(.05,3.5),(.068,3.52),(.068,3.6),(.05,3.61)],16,'t_ambar') if L<2 else None
        s.torno((x,y),[(.052,3.6),(.058,3.68),(.05,3.75),(.028,3.785),(0,3.795)] if L<2 else [(.06,3.5),(.055,3.75),(0,3.79)],16,'t_rojo','LETO_TACAN_Baliza_LED')
    if L<3:
        x,y=X0-.3,2.02; s.tubo((x,y,1.5),(x,y,4.0),.04,'t_rojo',8); s.tubo((x,y,4.0),(x,y,4.8),.03,'t_blanco',8,True)
        if L<2: s.tubo((x,y,4.25),(x-.38,y+.05,3.95),.02,'t_blanco',6,True); s.tubo((x-.38,y+.05,3.72),(x-.38,y+.05,4.12),.012,'t_galva',6)
    # acera
    if L<3:
        w=.5; h=.06
        for p,q in((((X0-w,Y0-w-.2),(X1+w,Y0)),0),(((X0-w,Y1),(X1+w,Y1+w)),0),(((X0-w-.4,Y0-w-.2),(X0-w,Y1+w)),1),(((X0-w,Y0),(X0,Y1)),1),(((X1,Y0),(X1+w,Y1)),1)):
            (x0,y0),(x1,y1)=p; r=[(x0,y0,h),(x1,y0,h),(x1,y1,h),(x0,y1,h)]; s.quad(r if not q else r[1:]+r[:1],'acera',v1=min(.6,(x1-x0) if q else (y1-y0)),u1=(y1-y0) if q else (x1-x0))
        a,b,c,d=X0-w-.4,X1+w,Y0-w-.2,Y1+w; k=-.35
        for p,q in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))): s.quad([(*p,k),(*q,k),(*q,h),(*p,h)],'acera',v1=.41)

def torre(s):
    L=s.l; zb=1.44+D; q=.85
    s.caja(-q,q,-q,q,B,zb,S='b_se',O='b_so',E='b_ne',N='b_no',T='b_top',B=None)
    if L<2: s.caja(-q-.09,-q,-.12,.08,.85,1.12,'t_gris',E=None); s.tubo((-q-.03,-.02,-.2),(-q-.03,-.02,.86),.035,'t_galva',8)
    T=cuad(.82,41); z1,z2,z3=2.55+D,3.86+D,5.17+D
    if L<3:
        for p in T:
            for a,b,n in((zb,z1,'t_rojo'),(z1,z2,'t_blanco'),(z2,z3,'t_rojo')): s.tubo(z(p,a),z(p,b),.08,n,14)
            if L==0:
                M=Matrix.Translation(z(p,zb))@Matrix.Rotation(rad(41),4,'Z'); s.caja(-.09,.09,-.09,.09,0,.018,'t_rojo',M,B=None)
                for u in(-.065,.065):
                    for v in(-.065,.065): c=M@V((u,v,.018)); s.tubo(c,c+V((0,0,.022)),.022,'t_galva',6,True)
        for i in range(4):
            a,b=T[i],T[(i+1)%4]
            for h0,h1,n in((zb+.08,z1-.06,'t_rojo'),(z2+.1,z3-.08,'t_rojo')):
                s.tubo(z(a,h0),z(b,h1),.042,n,8); s.tubo(z(b,h0),z(a,h1),.042,n,8) if L<2 else None
            for h,n in((z1,'t_blanco'),(z2-.12,'t_blanco'),(z3-.05,'t_rojo')): s.tubo(z(a,h),z(b,h),.045,n,8)
        s.tubo((.07,.1,zb),(.07,.1,z3),.05,'t_negro',8); s.tubo((.0,.14,zb),(.0,.14,z3),.035,'t_negro',8) if L<2 else None
    else:
        for p in T: s.tubo(z(p,zb),z(p,z3),.13,'t_rojo')      # de lejos bastan las cuatro patas, algo mas gruesas
    # plataforma, girada 26 grados respecto a la base
    G=26.3; l=2.61; P=cuad(l,G); zp=4.0+D; zf=3.76+D; inv=lambda p:giro(p,-G)
    esc=[(.08,-1.12),(.49,-1.12),(.49,-.76),(.08,-.76)]    # hueco de la escalera
    for up in(1,0):
        pts=[z(p,z2+(.03 if up else 0)) for p in P]; U=lambda p:(inv((p[0],p[1],0))[0]+1.33,inv((p[0],p[1],0))[1]+1.33); h=[([z(p,pts[0][2]) for p in esc],[U(p) for p in esc])] if L<2 else []
        s.poli(pts if up else pts[::-1],[U(p) for p in(pts if up else pts[::-1])],'piso',h)
    for i in range(4):
        a,b=P[i],P[(i+1)%4]; n=(b-a).normalized(); f=V((n.y,-n.x,0))*.03; s.quad([z(a+f,zf),z(b+f,zf),z(b+f,zp),z(a+f,zp)],'zocalo'); s.quad([z(b,zf),z(a,zf),z(a,zp),z(b,zp)],'zocalo')
        s.tira([z(a+f,zp),z(b+f,zp),z(b,zp),z(a,zp)],'t_rojo'); s.tira([z(a,zf),z(b,zf),z(b+f,zf),z(a+f,zf)],'t_rojo')
        g=V((n.y,-n.x,0))*.05
        for h in(4.54+D,5.06+D): s.tubo(z(a+g*.6,h),z(b+g*.6,h),.045,'t_rojo',10)
        for t,m in((.02,1),(.5,1),(.98,1)) if L<2 else ((0,1),(.5,1)):
            p=a.lerp(b,t)+g; M=Matrix.Translation(z(p,0))@Matrix.Rotation(math.atan2(n.y,n.x),4,'Z')
            s.caja(-.025,.025,-.02,.02,zf-.05,5.08+D,'t_rojo',M) if L<3 else s.tubo(z(p,zf),z(p,5.08+D),.05,'t_rojo')
            if L==0:
                for h in(zf+.06,zp-.05): c=M@V((0,-.02,h)); s.tubo(c,c-V((g.x,g.y,0)).normalized()*-.012,.022,'t_galva',6,True)
    if L<3:
        for p in T:                                        # de cada pata salen tres tirantes: a la esquina y a los dos lados
            i=min(range(4),key=lambda k:(P[k].normalized()-p.normalized()).length); c=P[i]; o=z(p*1.04,z1+.02)
            for t in(c*.95,(c.lerp(P[(i+1)%4],.36))*.97,(c.lerp(P[i-1],.36))*.97): s.tubo(o,z(t,zf+.03),.05,'t_blanco',10)
            if L==0: s.torno((p.x,p.y),[(.04,z1-.09),(.07,z1-.07),(.07,z1+.09),(.04,z1+.11)],14,'t_blanco')
    # escalera hasta la plataforma
    x0,x1,y=.12,.45,-.95
    if L<3:
        for x in(x0,x1): s.tubo((x,y,-.2),(x,y,4.95+D),.04,'t_blanco',8,True)
        if L<2: [s.tubo((x0,y,.15+i*.28),(x1,y,.15+i*.28),.024,'t_blanco',6) for i in range(17)]
        if L==0: [s.caja(x-.015,x+.015,y,-.85,h-.02,h+.02,'t_blanco') for x in(x0,x1) for h in(.5,1.3)]
        a=P[0]; b=P[1]                                      # varillas de las esquinas
        i=min(range(4),key=lambda k:P[k].x*.776-P[k].y*.631); j=max(range(4),key=lambda k:P[k].x*.776-P[k].y*.631)
        p=P[i]*1.03; s.tubo(z(p,zf),z(p,5.32+D),.03,'t_rojo',6); s.caja(p.x-.05,p.x+.05,p.y-.05,p.y+.05,5.3+D,5.46+D,'t_rojo'); p=P[j]*1.0; s.tubo(z(p,5.0+D),z(p,5.3+D),.035,'t_rojo',6); s.tubo(z(p,5.3+D),z(p,5.52+D),.035,'t_blanco',6,True)
    # antena
    h=5.17+D; s.disco((0,0),.77,h+.05,'brida',40); s.disco((0,0),.77,h,'brida',40,False); s.torno((0,0),[(.77,h),(.77,h+.05)],40,'t_rojo')
    if L==0:
        for i in range(8): M=Matrix.Rotation(rad(45*i),4,'Z'); s.caja(.45,.74,-.008,.008,h-.09,h,'t_rojo',M); c=M@V((.66,0,h+.05)); s.tubo(c,c+V((0,0,.03)),.035,'t_galva',6,True)
    a=h+.05
    if L==0:
        s.torno((0,0),[(.565,a),(.565,a+.03),(.54,a+.03)],48,'t_blanco'); s.torno((0,0),[(.505,a+.15),(.52,a+.15),(.505,a+.19),(.475,a+.19)],48,'t_blanco'); s.disco((0,0),.52,a+.15,'brida',48,False); s.torno((0,0),[(.3,a),(.3,a+.15)],24,'t_negro')
        for i in range(16): M=Matrix.Rotation(rad(22.5*i),4,'Z'); s.caja(.485,.51,-.034,.034,a+.02,a+.16,'t_blanco',M)
    else: s.torno((0,0),[(.55,a),(.5,a+.19),(.475,a+.19)],48,'aro')
    a+=.19; s.torno((0,0),[(.475,a),(.475,a+.71)],56,'faldon'); a+=.71; s.torno((0,0),[(.475,a),(.5,a)],56,'t_blanco') if L<2 else None
    s.torno((0,0),[(.5,a),(.5,a+2.45)],56,'radomo'); a+=2.45
    s.disco((0,0),.5,a,'cono',56,r0=.15,z0=a+.25); a+=.25
    s.torno((0,0),[(.15,a),(.125,a+.03),(.125,a+.1),(.15,a+.1),(.15,a+.135),(.03,a+.16),(0,a+.16)] if L<2 else [(.15,a),(.14,a+.14),(0,a+.15)],24,'t_blanco')
    if L<3: s.tubo((0,0,a+.14),(0,0,a+.69),.028 if L<2 else .035,'t_galva',8,True)

def colision():
    s=Malla(3); s.caja(X0,X1,Y0-.5,Y1,B,2.9); s.caja(-.85,.85,-.95,.85,B,1.6); s.caja(-.45,.45,-.45,.45,1.6,3.9); s.caja(-1.6,1.6,-1.6,1.6,3.9,5.2); s.caja(-.5,.5,-.5,.5,5.2,9.2)
    s.m=['LETO_TACAN_Colision']*len(s.m); return s.objeto('COL_LETO_TACAN')
def todo():
    r=[]
    for l in range(4): s=Malla(l); caseta(s); torre(s); o=s.objeto(f'LETO_TACAN_LOD{l:02d}'); r.append(o); print(o.name,len(o.data.polygons))
    r.append(colision()); return r
