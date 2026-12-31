"""Marcas del códec base PAL. Las voces añadidas y la variante VR usan sus propios tiempos."""
from pathlib import Path
import hashlib
import json
import struct

DATOS = Path(__file__).with_suffix('.json')
FIRMA = '6cd85c8cd3247d6fc909c69e5b770385e0df37cf40cf449c6d5fc233c5563bc4'
IDIOMAS = (1, 3, 2, 4, 5, 7)
CAB = struct.Struct('>4I')
TIEMPO = struct.Struct('<II')
TAM = 97445888


def sha(datos):
    return hashlib.sha256(datos).hexdigest()


def exigir(ok, motivo):
    if not ok:
        raise ValueError('Subtítulos PAL · ' + motivo)


def catalogo():
    """Reconstruye los paquetes esperados usando solo los tiempos e identificadores locales."""
    bruto = DATOS.read_bytes()
    exigir(sha(bruto) == FIRMA, 'Tabla de tiempos alterada. Extrae de nuevo el instalador.')
    plan = json.loads(bruto)
    base = json.loads(DATOS.with_name('timing.json').read_bytes())
    manifiesto = json.loads((DATOS.parent/'PSX/manifest.json').read_bytes())
    ms = {int(r['id_gc'], 16): r['duration_ms'] for r in manifiesto['runtime']}
    exigir(len(base) == len(ms) == 987, 'Catálogo base incompleto.')
    paquetes = {}
    total = cambiadas = 0
    for clave, ficha in plan.items():
        sector = int(clave)
        error = f'Marcas incompatibles en {sector:06X}.'
        exigir(ms.get(sector) == ficha['ms'] and clave in base and sector not in paquetes, error)
        original = bytes.fromhex(base[clave][4])
        paginas = ficha['paginas']
        exigir(sha(original) == ficha['original'] and len(paginas) > 1 and
               struct.unpack_from('<I', original)[0] == 20*len(paginas), error)
        nuevo = bytearray(original)
        previo = 0
        for j, (a, z) in enumerate(paginas):
            pos = 4+20*j
            exigir(pos+16 <= len(original), error)
            x, y, actor, paso = struct.unpack_from('<4I', original, pos)
            exigir(paso == 20 and previo <= a < z and x <= a and y <= z and
                   z*10 <= 3*ficha['ms'] and 100*(z-a) >= 77*(y-x), error)
            TIEMPO.pack_into(nuevo, pos, a, z)
            previo = z
            total += 1
            cambiadas += (x, y) != (a, z)
        paquetes[sector] = (original, bytes(nuevo), ficha['gesto'], len(paginas))
    exigir((len(paquetes), total, cambiadas) == (535, 3431, 3428), 'Cobertura de tiempos incorrecta.')
    informe = dict(pistas=len(paquetes), paginas=total, paginas_modificadas=cambiadas,
                   tablas_por_pista=len(IDIOMAS), sha256_tabla=FIRMA)
    return paquetes, informe


def procesar(datos, tabla_gestos, *, aplicar=False):
    """Valida las seis copias y el gesto de cada pista antes de editar el búfer privado."""
    exigir(len(datos) == TAM, 'Tamaño de VOX incorrecto.')
    paquetes, informe = catalogo()
    sectores = [r[0] for r in tabla_gestos]
    limites = dict(zip(sectores, sectores[1:]+[TAM//2048], strict=True))
    cambios = []
    for sector, (original, esperado, gesto, cantidad) in paquetes.items():
        error = f'Pista {sector:06X} incompatible con la sincronización de texto.'
        pos = sector*2048
        limite = limites.get(sector, 0)*2048
        exigir(pos+16 <= limite <= TAM and CAB.unpack_from(datos, pos) == (16,16,0,7), error)
        idiomas = []
        bocas = 0
        while True:
            exigir(pos+16 <= limite, error)
            tipo, n, marca, aux = CAB.unpack_from(datos, pos)
            exigir(16 <= n <= limite-pos and n%16 == 0, error)
            inicio = pos+16
            if (tipo & 65535) == 6:
                idiomas.append(tipo >> 16)
                exigir(marca == aux == 0 and datos[inicio:pos+n] == (original if aplicar else esperado), error)
                if aplicar:
                    for j in range(cantidad):
                        q = 4+20*j
                        if original[q:q+8] != esperado[q:q+8]:
                            cambios.append((inicio+q, esperado[q:q+8]))
            elif tipo == 7:
                exigir(sha(datos[inicio:pos+n]) == gesto, error)
                bocas += 1
            pos += n
            if tipo == 240:
                exigir(n == 16, error)
                break
        exigir(bocas == 1 and tuple(idiomas) == IDIOMAS, error)
    if aplicar:
        exigir(len(cambios) == informe['paginas_modificadas']*len(IDIOMAS), 'Faltan tiempos por aplicar.')
        for pos, tiempos in cambios:
            datos[pos:pos+8] = tiempos
    return informe
