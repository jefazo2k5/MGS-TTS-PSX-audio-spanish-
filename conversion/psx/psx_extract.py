"""Inspección de los recursos HZM de STAGE.DIR de PSX. Python 3.9+, sin dependencias."""
from pathlib import Path
from struct import iter_unpack, unpack_from

SECTOR = 2048

def check(ok, at):
    if not ok:
        raise ValueError(f'Estructura inesperada en {at}')

def stage_index(data):
    check(len(data) >= SECTOR and len(data) % SECTOR == 0, 'STAGE.DIR')
    size, = unpack_from('<I', data)
    check(size % 12 == 0 and 0 < size <= SECTOR - 4, 'directorio')
    index = [(name.rstrip(b'\0').decode('ascii'), sector)
             for name, sector in iter_unpack('<8sI', data[4:4+size])]
    check(len({n for n, s in index}) == len(index), 'nombres de escena')
    check(index[0][1] == 1, 'primer sector')
    result = []
    for (name, sector), (_, end) in zip(index, index[1:] + [(None, len(data)//SECTOR)]):
        check(0 < sector < end <= len(data)//SECTOR, name)
        header, sectors = unpack_from('<HH', data, sector*SECTOR)
        check(0 < header <= sectors and sector + sectors == end, name)
        result.append((name, sector, header, end))
    return result

def iter_stage(data, name, sector, header, end):
    rows = []
    for off in range(sector*SECTOR + 4, (sector+header)*SECTOR - 7, 8):
        tag, group, kind, value = unpack_from('<HccI', data, off)
        if group == b'\0':
            break
        rows.append((tag, group, kind, value))
    else:
        raise ValueError(f'Sin terminador de escenario en {name}')
    pos = (sector + header)*SECTOR
    cached = False
    for i, (tag, group, kind, value) in enumerate(rows):
        if group == b'c':
            if kind != b'\xff':
                check(i+1 < len(rows) and rows[i+1][1] == b'c', name)
                limit = rows[i+1][3]
                check((cached or value == 0) and value <= limit <= end*SECTOR - pos, name)
                yield f'{tag:04x}', kind, data[pos+value:pos+limit]
                cached = True
                continue
            cached = False
        else:
            check(not cached and group in (b'n', b'r', b's'), name)
            check(pos + value <= end*SECTOR, name)
            if group in (b'n', b'r') and kind == b'd':
                sub = pos
                while sub < pos + value:
                    check(sub + 8 <= pos + value, name)
                    subtag, ext, pad, length = unpack_from('<HccI', data, sub)
                    sub += 8
                    check(pad == b'\0' and sub + length <= pos + value, name)
                    yield f'{subtag:04x}', ext, data[sub:sub+length]
                    sub += length
            else:
                yield f'{tag:04x}', kind, data[pos:pos+value]
        pos += ((value + SECTOR - 1)//SECTOR)*SECTOR
    check(not cached and pos == end*SECTOR, name)

def resources(path, kind=b'h'):
    """Genera tuplas (escena, id hexadecimal, bytes), filtradas por extensión."""
    data = path if isinstance(path, bytes) else Path(path).read_bytes()
    for entry in stage_index(data):
        for tag, ext, raw in iter_stage(data, *entry):
            if ext == kind or kind is None:
                yield entry[0], tag, raw

def hzm_areas(raw, locator):
    """Áreas, segmentos de pared X,Z,Y,H por extremo y polígonos de suelo X,Z,Y."""
    check(len(raw) >= 28, locator)
    version, *box, narea, nzones, nroutes, dir_off, zones, routes = unpack_from('<H4hHHHIII', raw)
    check(version in (1, 2) and dir_off == 28 and dir_off + 24*narea <= zones, locator)
    check(zones + 24*nzones == routes <= len(raw) and routes + 8*nroutes <= len(raw), locator)
    cursor = dir_off + 24*narea
    for area in range(narea):
        ntrigger, nwalls, nfloors, nspecial, walls, floors, triggers, flags = unpack_from(
            '<4H4I', raw, dir_off + 24*area)
        where = f'{locator} [{area}]'
        check(walls == cursor and walls + 16*nwalls == flags, where)
        check(flags + ((nwalls+1)//2)*4 == floors and floors + 48*nfloors == triggers, where)
        cursor = triggers + 32*ntrigger
        check(cursor <= zones, where)
        lines = list(iter_unpack('<8h', raw[walls:flags]))
        check(all(min(w[3],w[7]) >= 0 for w in lines), where)
        faces = []
        for f in iter_unpack('<24h', raw[floors:triggers]):
            vertices = [f[j:j+3] for j in (8,12,16,20)]
            check(all((min(v),max(v)) == (f[j],f[4+j]) for j,v in enumerate(zip(*vertices))), where)
            vertices = list(dict.fromkeys(vertices))
            check(len(vertices) >= 3, where)
            faces.append(vertices)
        yield area, lines, faces
    check(cursor == zones, locator)

