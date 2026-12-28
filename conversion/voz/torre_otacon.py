"""Verifica los dos accesos de Otacon al mismo diálogo sin inventar el disparador secundario."""
from historia.gcl import block,command,formula,g,need,option,proc
from psx import gcx_psx as p
from .guion import abrir

def verificar(radios,origen,pal,bloque,voz):
    # La orden de PSX contiene dos grupos ELSE físicamente separados. No
    # basta con que reproduzcan las mismas voces. Se comprueba cada grupo
    # completo y que el cambio de estado ocurra solo en la primera rama.
    need(len(origen)==21 and len(pal)==19,'Cambió el aviso de la torre de Otacon')
    sitios=(0x6bd13,0x6c4ff)
    puerta=(['!',0,{'var':'14020203'}],False)
    repeticion=['!',0,{'var':'140101fe'}]
    for cd in (1,2):
        datos=radios[cd]
        need(datos.count(bytes.fromhex('14020203'))==1 and
             datos[0x6b8bd:0x6b8c1]==bytes.fromhex('14020203'),
             'Otra referencia a la marca secundaria de Otacon')
        def grupo(inicio):
            fin=inicio+1+int.from_bytes(datos[inicio+1:inicio+3],'big')
            need(datos[inicio-2:inicio+1]==b'\xff\x11\x80' and fin-inicio==391 and
                 datos[fin-1]==0,'Alternativa de torre sin delimitar')
            return datos[inicio:fin]
        a,b=map(grupo,sitios)
        need(a==b and a[:7]==bytes.fromhex('800186ff100181') and
             p.decode_expr(a[7:19].hex())==repeticion,'Las alternativas de la torre difieren')
        # La primera voz va seguida de la marca y la segunda acaba sin escribir.
        def fin(i):return i+2+int.from_bytes(a[i+2:i+4],'big')
        x=origen[9][0]-sitios[0];y=origen[10][0]-sitios[0]
        u=fin(x)
        need(x==22 and a[19:x]==b'\x80\x01\x1e' and
             a[u:u+4]==b'\xff\x40\x00\x0e' and
             p.decode_expr(a[u+4:fin(u)].hex())==['=',{'var':'140101fe'},1] and
             a[fin(u):y]==b'\0\xff\x11\x80\0\x50' and
             a[fin(y):]==bytes(3),'La memoria de repetición de Otacon ha cambiado')
    # Traducción exacta del IF y del efecto al finalizar cada rama.
    marca='1406008e'
    test=formula(['!',0,marca])
    esperado=block(command(g.IF_COMMAND,[test,block(proc('252440'),formula(['=',marca,1]))],
                           [option('e',block(proc('dbc4e6')))]))
    tablas=abrir(bloque)[1]
    need(tablas.get('004ebd16')==esperado and
         tablas['00d1b71b'].count(proc('4ebd16'))==1,
         'Se ha perdido el selector de repetición PAL de la torre')
    for j in (0,1):
        a,b=origen[9+j],origen[19+j]
        v=pal[9+j]
        need(b[0]-a[0]==sitios[1]-sitios[0] and a[1]==b[1] and
             a[2][-1]==b[2][-1]==(repeticion,j==0) and b[2][-2]==puerta and
             a[2][1]==(puerta[0],True) and a[2][0]==b[2][0] and
             v[2][-1]==(test.hex(),j==0) and v[1]==('252440','dbc4e6')[j],
             'Ruta de Otacon distinta de la esperada')
        voz(b,v)
    return dict(bloques_psx=list(sitios),bytes_por_bloque=391,
                acceso_secundario='14020203',activacion_confirmada=False,
                repeticion_psx='140101fe',repeticion_pal=marca,
                voces_pal=[pal[k][0] for k in (9,10)],
                pares_psx=[[origen[i][0],origen[i+10][0]] for i in (9,10)])
