"""Empaquetado mediante lista cerrada. Jamás incluye la instalación local."""
from pathlib import Path
import hashlib,json,sys,zipfile
root=Path(__file__).resolve().parent
items=json.loads((root/'PUBLIC_FILES.json').read_text('utf8'))
checked={}
for name,expected in items.items():
 p=(root/name).resolve(strict=True)
 if not p.is_relative_to(root) or p.relative_to(root).as_posix()!=name or p.suffix.lower() not in {'.py','.cpp','.h','.c','.md','.cmd','.ps1','.csv','.json','.yml','.in','.txt','.gz'} and name not in {'.gitignore','.gitattributes'}:
  raise ValueError('Ruta no admitida '+name)
 data=p.read_bytes()
 if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Revisar cambio en '+name)
 checked[name]=data
checked['PUBLIC_FILES.json']=(root/'PUBLIC_FILES.json').read_bytes()
print(len(checked),'archivos de distribución verificados')
if '--check' not in sys.argv:
 out=root.parent/'MGS_Jugabilidad_PSX_PAL_12_1.zip'
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for name,data in checked.items():z.writestr('MGS_Jugabilidad_PSX_PAL_12_1/'+name,data)
 print(out)
