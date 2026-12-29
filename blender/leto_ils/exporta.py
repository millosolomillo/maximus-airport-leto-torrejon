"""python exporta.py REPO : abre blender/leto_ils.blend y pasa el exportar.py comun a los cuatro modelos"""
import bpy,sys,os
repo=os.path.abspath(sys.argv[1]); h=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=repo+'/blender/leto_ils.blend')
for n in('LETO_ILS_LOC','LETO_ILS_GP','LETO_ILS_Caseta','LETO_ILS_Equipos'): sys.argv=['x','--',repo,n,'45,18,5,0']; exec(compile(open(h+'/exportar_coti.py').read(),'exportar','exec'))
