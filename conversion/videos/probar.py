"""Datos sintéticos de formato. Pantalla de niveles de gris y silencio."""
from pathlib import Path
import struct
SYNC=b'\0'+b'\xff'*10+b'\0'
def sector(payload,flags=0x42,coding=0,channel=1):
 return SYNC+bytes([0,2,0,2])+bytes([1,channel,flags,coding])*2+payload.ljust(2328,b'\0')

def mdec(i,w,h):
 code=''
 for mb in range(w*h//256):
  for block in range(6):
   dc=0 if block<2 else ((mb+i)%8)*20-70
   code+=format(dc&1023,'010b')+'10'
 code+='0'*((-len(code))%16)
 packet=struct.pack('<4H',((w*h//256*6+31)//32)*32,0x3800,1,2)
 packet+=b''.join(struct.pack('<H',int(code[p:p+16],2)) for p in range(0,len(code),16))
 return packet+bytes(-len(packet)%4)

def video(i,w=160,h=112):
 packet=mdec(i,w,h)
 count=(len(packet)+2015)//2016
 for j in range(count):
  header=struct.pack('<4H2I2H',0x160,0x8001,j,count,i,len(packet),w,h)+packet[:8]+bytes(4)
  yield sector(header+packet[2016*j:2016*(j+1)])

def material(frames=60):
 yield sector(bytes(2304),0x64,1)
 for i in range(frames):
  yield from video(i+1)
  for n in range(((i+1)*5)//4-(i*5)//4):
   yield sector(bytes(2304),0x64,1)

import os,sys,subprocess,tempfile,unittest,json,io
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import videos as v

def record(sec,n,folder,name):
    x=bytearray(33+len(name)+(len(name)%2==0));x[0]=len(x)
    struct.pack_into('<I',x,2,sec);struct.pack_into('<I',x,10,n)
    x[25]=2 if folder else 0;x[32]=len(name);x[33:33+len(name)]=name
    return bytes(x)

def texto():
    contenido=b'\x1fAHola?\x80\x23\x80NEspa\x1f\x17ol.\0'
    linea=struct.pack('<4I',0,5,14,0)+contenido
    return struct.pack('<4I',2,1,0x100000,16+len(linea))+linea

def disco(num=1,corte=False):
    # ISO9660 mínima con un clip artificial. El número de prueba no indica destino GC.
    cab=bytearray(2048);cab[:7]=b'\1CD001\1'
    r=record(18,2048,True,b'\0');cab[156:156+len(r)]=r
    config=fr'BOOT = cdrom:\SLES_{num-1}17.34;1'.encode()
    tabla=sector(struct.pack('<IHHI',1,0x38d0,60,1),flags=8)
    subtitulo=sector(struct.pack('<4HII',0x160,1,0,1,1,11).ljust(32,b'\0')+texto(),flags=0x48)
    media=list(material())
    if corte:del media[10:20]
    archivo=[tabla,subtitulo,*media]
    root=record(19,len(config),False,b'SYSTEM.CNF;1')+record(20,len(archivo)*2048,False,b'ZMOVIE.STR;1')
    data=lambda b:sector(bytes(b),flags=8,channel=0)
    return [data(b'')]*16+[data(cab),data(b''),data(root),data(config)]+archivo

class Conversion(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.bin=self.root/'prueba.bin'
        self.out=self.root/'prueba MKV'
    def test_tabla(self):
        tabla=struct.pack('<IHHIHHI',2,0x12,9,1,0x34,8,11).ljust(2048,b'\0')
        self.assertEqual(v.indice(tabla,20),[('0012',9,1,11),('0034',8,11,20)])
        with self.assertRaises(ValueError):v.indice(tabla,11)
    def test_textos(self):
        linea=v.subtitulos(texto())[0]
        self.assertEqual(linea['texto'],'¿Hola?\nEspañol.')
        self.assertEqual((linea['inicio_ms'],linea['fin_ms']),(220,780))
        with self.assertRaises(ValueError):v.subtitulos(texto()[:-1])
        self.assertEqual(v.convertir_texto(b'\x1f\x99'),('',['1F99']))
    def test_control(self):
        conv=v.convertir_texto
        self.assertEqual(conv(b'Una\x80 camara\x80|de seguridad'),('Una camara\nde seguridad',[]))
        self.assertEqual(conv(b'Acceso\x80\x02\x0c2 OK'),('Acceso OK',['8002']))
        self.assertEqual(conv(b'B\x80\x0c\x803 1950'),('B 1950',[]))
        self.assertEqual(conv(b'Nivel 1#N\x80Nieve | Torre'),('Nivel 1\nNieve\nTorre',[]))
        self.assertEqual(conv(b'\x1fB\x1f\x05\x1f\x17\x1f\x13\x1f\x08\x1f\x18!'),('¡Ññíáó!',[]))
        self.assertEqual(conv(b'\x80"140.85\x80"\x80#\x80N80020C'),('"140.85"\n80020C',[]))
        self.assertEqual(conv(b'ABC\x1f\x99DEF\x80'),('ABCDEF',['1F99','80']))
        self.assertEqual(conv(b'\x0cX #3'),('X #3',['0C']))
        self.assertEqual(conv(b'\x1fJ\x80|\x1fAQu\x1f\x0f?'),('…\n¿Qué?',[]))
    def test_iso_2048(self):
        self.bin.write_bytes(b''.join(sec[24:2072] for sec in disco()))
        r=v.preparar(self.bin,1,self.out)
        self.assertEqual(r['estado'],'ORIGINAL_GC')
        self.assertIn('2352',r['avisos'][0])
    def test_cd_equivocado(self):
        self.bin.write_bytes(b''.join(disco()))
        r=v.preparar(self.bin,2,self.out)
        self.assertEqual(r['estado'],'ORIGINAL_GC')
        self.assertIn('orden',r['avisos'][0])
    def test_incompleto(self):
        self.bin.write_bytes(b''.join(disco(corte=True)))
        r=v.preparar(self.bin,1,self.out)
        self.assertFalse(r['clips'])
        self.assertIn('MDEC',r['avisos'][0])
        self.assertFalse(list(self.out.rglob('*.mkv')))
    def test_sin_xa(self):
        sec=list(video(1))
        with self.assertRaisesRegex(ValueError,'audio XA'):
            v.pistas(SimpleNamespace(f=io.BytesIO(b''.join(sec))),0,('0012',1,0,len(sec)),self.root/'prueba.str')
    def test_cue_a_pelicula(self):
        for cd in (1,2):
            self.bin.write_bytes(b''.join(disco(cd)))
            cue=self.bin.with_suffix('.cue')
            cue.write_text('FILE "prueba.bin" BINARY\n TRACK 01 MODE2/2352\n INDEX 01 00:00:00\n')
            res=v.preparar(cue,cd,self.out)
            self.assertEqual(res['estado'],'VERIFICADO_FUERA_DEL_MOTOR',res)
            info=res['clips'][0]
            self.assertEqual((info['fotogramas'],info['muestras'],info['duracion_ms']),(60,153216,4053))
            self.assertEqual((info['texto_integrado'],info['subtitulos']),(True,1))
            self.assertEqual(info['ruta'],f'CD{cd}/38D0.mkv')
            mkv=self.out/info['ruta']
            self.assertEqual(info['sha256'],v.hash_archivo(mkv))
            self.assertEqual(res,json.loads((mkv.parent/'index.json').read_text(encoding='utf-8')))
            self.assertEqual({x.name for x in mkv.parent.iterdir()},{'index.json','38D0.mkv'})
            # El patrón de gris se repite cada ocho imágenes. Sólo cambia al aparecer el texto.
            salida=v.run(['ffmpeg','-v','error','-i',mkv.name,'-map','0:v:0','-f','framemd5','-'],mkv.parent)
            firmas=[line.split(b',')[-1] for line in salida.splitlines() if not line.startswith(b'#')]
            self.assertEqual(firmas[0],firmas[16])
            self.assertNotEqual(firmas[0],firmas[8])
            with self.assertRaises(ValueError):v.preparar(cue,cd,self.out)
            if cd==1 and os.environ.get('PRUEBA_FFPLAY')=='1':
                cmd=['ffplay','-hide_banner','-loglevel','error','-nostats','-autoexit','-fs',
                     '-sync','audio','-window_title','Prueba','-i',str(mkv)]
                subprocess.run(cmd,check=True,timeout=12,env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'))

if __name__=='__main__':unittest.main()
