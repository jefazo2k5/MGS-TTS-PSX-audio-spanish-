"""Gravedad en desniveles transitables del escenario PAL."""
from hashlib import sha256
from pathlib import Path
import struct
from alerta_psx import _cadencia
from jugable.vista import HUELLA

_G=0x42e66667
_ACELERACION=32
_ARCHIVO='caida_psx.generated.h'
_INCLUIR='#include "'+_ARCHIVO+'"\n'
_CABECERA=(Path(__file__).with_name('caida.h.in').read_text(encoding='utf-8')
           .replace('@PAL@',hex(_G)).replace('@GRAVEDAD@',str(_ACELERACION)).encode('utf-8'))


def _exigir(ok,motivo):
    if not ok:
        raise ValueError('Gravedad de Snake. '+motivo)


def preparar(cds,rel,exe):
    _exigir(sha256(rel).hexdigest()==HUELLA,'Revisión PAL distinta')
    _exigir(_cadencia(exe)==25 and struct.unpack_from('<I',exe,24)[0]==0x80010000,
            'Carga o reloj de PSX distintos')
    # PSX. Contacto y velocidad negativos, reinicio a 0, resta de 32, traslado
    # de la velocidad vertical al paso de control de Snake (+102).
    for pc,op in {
        0x5a81c:0x86420a2a, 0x5a824:0x04410006, 0x5a82c:0x82420077,
        0x5a834:0x10400002, 0x5a83c:0xa6400a2a, 0x5a840:0x96420a2a,
        0x5a848:0x2442ffe0, 0x5a850:0xa6420a2a,
        0x5b8f0:0x96430a2a, 0x5b8fc:0xa6430066,
    }.items():
        _exigir(struct.unpack_from('<I',exe,pc-0xf800)[0]==op,f'Instrucción PSX distinta en {pc:X}')
    g=-struct.unpack_from('<h',exe,0x5a848-0xf800)[0]
    _exigir(g==_ACELERACION,'Gravedad PSX desconocida')
    # PAL. Reinicio, velocidad acumulada, desplazamiento y límites de suelo.
    for pc,op in {
        0x46de44:_G, 0x3ea1a0:0x540007ff, 0x3ea1b0:0xd01f0054,
        0x3ea1d8:0xc03f0054, 0x3ea1e0:0xec010028, 0x3ea1e4:0xd01f0054,
        0x3ea210:0x881f00da, 0x3ea214:0x540007ff, 0x3ea218:0x41820010,
        0x3ea21c:0xc01f00d0, 0x3ea224:0xd0030000,
        0x3e9e68:0x4bc31ab1, 0x01b918:0x9421ff60, 0x01bb5c:0x480002e5,
        0x01be98:0x9819009a, 0x01bec4:0xc0190014, 0x01becc:0xefe1002a,
        0x01bee0:0xc0190014, 0x01beec:0xefe1002a, 0x01c184:0x93f900c4,
        0x01c188:0x41820024, 0x01c18c:0xc0010018, 0x01c190:0xec1d002a,
        0x01c194:0xfc1f0040, 0x01c1a4:0x9819009a, 0x01c1d8:0xd0390090,
        0x01c1e4:0xd0190004, 0x45e6a8:0x44fa0000,
    }.items():
        _exigir(struct.unpack_from('>I',rel,pc-0x8000)[0]==op,f'Instrucción PAL distinta en {pc:X}')
    return dict(hz_psx=25,hz_pal=50,gravedad_psx=-g,
                gravedad_pal=-struct.unpack_from('>f',rel,0x46de44-0x8000)[0],
                maximo=2000,entrada='7F01BE40',proyeccion='7F01C194',
                referencia='8005A848',pasos=[-(2*k+3)*g//8 for k in range(8)])


def _procesar(carpeta,escribir):
    carpeta=Path(carpeta)
    entrada='\nvoid f_7F01BE40(Ctx& __restrict c) {\n'
    cab='#include "funcs.h"\n'
    insertos=(
        ('    // 7F01BE40: 9421FF40\n',
         '    const int apoyo_psx = caidapsx::apoyo(c);\n'),
        ('    // 7F01C194: FC1F0040\n    { const double a_ = f31, b_ = f0;',
         '    if (apoyo_psx>=0) f31 = caidapsx::proyectar(r25,apoyo_psx,f31,f0,f29);\n'),
    )
    cambios={}
    encontrado=None
    for p in sorted(carpeta.glob('code_*.cpp')):
        raw=p.read_bytes()
        if b'\nvoid f_7F01BE40(' not in raw:
            _exigir(b'caidapsx::' not in raw and _ARCHIVO.encode() not in raw,'Referencia fuera de lugar')
            continue
        txt=raw.decode('utf-8').replace('\r\n','\n')
        _exigir(encontrado is None and txt.count(entrada)==1,'Resolver de altura desconocido o duplicado')
        encontrado=p
        _exigir(txt.count(cab)==1 and txt.count(_INCLUIR)<=1,'Cabecera de '+p.name)
        if _INCLUIR not in txt:
            txt=txt.replace(cab,cab+_INCLUIR)
        inicio=txt.index(entrada)
        fin=txt.index('\n}',inicio)
        funcion=txt[inicio:fin]
        for base,nueva in insertos:
            _exigir(funcion.count(base)==1,'Proyección vertical distinta en '+p.name)
            if nueva+base not in funcion:
                funcion=funcion.replace(base,nueva+base)
        txt=txt[:inicio]+funcion+txt[fin:]
        _exigir(txt.count('caidapsx::')==2,'Inserción duplicada en '+p.name)
        nueva=txt.encode('utf-8')
        if b'\r\n' in raw:
            nueva=nueva.replace(b'\n',b'\r\n')
        if raw!=nueva:
            cambios[p]=nueva
    _exigir(encontrado is not None,'Falta f_7F01BE40 de GGSPA4')
    destino=carpeta/_ARCHIVO
    if not destino.exists() or destino.read_bytes()!=_CABECERA:
        cambios[destino]=_CABECERA
    _exigir(escribir or not cambios,'Faltan cambios en '+', '.join(k.name for k in cambios))
    for k,data in cambios.items():
        k.write_bytes(data)
    return dict(puntos=['7F01BE40','7F01C194'],cabecera=_ARCHIVO,sha256=sha256(_CABECERA).hexdigest())


def parchear(carpeta_GGSPA4):
    return _procesar(carpeta_GGSPA4,True)


def verificar(carpeta_GGSPA4):
    return _procesar(carpeta_GGSPA4,False)
