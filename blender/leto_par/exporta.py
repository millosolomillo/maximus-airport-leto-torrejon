"""python exporta.py REPO : abre blender/leto_par.blend y pasa el exportar.py comun a los cuatro modelos"""
import bpy,sys,os
repo=os.path.abspath(sys.argv[1]); h=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=repo+'/blender/leto_par.blend')
for n in('LETO_PAR','LETO_PAR_Caseta_Blanca','LETO_PAR_Caseta_Beis','LETO_PAR_Caseta_Ladrillo'): sys.argv=['x','--',repo,n,'45,18,5,0']; exec(compile(open(h+'/exportar_coti.py').read(),'exportar','exec'))
