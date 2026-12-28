"""Verifica los cuatro cambios locales del códec, además del archivo PAL base."""
import hashlib
def verificar(datos,user,base,historia=None):
    def need(ok):
        if not ok:raise ValueError('No se pudo verificar el CODEC, sus cambios de guion o las voces de la celda y el ascensor')
    def sha(b):return hashlib.sha256(b).hexdigest()
    d=user/'mods/SpanishCodec_ES/shared'
    codec=bytearray((d/'codec.dat').read_bytes())
    if historia is not None:
        import zlib
        from array import array
        ascensor=historia['ascensor'];radio=historia['radio_juego']
        need(ascensor['ok'] and sha(codec)==ascensor['sha256_despues'])
        need(radio['despues']==ascensor['sha256_antes'] and radio['antes']==datos['sha256_despues'])
        need(len(radio['cambios'])==75)
        versiones={}
        for x in radio['cambios']:
            k=x['inicio'],x['fin']
            need(0<=k[0]<k[1]<=len(codec))
            primero,ultimo=versiones.get(k,(x['antes'],x['antes']))
            need(ultimo==x['antes'])
            versiones[k]=(primero,x['despues'])
        need(len(versiones)==len({x['packed'] for x in radio['cambios']}))
        from mei_cabecera import verificar as verificar_mei
        verificar_mei(user,radio['cambios'])
        from campbell_cabecera import PISTAS
        pistas={}
        with (d/'vox.dat').open('rb') as f:
            for x in radio['cambios']:
                for p in x.get('pistas',[]):
                    k=p['sector_gc']
                    need(pistas.setdefault(k,p)==p)
                    need(p['inicio']==k*2048 and p['longitud']>0)
                    need(sha((user/'psx_audio'/p['wav']).read_bytes())==p['sha256_wav'])
                    f.seek(p['inicio'])
                    need(sha(f.read(p['longitud']))==p['sha256_tramo'])
        need(set(pistas)==set(PISTAS)|{0x68d0,0x68d8,0x68e0,0x68e8,0xa025,0xa02b,0xa155,0x8f54,0x95b0,0xb561,0xb56a,0xb56f})
        for (i,j),(_,ultimo) in versiones.items():
            need(sha(codec[i:j])==ultimo)
        z=zlib.decompressobj()
        xor=z.decompress((user.parents[1]/'CambiosRadio.bin').read_bytes(),len(codec)+1)
        need(z.eof and len(xor)==len(codec) and not z.unused_data)
        codec=bytearray(array('Q',(x^y for x,y in zip(memoryview(codec).cast('Q'),memoryview(xor).cast('Q')))).tobytes())
        for (i,j),(primero,_) in versiones.items():
            need(sha(codec[i:j])==primero)
        with (d/'vox.dat').open('rb') as f:
            [pista]=ascensor['pistas']
            comprobar_tiempos(d/'vox.dat',list(pistas.values())+[pista],
                                sincronizado='labios' in historia)
            need(pista['sector_gc']==0x4090 and pista['inicio']==0x4090*2048)
            need(sha((user/'psx_audio'/pista['wav']).read_bytes())==pista['sha256_wav'])
            f.seek(pista['inicio'])
            need(sha(f.read(pista['longitud']))==pista['sha256_tramo'])
    need(datos['ok'] and sha(codec)==datos['sha256_despues'])
    esperado={0x3e31c0:(0x19be,0x1980),0x3cf5fc:(0x19be,0x1980),0x3d0abe:(0x194d,0x1970),0x3d0aed:(0x194d,0x1970)}
    need(len(datos['cambios'])==4 and {r['offset']:(r['antes'],r['despues']) for r in datos['cambios']}==esperado)
    for pos,(original,activo) in esperado.items():
        need(codec[pos:pos+4]==activo.to_bytes(4,'little'))
        codec[pos:pos+4]=original.to_bytes(4,'little')
    need(sha(codec)==datos['sha256_antes']==base)
    need({p['sector_gc'] for p in datos['pistas']}=={0x1970,0x1980})
    with (d/'vox.dat').open('rb') as f:
        for pista in datos['pistas']:
            need(pista['inicio']==pista['sector_gc']*2048)
            need(sha((user/'psx_audio'/pista['wav']).read_bytes())==pista['sha256_wav'])
            f.seek(pista['inicio'])
            need(sha(f.read(pista['longitud']))==pista['sha256_tramo'])

def comprobar_tiempos(vox,pistas,*,sincronizado=False):
    """Releer por separado el reloj español, los demás idiomas y las entradas de boca."""
    import struct
    def check(v):
        if not v:raise ValueError('Marcas de subtítulo o boca distintas del CD')
    check(len(pistas)==21 and sum(p['paginas'] for p in pistas)==42)
    with vox.open('rb') as f:
        for p in pistas:
            marcas=p['tiempos_psx']
            check(0<len(marcas)==p['paginas'])
            loc=list(dict.fromkeys(x[2] for x in marcas))
            f.seek(p['inicio']);raw=f.read(p['longitud'])
            i=0;idiomas=[];bocas=0
            while i<len(raw):
                tipo,n,_,_=struct.unpack_from('>4I',raw,i)
                check(n>=16 and not n%16 and i+n<=len(raw))
                b=raw[i+16:i+n]
                if tipo&65535==6:
                    check(struct.unpack_from('<I',b)[0]==20*len(marcas))
                    for j,(a,t,v) in enumerate(marcas):
                        check(a>=0 and t>0 and (a+t)*882<=p['muestras']+882)
                        if p['sector_gc']==0x68e8:v=0
                        check(struct.unpack_from('<5I',b,4+j*20)==(12*a,12*(a+t),v,20,0))
                    idiomas.append(tipo>>16)
                if tipo==7:
                    bocas+=1
                    fin=struct.unpack_from('<I',b)[0]
                    inicio,limite,h,o,k=struct.unpack_from('>IIHHI',b,4)
                    check(h==16 and k==fin==o+20*len(marcas) and 4+fin<=len(b))
                    for j,v in enumerate(loc):
                        check(struct.unpack_from('>BH',b,20+3*j)==(33+j,v&65535))
                    # Las páginas conservan las marcas iniciales de la conversión.
                    # Solo los gestos de las pistas habladas usan el reloj final.
                    ajustada=sincronizado and p['sector_gc'] not in (0x68e8,0xa025,0xb56f)
                    g=20+3*len(loc)
                    pulsos=0
                    while g<4+o:
                        z=b[g];g+=1
                        if z==0:
                            check(not any(b[g:4+o]))
                            break
                        if z==16:
                            check(g<4+o)
                            pulsos+=b[g];g+=1
                        elif ajustada and 0x50<=z<=0x54:
                            check(g+2<=4+o)
                            pulsos+=int.from_bytes(b[g:g+2],'big');g+=2
                        elif 128<=z<208:pulsos+=z&15
                        else:check(65<=z<65+len(loc))
                    bordes=[]
                    for j,(a,t,v) in enumerate(marcas):
                        paso,x,duracion,z,w=struct.unpack_from('>5I',b,4+o+j*20)
                        check((paso,z,w)==(20 if j+1<len(marcas) else 0,0,0) and duracion>0)
                        for ps,pal in ((a,x),(a+t,x+duracion)):
                            check(abs(882*ps-1024*pal)<=512)
                        if j==0:check(inicio==(0 if ajustada else x))
                        bordes.append(x+duracion)
                    if ajustada:
                        check(limite==max(pulsos,max(bordes)-1))
                    else:
                        check(limite==max(pulsos+1,max(bordes)))
                i+=n
            check(tipo==240 and bocas==1 and idiomas==[1,3,2,4,5,7])
