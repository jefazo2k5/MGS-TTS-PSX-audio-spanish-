"""Initial graphics settings, once, in the experimental installer staging tree."""
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

# Recomp v1.2.0, src/runtime/settings.cpp set() and save().
DEFAULTS = ('fullscreen=1', 'resolution=4', 'aspect=1', 'anisotropy=16', 'msaa=4', 'dlss=off')
RECIPE = {
    'edicion': 13, 'build': 10, 'graficos': 'luces-03.1', 'pal_hz': 60, 'recomp': 'v1.2.0',
    'commit': '678b5e8f3d6802413824b8d64e9f2c38cbfc98d8',
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def ordinary(path, *, folder=False):
    st = path.lstat()
    kind = stat.S_ISDIR(st.st_mode) if folder else stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    linked = getattr(st, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    check(kind and not linked, 'Se requiere una ruta local sin enlaces para los ajustes iniciales.')


def apply(local):
    local = Path(local).absolute()
    work = local.parent
    check(local.name == 'local' and re.fullmatch(r'rb-[0-9a-f]{8}', work.name),
          'Solo se admiten instalaciones nuevas en el directorio temporal de Rebuild.')
    game = local / 'Juego'
    user = game / 'user'
    for path in (work, local, game, user):
        ordinary(path, folder=True)
    check(user.resolve(strict=True) == user, 'Ruta temporal redirigida.')
    report = local / 'INSTALACION_OK.json'
    target = user / 'settings.ini'
    for path in (work / 'rutas.json', report, target):
        ordinary(path)
    data = json.loads(report.read_text(encoding='utf-8-sig'))
    check(isinstance(data, dict) and all(data.get(k) == v for k, v in RECIPE.items()),
          'Falta la auditoría de la edición gráfica de Rebuild PAL.')

    # material.py writes this exact UTF-8 template. Refuse existing preferences.
    original = target.read_bytes()
    nl = '\r\n' if b'\r\n' in original else '\n'
    rows = original.decode('utf-8').split(nl)
    check(len(rows) == 8 and rows[-1] == '' and
          rows[:5] == ['launcher=1', 'check_updates=0', 'discord_presence=0', 'mods_off=', 'language=spanish'] and
          re.fullmatch(r'disc_path=[^\r\n\0]+', rows[5]) and re.fullmatch(r'disc2_path=[^\r\n\0]+', rows[6]),
          'Se conservan los ajustes existentes. El archivo no corresponde a una instalación nueva.')
    updated = original + (nl.join(DEFAULTS) + nl).encode('ascii')
    with tempfile.TemporaryDirectory(dir=user, prefix='.preset-') as tmp:
        pending = Path(tmp) / 'settings.ini'
        pending.write_bytes(updated)
        ordinary(target)
        check(target.read_bytes() == original, 'Los ajustes cambiaron durante la instalación.')
        os.replace(pending, target)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Uso interno del instalador. Se requiere un único directorio temporal.')
    try:
        apply(sys.argv[1])
    except (OSError, ValueError) as error:
        raise SystemExit(f'Error al preparar los ajustes gráficos. {error}') from None
    print('Rebuild PAL 4K (2160p), pantalla completa, 16:9, filtro 16x, MSAA 4x y DLSS desactivado')
