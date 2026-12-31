"""Verifica las rutas de ejecución generadas por mgsrecomp 1.2.0 para GGSPA4."""
import re
from pathlib import Path

# Dirección de retorno de la llamada, destino y contexto que la consume.
RUTAS = {
 '7F3CB4D4': ('7F3CAED8','lectura de la acción de borde'),
 '7F3CB058': ('7F3CAED8','ejecución de la acción de borde'),
 '7F37B88C': ('7F3A7FD8','disparo dirigido'),
 '7F37B8DC': ('7F3A7FD8','disparo normal'),
 '7F3838DC': ('7F3A7FD8','disparo de rifle'),
 '7F1D056C': ('7F3A7FD8','disparo de patrulla'),
 '7F1F97DC': ('7F1D15B4','persecución AB5915'),
 '7F35A62C': ('7F1D15B4','persecución 455F00'),
 '7F216E84': ('7F215BDC','coordinación de alerta'),
 '7F01BB60': ('7F01BE40','apoyo del jugador'),
 '7F3E9A0C': ('7F03B1B4','animación de Snake'),
 '7F3E9BCC': ('7F3C4634','desplazamiento de Snake'),
 '7F3E9E6C': ('7F01B918','colisiones de Snake'),
 '7F206984': ('7F204C80','impacto sobre un guardia'),
 '7F203208': ('7F1FED7C','segundo impacto sobre un guardia'),
 '7F203344': ('7F1FED7C','impacto en recuperación'),
 '7F1F97CC': ('7F1D093C','visión del guardia AB5915'),
 '7F35A5E8': ('7F1D093C','visión del guardia 455F00'),
 '7F249580': ('7F01055C','petición de VOX'),
 '7F0105AC': ('7F0102D0','reserva de canal'),
 '7F01043C': ('7F010838','registro de voz'),
 '7F249508': ('7F010628','cancelación del códec'),
 '7F249CDC': ('7F010628','cancelación del códec'),
 '7F249D9C': ('7F010628','cancelación del códec'),
 '7F011178': ('7F13A6C0','primer paquete de DEMO'),
 '7F15263C': ('7F152168','inicio de película'),
 '7F216E9C': ('7F21600C','evasión'),
 '7F3CF9C8': ('7F3C7000','agacharse al correr'),
 '7F24BD78': ('7F24DB84','frecuencia de radio'),
 '7F24BEB8': ('7F24BAFC','llamada entrante'),
 '7F24BDD4': ('7F24DBBC','aviso temporal'),
 '7F24AC74': ('7F2486E4','selección de diálogo'),
 '7F24D8D8': ('7F0FB97C','ejecución de diálogo'),
 '7F24C74C': ('7F0FB8E0','voz del helipuerto'),
}
# Estas funciones también se ejecutan desde la tabla de actores o por vías
# que se distinguen por el canal, independientemente de la dirección de retorno.
HOOKS=sorted({'7F00FDE4','7F010688','7F0110D4','7F011218','7F010CBC','7F24BD20'} |
             {a for a,_ in RUTAS.values()})

def comprobar(directorio):
    raiz=Path(directorio)
    def exigir(test,msg):
        if not test:raise ValueError('Motor PAL incompleto. '+msg)
    for name in ['table.cpp','funcs.h','functions.txt']+[f'code_{i:03}.cpp' for i in range(96)]:
        path=raiz/name
        exigir(path.is_file() and path.stat().st_size>0,'Falta '+name)
    tabla=(raiz/'table.cpp').read_bytes()
    for addr in ('7F3434CC','7F3439E8'):
        exigir(('f_'+addr+'_orig}').encode() in tabla,'Falta el actor de fin de partida '+addr)
    eventos=Path(__file__).with_name('pal60')/'eventos.txt'
    pendientes={line.split(maxsplit=3)[3].encode() for line in eventos.read_text('utf8').splitlines()}
    nombres=re.findall(rb'\{0x([A-F0-9]{8})u, f_\1\}',tabla)
    indices={k.decode():i for i,k in enumerate(nombres)}
    funciones=(raiz/'functions.txt').read_bytes()
    listado={m.decode() for m in re.findall(rb'(?m)^([0-9A-F]{8})\s+[0-9]+',funciones)}
    exigir(len(nombres)==len(indices) and set(HOOKS)<=listado & indices.keys(),
           'Faltan entradas en la tabla de funciones '+str(sorted(set(HOOKS)-(listado & indices.keys()))))
    # Una función pequeña puede expandirse en su llamador. El recompilador
    # debe generar también la llamada protegida por g_fnFlags en esa ruta.
    inicio=re.compile(rb'void f_([0-9A-F]{8})\(Ctx& __restrict c\) \{\s+if \(g_fnFlags\[(\d+)\]\).*?\{\s+if \(fnEntry\(c, 0x\1u, \2\)\) return;')
    salto=re.compile(rb'c\.lr = 0x(' + b'|'.join(k.encode() for k in RUTAS) + rb')u;[^\r\n]*? f_([0-9A-F]{8})\(c\);')
    entradas={};llamadas={}
    for i in range(96):
        d=(raiz/f'code_{i:03}.cpp').read_bytes()
        pendientes={e for e in pendientes if e not in d}
        for addr,idx in inicio.findall(d):
            a=addr.decode()
            if a in HOOKS:
                exigir(a not in entradas and indices[a]==int(idx),'Índice de ejecución incorrecto '+a)
                entradas[a]=i
        for lr,fn in salto.findall(d):
            k=lr.decode()
            exigir(fn.decode()==RUTAS[k][0],'Destino alterado en '+RUTAS[k][1])
            llamadas[k]=i
    exigir(set(entradas)==set(HOOKS),'No se ejecutaría el código adaptado '+str(sorted(set(HOOKS)-entradas.keys())))
    exigir(set(llamadas)==set(RUTAS),'Sin retorno para '+', '.join(RUTAS[k][1] for k in RUTAS if k not in llamadas))
    exigir(not pendientes,'Eventos de 60 Hz ausentes')
    return dict(funciones=len(indices),entradas=entradas,retornos=llamadas)
