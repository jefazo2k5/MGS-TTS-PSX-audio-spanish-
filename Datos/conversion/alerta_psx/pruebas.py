"""Prueba in situ de las 12 copias GCX y del observador con memoria simulada."""
from pathlib import Path
import tempfile
import subprocess
import sys
import struct
from unittest.mock import patch
import alerta_psx as a
from radio_pal import parsed_stage
from stage import sf, assets, signature


def comprobar(cds, dvds):
    p = a.preparar(*cds)
    print('PSX', [(k,r['ciclos_psx']) for k,r in p['salas'].items()])
    for disco, dvd in enumerate(dvds, 1):
        vistos = set()
        campos = directores = 0
        data = Path(dvd).read_bytes()
        objetivos = a.objetivos(disco)
        for row in sf.stage_index(data):
            name = row['name']
            if (name, a.sigilo.TAG) not in objetivos:
                continue
            for group, blob in sf._groups(data,row):
                for tag, raw in assets(blob,group):
                    if (name,tag) not in objetivos:
                        continue
                    assert (name,tag) not in vistos
                    vistos.add((name,tag))
                    nuevo, [r] = a.aplicar(disco,name,tag,raw)
                    campos += len(r['campos'])
                    directores += r['directores']
                    assert raw != nuevo and len(raw)==len(nuevo)
                    assert a.aplicar(disco,name,tag,nuevo)==(nuevo,[])
                    assert a.aplicar(disco,name,tag+1,raw)==(raw,[])
                    restaurar = bytearray(nuevo)
                    for x in r['campos']:
                        pos=x['offset']
                        assert struct.unpack_from('<h',nuevo,pos)[0]==5
                        assert struct.unpack_from('<h',raw,pos)[0]==2700
                        struct.pack_into('<h',restaurar,pos,x['antes'])
                    assert restaurar == raw
                    viejo,nuevo = [parsed_stage(v,name) for v in (raw,nuevo)]
                    assert signature(viejo)==signature(nuevo) and viejo['opaque']==nuevo['opaque']
                    alterado = bytearray(raw)
                    struct.pack_into('<h',alterado,pos,0)
                    try:
                        a.aplicar(disco,name,tag,bytes(alterado))
                    except ValueError:
                        pass
                    else:
                        raise AssertionError('Se aceptó un temporizador inválido')
        del data
        assert vistos==objetivos
        print('DVD',disco,'salas',len(vistos),'directores',directores,'campos',campos)


CPP = r'''
#include <cassert>
#include <map>
#include <cstdint>
namespace rt {
using u32=uint32_t;
struct Ctx {u32 lr=0, r[32]{};};
std::map<u32,u32> memoria;
bool chosen=true,play=true;
bool regionChosen(){return chosen;}
bool gameInPlay(){return play;}
u32 peekGuest32(u32 p){return memoria.at(p);}
int escrituras=0;
void wr32(u32 p,u32 v){assert(p==0x805a1ffcu);memoria.at(p)=v;++escrituras;}
}
#include "alerta_psx.generated.h"
int main(){
 using namespace rt;
 using namespace rt::alertapsx;
 Ctx c; c.lr=regreso;c.r[3]=director;
 auto& e=memoria[director+60];auto& alarma=memoria[director+32];
 auto& h=memoria[0x805a0c20];auto& ptr=memoria[0x7f47d798];
 auto& modo=memoria[globales+320];
 ptr=globales;e=1200;h=5;modo=2;alarma=0;
 auto invocar=[&]{ajustar(c,entrada);};
 ajustar(c,entrada+4);
 c.lr-=4;invocar();c.lr+=4;
 c.r[3]++;invocar();c.r[3]--;
 chosen=false;invocar();chosen=true;
 play=false;invocar();play=true;
 ptr+=4;invocar();ptr-=4;
 h=2250;invocar();h=5;
 e=999;invocar();e=1200;
 alarma=1024;invocar();alarma=0;
 for(u32 j:{0,1,3}){modo=j;invocar();}
 assert(e==1200 && escrituras==0);
 modo=2;invocar();invocar();
 assert(escrituras==1 && e==713 && modo==2 && h==5);
 // Orden de prueba, decremento y transiciones del director PAL.
 auto simular=[&](int vigilar){
    e=1200;modo=2;int n=0, resto=0;
    for(;modo && n<1600;n++){
       invocar();
       if(modo==2){
          if(e==0 && n>=vigilar){modo=3;resto=h;}
          else if(e)e--;
       } else if(modo==3){
          if(resto>0)resto--;
          else modo=0;
       }
    }
    return n;
 };
 assert(simular(0)==720);
 assert(simular(800)==807);
}
'''


def probar_observador(bin1, rel_path, src):
    runtime = Path(rel_path).read_bytes()
    with tempfile.TemporaryDirectory() as carpeta:
        directorio = Path(carpeta)
        destino = directorio/'alerta_psx.generated.h'
        original = Path.write_bytes
        def emitir(self, datos):
            assert self.name == destino.name
            return original(destino, datos)
        with patch.object(Path, 'write_bytes', emitir):
            print(a.crear_cabecera(bin1,runtime,Path(src)))
        (directorio/'runtime.h').write_bytes(b'')
        exe = directorio/'prueba'
        subprocess.run(['g++','-std=c++20','-Wall','-Werror','-x','c++','-','-o',str(exe)],
                       input=CPP, text=True, cwd=directorio, check=True)
        subprocess.run([str(exe)],check=True)
        print('C++ válido, 720 ciclos sin oposición y 807 con bloqueo de 800.')


if __name__ == '__main__':
    comprobar(sys.argv[1:3],sys.argv[3:5])
    if len(sys.argv)>5:
        probar_observador(*sys.argv[5:])
