from pathlib import Path
import tempfile,json
from registro import informe,traducir
h=dict(enlaces_cine=[dict(dvd=1+i//4,sector=i+452,callback=i+513,id=f'{i+123:04X}') for i in range(8)])
logs=['[00001] [narrative] RADIO_EVENT seq=1 dvd=1 kind='+c+' frequency=14085 packed=0A0B8921 block=00' for c in 'boc']+[
 'xxx [psxes] PLAY id=00008AB8 CD1 duration_ms=1790 AX',
 'xxx [psxes] ERROR WAV id=00008AB9 CD2',
 '[demodirect] PLAY DVD2 id=00000F PCM32K frames=8840 PB=001/002',
 ' [p] GC_STATE_INVALIDATE epoch=1 reason=load_state authorized=0',
 'RADIO_OTHER seq=0 dvd=1',
 'RADIO_EVENT seq=1 dvd=1 kind=z frequency=14085 packed=0A0B8921']
for clip in h['enlaces_cine']:
 for origen in ('PSX','GC'):
  logs.append("CINE_PSX dvd=%d sector=%08X fin=%08X ms=1245 origen=%s"%(clip['dvd'],clip['sector'],clip['callback'],origen))
r=list(traducir(logs,h))
assert len(r)==23,len(r)
assert all('140.85' in s for s in r[:3]) and len(set(r[:3]))==3
assert '1.79' in r[3] and 'no pudo' in r[4] and 'DEMO' in r[5] and 'estado' in r[6]
for i,c in enumerate(h['enlaces_cine']):
 assert str(c['id']) in r[7+2*i] and 'sin error' in r[7+2*i] and 'GameCube' in r[8+2*i]
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);base=t
 (base/'HISTORIA.json').write_text(json.dumps(h))
 (t/'mgs_snakes_0001.log').write_text('\n'.join(logs),encoding='utf8')
 file=informe(base,t,0)
 assert len(file.read_text('utf-8-sig').splitlines())==28
 print('Registro OK',len(r))

test=dict(h,entrantes=[dict(frecuencia=14085,packed=0x0a0b8921,call=0xa6ee1)])
tr=list(traducir(logs,test))
assert len(tr)==len(r) and tr[:2]==r[:2] and tr[3:]==r[3:]
assert 'Mantis' in tr[2] and '0A6EE1' in tr[2]
assert 'Mantis' not in next(traducir([logs[2].replace('14085','14096')],test))
test['entrantes'].append(dict(frecuencia=14085,packed=0x0a0b8921,call=0xb))
assert list(traducir(logs,test))==r

hist=dict(h,consultas=dict(referencias=[dict(frecuencia=14085,packed=0x0a0b8921,modos=['b','o'],call=0x104428)]),
          radio_juego=dict(cambios=[dict(pistas=[dict(sector_gc=0x8ab8,ms=2000)])]))
eventos=list(traducir(logs,hist))
assert all('Ocelot' in s for s in eventos[:2]) and 'Ocelot' not in eventos[2] and 'referencia PAL' in eventos[2]
assert 'Revisar duración' in eventos[3] and '2000 ms' in eventos[3]

fin='[psxes] STOP id=00008AB8 handle=00000001 reason=native_cancel native=00000001'
avisos=list(traducir([fin,fin+' frames=48000 total=64000',fin.replace('native_cancel','eos')+' frames=64000 total=64000',
                       fin+' frames=64001 total=64000'],hist))
assert len(avisos)==4 and 'canceló' in avisos[0] and 'ms' not in avisos[0]
assert '500.0 ms' in avisos[1] and '2000.0 ms' in avisos[1] and 'llegó al final' in avisos[2] and 'incoherentes' in avisos[3]

avisos=list(traducir(['[psxes] VR id=0000055F original=00000558 duration_ms=7530',
                       '[psxes] ORIGINAL id=00112233','[stream] ORIGINAL id=F0F0F0F0'],hist))
assert len(avisos)==2 and 'Discovery' in avisos[0] and '7.53' in avisos[0] and '00112233' in avisos[1]
# Una oferta no implica que se eligiera ni que el usuario oyera el diálogo.
m=dict(h,consultas=dict(referencias=[dict(frecuencia=14112,packed=0x0409385c,call=0x6b76e,modos=['o'])]))
registro=[
'GC_CODEC_SELECTED seq=7 epoch=2 dvd=2 actor=80FDDFA0 packed=0409385C block=009385C0',
'GC_CODEC_MAIN seq=9 epoch=2 dvd=2 selection_seq=7 actor=80FDDFA0 packed=0409385C block=009385C0',
'GC_STATE_VALUE seq=9 epoch=2 key=118015DE address=800015DE value=215 width=2',
'GC_STATE_VALUE seq=9 epoch=2 key=1406005D address=8000005D value=1 width=1',
'GC_STATE_VALUE seq=9 epoch=2 key=1406008E address=8000008E value=0 width=1',
'GC_STATE_END seq=9 epoch=2 count=15']
t=list(traducir(registro,m))
assert len(t)==2 and '06B76E' in t[0] and 'Fase PAL 215' in t[1] and 'pendiente' in t[1]
for viejo,nuevo in [('epoch=2','epoch=3'),('seq=7','seq=8'),('dvd=2','dvd=1'),('80FDDFA0','80FDDFA4'),('0409385C','0409385D')]:
 assert not any('06B76E' in x for x in traducir([registro[0].replace(viejo,nuevo),*registro[1:]],m))
assert not any('06B76E' in x for x in traducir([registro[0],'GC_STATE_INVALIDATE reason=load_state',*registro[1:]],m))
assert sum('06B76E' in x for x in traducir(registro+registro[1:],m))==1
mensajes=list(traducir(['[  300.242 psxes ] ORIGINAL id=00112233','[  900.534 demodirect] CLOSE DVD2 id=000007 frames=8000/32000 reason=destroy','NO VALID WAV 000007; original'],m))
assert len(mensajes)==3 and '00112233' in mensajes[0] and '0.750' in mensajes[1] and 'DVD' in mensajes[2]

def probar_lanzador():
    """Comprueba cmd.exe y el informe en una instalación temporal sin iniciar el juego."""
    import io
    from contextlib import redirect_stdout
    from pathlib import PureWindowsPath
    from unittest.mock import patch
    import registro as modulo

    class RutaWindows(PureWindowsPath):
        def is_file(self):
            return self==RutaWindows(r'C:\Windows\System32\cmd.exe')

    with patch.object(modulo,'Path',RutaWindows):
        for env in ({'SYSTEMROOT':r'C:\Windows'},{'SystemRoot':r'C:\Windows'},
                    {'WiNdIr':r'C:\Windows'},{'CoMsPeC':r'C:\Windows\system32\CMD.EXE'}):
            assert modulo.localizar_cmd(env)==RutaWindows(r'C:\Windows\System32\cmd.exe')
        for env in ({},{'COMSPEC':'cmd.exe'},{'COMSPEC':r'C:\Windows\System32\other.exe'},{'SYSTEMROOT':'.'}):
            assert modulo.localizar_cmd(env) is None

    with tempfile.TemporaryDirectory(prefix='mgs spa con ñ ') as tmp:
        base=Path(tmp).resolve()
        (base/'Juego').mkdir()
        (base/'herramientas').mkdir()
        (base/'HISTORIA.json').write_text('{"enlaces_cine":[]}',encoding='utf8')
        win=base/'Windows de prueba'
        cmd=win/'System32/cmd.exe'
        cmd.parent.mkdir(parents=True)
        cmd.touch()
        opciones=[{'SYSTEMROOT':str(win)}, {'SystemRoot':str(win)}, {'WINDIR':str(win)},
                  {'COMSPEC':str(cmd)}, {'SYSTEMROOT':str(win/'ausente'),'ComSpec':str(cmd)},
                  {'systemroot':str(win)}]
        previas=set()
        def lanzar(args,cwd,env):
            assert args==[str(cmd),'/d','/c','JUGAR_MIXTO.cmd' if i%2==0 else 'JUGAR.cmd','registro'] and cwd==base
            assert 'R2_LOG_STDERR' not in env and env['PRUEBA_ENTORNO']=='conservado'
            sesion=(cwd/'Juego'/env['R2_LOG_DIR']).resolve()
            assert sesion.parent==base/'Registro' and sesion.is_dir()
            (sesion/'mgs_snakes_0001.log').write_text(
                '[psxes] ORIGINAL id=00112233\n[psxes] PLAY id=00008AB8 CD1 duration_ms=1790 AX\n',encoding='utf8')
            return salida_juego
        with patch.object(modulo,'__file__',str(base/'herramientas/registro.py')), \
             patch.object(modulo.subprocess,'call',side_effect=lanzar) as proceso, \
             redirect_stdout(io.StringIO()) as mensajes:
            for i,op in enumerate(opciones,1):
                salida_juego=9 if i==len(opciones) else 0
                entorno=dict(op,R2_LOG_STDERR='1',R2_LOG_DIR='no_usar',PRUEBA_ENTORNO='conservado')
                with patch.object(modulo.os,'environ',entorno):
                    rc=modulo.main(mixto=i%2==0)
                assert rc==salida_juego and proceso.call_count==i
                assert entorno['R2_LOG_DIR']=='no_usar' and entorno['R2_LOG_STDERR']=='1'
                informes=set(base.glob('Registro/*/PARTIDA.txt'))
                nuevo,=informes-previas
                previas=informes
                s=nuevo.read_text('utf-8-sig')
                assert 'GameCube para la petición 00112233' in s and '00008AB8 de PSX' in s
                assert ('código 9' in s)==bool(salida_juego)
            with patch.object(modulo.os,'environ',{}):
                rc=modulo.main()
            assert rc==1 and 'cmd.exe' in mensajes.getvalue() and proceso.call_count==len(opciones)
            assert len(list((base/'Registro').iterdir()))==len(opciones)
    print('Lanzador OK · 8 rutas Windows, 6 inicios simulados y entorno sin cmd.exe')

if __name__=='__main__':probar_lanzador()

def fase_prueba(n):
 return f'GC_STATE_VALUE seq=2 epoch=1 key=118015DE address=800015DE value={n} width=2'
assert len(list(traducir([fase_prueba(162),fase_prueba(162),fase_prueba(165),fase_prueba(180)],h)))==2
assert len(list(traducir([fase_prueba(162),'GC_STATE_INVALIDATE',fase_prueba(162)],h)))==2
