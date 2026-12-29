"""Construye el .blend, hornea la oclusion del nivel 0, dibuja las texturas y las enlaza. python hornea.py SALIDA"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,atlas,modelo
from scipy.ndimage import gaussian_filter as gf, zoom
out=os.path.abspath(sys.argv[1]); os.makedirs(out,exist_ok=True); t=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; L=modelo.todo(); K=1024; Z=[o for o in L if o.name.endswith('LOD00')]
sc.render.engine='CYCLES'; sc.cycles.samples=40; w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=1.6
me=bpy.data.meshes.new('s'); me.from_pydata([(-30,-30,0),(30,-30,0),(30,30,0),(-30,30,0)],[],[(0,1,2,3)]); su=bpy.data.objects.new('s',me); sc.collection.objects.link(su)
for o in L: o.hide_render=o not in Z
for i,o in enumerate(Z): o.location.x=60*i
su.scale=(20,20,1)
im={h:bpy.data.images.new('ao'+h,K,K,float_buffer=True,is_data=True) for h in('Equipo','Casetas','Baliza_LED')}
MS={m for o in Z for m in o.data.materials}
for m in MS:
    m.use_nodes=True; n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im[next(k for k in im if m.name.endswith(k))]; m.node_tree.nodes.active=n
bpy.context.view_layer.objects.active=Z[0]; [o.select_set(o in Z) for o in L]; bpy.ops.object.bake(type='AO',margin=3); ao={}
for h in('Equipo','Casetas'): a=np.array(im[h].pixels[:],'f4').reshape(K,K,4)[::-1,:,0]; ao[h]=zoom(gf(a,.7),2,order=1)
print('oclusion',round(time.time()-t),'s'); atlas.guarda(out+'/blender/textures',ao)
bpy.data.objects.remove(su)
for o in Z: o.location.x=0
for m in MS:
    nt=m.node_tree; nt.nodes.clear(); O=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0],O.inputs[0]); m.use_backface_culling=True
    def T(s,c):
        n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(f'{out}/blender/textures/{m.name}_{s}.png',check_existing=True); n.image.colorspace_settings.name='sRGB' if c else 'Non-Color'; return n
    nt.links.new(T('ALBD',1).outputs[0],b.inputs['Base Color']); sp=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T('COMP',0).outputs[0],sp.inputs[0]); nt.links.new(sp.outputs[1],b.inputs['Roughness']); nt.links.new(sp.outputs[2],b.inputs['Metallic'])
    nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(T('NORM',0).outputs[0],nm.inputs[1]); nt.links.new(nm.outputs[0],b.inputs['Normal'])
    if m.name.endswith('LED'): nt.links.new(T('EMIS',1).outputs[0],b.inputs['Emission Color'])
for i in list(bpy.data.images):
    if i.name.startswith('ao'): bpy.data.images.remove(i)
os.makedirs(out+'/blender',exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=out+'/blender/leto_par.blend',compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True); print('hecho',round(time.time()-t),'s')
