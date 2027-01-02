"""Comprueba el ZIP final y los ajustes de una instalación nueva sin usar discos."""
import base64
import configparser
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'Datos/Enhanced'))
import preset
import apply as enhanced

def digest(data):
    return hashlib.sha256(data).hexdigest()

with zipfile.ZipFile(sys.argv[1]) as archive:
    assert archive.namelist() == ['JUGAR.cmd'] and archive.testzip() is None
    boot, encoded = archive.read('JUGAR.cmd').split(b':DATOS_ZIP:')
    payload = base64.b64decode(b''.join(encoded.split()), validate=True)
    assert digest(payload).encode() in boot and b'@HASH@' not in boot
    assert b'MGSRebuild\\PAL-13.6-rc5' in boot and b'JUGAR_' not in boot
    assert b"Join-Path $path 'JUGAR.cmd'" in boot and b"luces-03.1" in boot
with zipfile.ZipFile(io.BytesIO(payload)) as data:
    assert data.testzip() is None
    assert sorted(data.namelist()) == sorted(str(x.relative_to(root).as_posix()) for x in
        (root/'Datos').rglob('*') if x.is_file() and '__pycache__' not in x.parts)
    assert [x for x in data.namelist() if Path(x).match('JUGAR*.cmd')] == ['Datos/JUGAR.cmd']
    for name in data.namelist():
        assert data.read(name) == (root/name).read_bytes()
    launch = data.read('Datos/JUGAR.cmd')
    assert digest(launch).encode() in data.read('Datos/src/finish.py')
    for key, value in {'GRAPHICS':2,'GEOMETRY':0,'MATERIALS':1,'PSX_PLAY':1,'RADIO_MAP':1,
                       'DEMO_DIRECT':1,'DEMO_DIRECT_REVIEW':1}.items():
        assert re.findall('set "MGS_'+key+'=([^"]*)"', launch.decode('ascii')) == [str(value)]
    setup = data.read('Datos/setup.ps1').decode('utf-8-sig')
    assert "MGS_Rebuild_PAL_RC5" in setup and 'Try-Upgrade' not in setup
    steps = ['--check-engine', r'Enhanced\apply.py" $repo --check', 'submodule update',
             'pal60.py', 'Enhanced\\apply.py" $repo\r\n', '& $tool -Disc',
             'Enhanced\\MGS_Graficos.ini', 'finish.py', 'Enhanced\\preset.py', '[IO.Directory]::Move($local,$dest)']
    offsets = [setup.index(s) for s in steps]
    assert offsets == sorted(offsets)
    copies = [line for line in setup.splitlines() if '.cmd"' in line and '-Destination $local' in line]
    assert len(copies)==1 and 'JUGAR.cmd' in copies[0]
    profile = configparser.ConfigParser()
    profile.read_string(data.read('Datos/Enhanced/MGS_Graficos.ini').decode())
    assert profile.sections() == ['Experimental']
    assert all(profile['Experimental'][k]=='0' for k in ('Humedad','Reflejos','LucesGX','TAA','Diagnostico','Comparar'))
    shader=data.read('Datos/Enhanced/scene.wgsl')
    assert digest(shader)=='833b0946922e12c53e592a38236bb56b295fde63412cd08d412fed5508cadf26'
    assert enhanced.module().count(shader)==1

with tempfile.TemporaryDirectory() as d:
    work = Path(d).resolve()/'rb-1234abcd'
    local = work/'local'
    user = local/'Juego/user'
    user.mkdir(parents=True)
    (work/'rutas.json').write_text('{}')
    info=local/'INSTALACION_OK.json'
    info.write_text(json.dumps(preset.RECIPE))
    cfg=user/'settings.ini'
    original='launcher=1\ncheck_updates=0\ndiscord_presence=0\nmods_off=\nlanguage=spanish\ndisc_path=a.iso\ndisc2_path=b.iso\n'
    cfg.write_text(original)
    preset.apply(local)
    expected=original+'fullscreen=1\nresolution=4\naspect=1\nanisotropy=16\nmsaa=4\ndlss=off\n'
    assert cfg.read_text()==expected
    try:
        preset.apply(local)
        raise AssertionError('Se han sobrescrito ajustes previos')
    except ValueError:
        assert cfg.read_text()==expected
print('OK · JUGAR.cmd único, Luces 03.1, 4K, AF 16x y MSAA 4x. Preferencias previas protegidas.')
