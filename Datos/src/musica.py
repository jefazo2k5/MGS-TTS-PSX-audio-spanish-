"""Música externa local. Solo pares DSP por identificador y DVD, sin alterar los discos."""
from contextlib import contextmanager, ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, json, mmap, re, sys, struct
import demo, dsp, game_over

RUTA='shared/audio/stream/'
RESERVA={x[:4] for x in game_over.IDS | game_over.LIBRES}
RESERVA.update(r['stream'][:4] for r in json.loads(Path(__file__).with_name('speech.json').read_bytes()))

@contextmanager
def imagen(p):
    with p.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        dvd=mm[6]
        if dvd not in (0,1):raise ValueError('Número de DVD desconocido')
        archivos=demo.fst(mm,dvd)
        def leer(n):
            pos,tam=archivos[RUTA+n]
            if tam>64*1024*1024:raise ValueError('Canal demasiado grande')
            return mm[pos:pos+tam]
        yield dvd,{k[len(RUTA):] for k in archivos if k.startswith(RUTA)},leer

def cabecera(b):
    n,hz,loop=dsp.dsp_header(b,len(b))
    if loop:
        inicio,fin=struct.unpack_from('>II',b,16)
        if not 2<=inicio<fin<dsp.nibs(n):raise ValueError('Bucle inválido')
    if any(v>=128 or v&15>12 for v in b[96::8]):raise ValueError('DSP inválido')
    return n,hz,loop

def importar(dest,bases,fuentes):
    usados=set()
    lista=[]
    raiz=dest/'Juego/user/mods'
    carpeta=raiz/'Musica_local'
    if carpeta.exists():raise ValueError('Ya hay música externa')
    with TemporaryDirectory(dir=dest) as tmp:
        tmp=Path(tmp)
        for fuente in fuentes:
            with ExitStack() as stack:
                dvd,nombres,mod=stack.enter_context(imagen(fuente))
                if dvd in usados:raise ValueError('Elige como máximo una copia musical por DVD')
                usados.add(dvd)
                indice,originales,base=stack.enter_context(imagen(bases[dvd]))
                if indice!=dvd:raise ValueError('Orden de discos incorrecto')
                ids=sorted({n[:4] for n in originales & nombres if re.fullmatch('[0-9]{4}[lr]',n)}-RESERVA)
                for clave in ids:
                    # Exclude dialogue ranges, mono, partial pairs and non-STREAM banks.
                    if int(clave)>=200:continue
                    par=[clave+x for x in 'lr']
                    if not set(par)<=originales & nombres:continue
                    try:
                        previo=[base(n) for n in par]
                        nuevo=[mod(n) for n in par]
                        if any(a==b for a,b in zip(previo,nuevo)):continue
                        a,b=map(cabecera,previo)
                        x,y=map(cabecera,nuevo)
                        if a!=b or x!=y or a[1:]!=x[1:]:continue
                        if x[2] and nuevo[0][16:24]!=nuevo[1][16:24]:continue
                    except ValueError:continue
                    out=tmp/f'disc{dvd+1}'/RUTA
                    out.mkdir(parents=True,exist_ok=True)
                    for nombre,contenido in zip(par,nuevo):
                        (out/nombre).write_bytes(contenido)
                    lista.append(dict(dvd=dvd+1,id=clave,hz=x[1],muestras=x[0],bucle=x[2],
                        sha256=[hashlib.sha256(b).hexdigest() for b in nuevo]))
        if lista:
            raiz.mkdir(parents=True,exist_ok=True)
            tmp.rename(carpeta)
    (dest/'MUSICA_LOCAL.json').write_text(json.dumps(lista,indent=2),encoding='utf8')
    return lista

if __name__=='__main__':
    dest,d1,d2,*paths=map(Path,sys.argv[1:])
    try:
        lista=importar(dest,[d1,d2],paths)
        print(f'Música externa · {len(lista)} pares estéreo compatibles.')
        if not lista:print('Se mantiene el audio original. No se encontraron pares compatibles.')
    except (ValueError,OSError,IndexError,struct.error) as error:
        print('No se pudo importar la música opcional. Se conserva el audio original.',error)
