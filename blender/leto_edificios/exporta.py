"""python exporta.py REPO : abre blender/leto_edificios.blend y pasa el exportar.py comun a los modelos"""
import bpy,sys,os
repo=os.path.abspath(sys.argv[1]); h=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=repo+'/blender/leto_edificios.blend')
for n in('LETO_INTA_Torre','LETO_INTA_Nave','LETO_INTA_Caseta'): sys.argv=['x','--',repo,n,'45,18,5,0']; exec(compile(open(h+'/exportar_coti.py').read(),'exportar','exec'))
