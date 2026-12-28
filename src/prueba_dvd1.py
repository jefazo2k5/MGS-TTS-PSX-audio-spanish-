"""DVD1 con DEMO original o sustituida. No requiere imágenes de juego."""
from pathlib import Path
import tempfile,hashlib,struct,wave
from unittest.mock import patch
import demo
from prueba_dvd2 import img,demo_data,ps,ff,update,dd

def prueba(root):
    def tono(ms,ch='stereo'):
        return ff(['-f','lavfi','-i','anullsrc=r=44100:cl='+ch,'-t',str(ms/1000),
                   '-c:a','libvorbis','-f','ogg','pipe:1'])
    def disco(audio):
        im=img(audio)
        im[6]=0
        archivo.write_bytes(im)
    archivo=root/'Copia DVD1.iso'
    pat=tono(750)
    org=tono(1000)
    key='000003';song='demo_'+key+'.wav'
    plantilla=dict(id=key,container_offset=6144,entry_size=len(demo_data(org)),
                    first_payload=6144+80,bytes=len(org),sha256=demo.sha(org),
                    duration=1,rate=44100,channels=2)
    assert len(demo_data(org))==len(demo_data(pat))
    with patch.dict(demo.CAT,rows=[plantilla],demo_size=6144+len(demo_data(org)),vox_entries=[]):
        disco(org)
        firm,info=demo.make_signatures(archivo)
        assert not info['modified_demo'] and info['signatures']==1
        disco(pat)
        antes=archivo.read_bytes()
        firm2,info2=demo.make_signatures(archivo)
        assert firm!=firm2 and info2['modified_demo'][key]['sha256']==demo.sha(pat)
        assert info2['modified_demo'][key]['frames']==24000 and archivo.read_bytes()==antes
        folder=root/'DEMOS/DVD1'
        folder.mkdir(parents=True)
        v1=root/'Juego/user/demo_audio/DVD1'
        ps.jwrite(v1/'firmas.json',info2)
        (v1/'signatures.bin').write_bytes(firm2)
        v2=v1.parent/'DVD2';iso2=root/'Copia DVD2.iso';vox=root/'vox.dat'
        iso2.write_bytes(img(org));vox.write_bytes(bytes(1024))
        dd.preparar(iso2,vox,v2)
        update(folder.parent,root)
        assert not (v1/'WAV'/song).exists() and not (v2/'WAV'/song).exists()
        (folder/song).write_bytes(ps.wav(bytes(1000*4),32000,2))
        update(folder.parent,root)
        with wave.open(str(v1/'WAV'/song)) as f:assert f.getnframes()==24000
        assert not (v2/'WAV'/song).exists()
        damaged=bytearray(antes);damaged[damaged.index(b'OggS')+27]^=1
        archivo.write_bytes(damaged)
        try:demo.make_signatures(archivo)
        except ValueError:pass
        else:raise AssertionError('Flujo incorrecto aceptado')
        print('DVD1 original, inyectado, conservación y CRC correctos')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:prueba(Path(td))
