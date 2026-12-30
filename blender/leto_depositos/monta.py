"""Monta blender/leto_depositos.blend con las texturas ya dibujadas y lo exporta con el exportar.py comun. python monta.py REPO"""
import bpy, sys, os
repo = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import modelo
bpy.ops.wm.read_factory_settings(use_empty=True); modelo.todo(); blend = repo + '/blender/leto_depositos.blend'
for m in bpy.data.materials:
    m.use_nodes = True; m.use_backface_culling = True
    if m.name.endswith('Colision'): continue
    nt = m.node_tree; b = nt.nodes['Principled BSDF']

    def T(s, c): n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{repo}/blender/textures/{m.name}_{s}.png', check_existing=True); n.image.colorspace_settings.name = 'sRGB' if c else 'Non-Color'; return n
    nt.links.new(T('ALBD', 1).outputs[0], b.inputs['Base Color']); q = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T('COMP', 0).outputs[0], q.inputs[0]); nt.links.new(q.outputs[1], b.inputs['Roughness']); nt.links.new(q.outputs[2], b.inputs['Metallic'])
    n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(T('NORM', 0).outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
bpy.ops.wm.save_as_mainfile(filepath=blend); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
if os.path.exists(blend + '1'): os.remove(blend + '1')
exp = compile(open(repo + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
for k, (_, t) in modelo.MODELOS.items(): sys.argv = ['x', '--', repo, 'LETO_JP_' + k, t]; exec(exp, {'__name__': '__main__'})
