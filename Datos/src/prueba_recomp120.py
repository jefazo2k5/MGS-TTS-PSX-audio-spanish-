"""Prueba offline con fuentes limpias de v1.2.0. No escribe en el motor ni usa discos."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import port_s25 as port
from registro import traducir
from finish import comprobar_binario


def rechazar(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('Se aceptó una entrada incompatible')


def probar(repo):
    port.selftest()
    origin = port.leer_motor(repo)
    edits = port.motor_base(origin)
    assert len(edits)==7 and 'src/runtime/main.cpp' not in edits
    def cpp(path):
        return edits['src/runtime/'+path+'.cpp'].replace(b'\r\n',b'\n')
    assert b'palFstReserve(hdr, s_discNow, discPath(1 - s_discNow))' in cpp('boot')
    assert b'wr32(0x8000003C, fstMax);' in cpp('boot')
    assert b'needed > s_palFstCapacity' in cpp('boot')
    assert b'reserve != palFstCapacity()' in cpp('savestate')
    assert b'w.pod(u64(palFstCapacity()));' in cpp('savestate')
    assert b'bool insertPal(' in cpp('boot') and b'mountPal(*img' in cpp('boot')
    assert b'0x50535803u' in cpp('savestate')
    assert b'!insertPal(int(dvd), key)' in cpp('savestate')
    assert b'owns("shared/vox.dat")' in cpp('file_mods') and b'owns("stage.dat")' in cpp('file_mods')
    assert b'wasPsx != psx' in cpp('input') and b'auroraBitsOf(used & phys)' in cpp('input')
    assert cpp('cpu').index(b'traceEnter(c, addr)') < cpp('cpu').index(b'if ((f & kFnSwitches)') < cpp('cpu').index(b'if (f & kFnChanged)')
    for token in (b'psxes::trace(c, addr);',b'narrative_live::observe(c, addr);',b'demodirect::trace(c, addr);'):
        assert cpp('cpu').count(token)==1
    ax=cpp('hw/ax_dsp')
    for tok in (b'psxes::mix(',b'demodirect::mix('):
        assert ax.count(tok)==1 and ax.index(tok)<ax.index(b'DiscreteBlock& blk = s_blocks')
    for tok in (b'psxes::reset();',b'demodirect::reset();',b'gcstate_live22::invalidate();'):
        assert ax.count(tok)==1
    assert b'set(R2_REGIONS GGSPA4)' in edits['CMakeLists.txt']
    assert b'set(R2_REGIONS_OTHER "")' in edits['CMakeLists.txt']
    assert len(list(traducir(['REBUILD_PAL_13 v1.2.0 VOX=7 DEMO=4 RADIO=63',
        'ES-S21-PSX-AX mode=AX','ES-S21-PSX-AX mode=ORIGINAL',
        'Rebuild PAL: missing, empty or conflicting files in SpanishCodec_ES'],
        {'enlaces_cine':[]})))==4
    with TemporaryDirectory() as d:
        r=Path(d)
        (r/'VERSION').write_text('1.1.3')
        rechazar(port.leer_motor,r)
        (r/'VERSION').write_text('1.2.0')
        for n,b in origin.items():
            (r/n).parent.mkdir(exist_ok=True,parents=True)
            (r/n).write_bytes(b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
        crlf=port.motor_base(port.leer_motor(r))
        for n,v in edits.items():
            assert v.replace(b'\r\n',b'\n')==crlf[n].replace(b'\r\n',b'\n')
        for n,b in origin.items():
            (r/n).write_bytes(b+b' ')
            rechazar(port.leer_motor,r)
            (r/n).write_bytes(b)
        (r/'src/runtime/psx_codec_es.h').touch()
        rechazar(port.leer_motor,r)
        exe=r/'test.exe'
        exe.write_bytes(b'MZOFFICIAL')
        rechazar(comprobar_binario,exe)
        exe.write_bytes(b'MZ MGS_GRAPHICS MGS_GEOMETRY // MGS Luces 03.1 - secantes de profundidad, tres escalas '+cpp('cpu'))
        comprobar_binario(exe)
    assert port.leer_motor(repo)==origin
    print(f'OK Recomp 1.2.0 · {len(origin)} huellas, {len(edits)} fuentes, guardas y registro')


if __name__=='__main__':
    if not __debug__:raise SystemExit('Ejecuta sin -O')
    probar(Path(sys.argv[1]))
