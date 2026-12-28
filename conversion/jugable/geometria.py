import struct
def comprobar(ok,msg):
    if not ok: raise ValueError(msg)
def celdas(datos):
    u=struct.unpack_from
    ver,n=u('>HH',datos)
    base=u('>I',datos,60)[0]
    comprobar(ver==5 and base+n*92<=len(datos),'Versión o directorio incorrectos')
    for capa in range(n):
        pos=base+92*capa
        paso=u('>III',datos,pos+64)
        a,b,c,cuenta,total,inicio=u('>BBBxHHI',datos,pos+76)
        comprobar(a*b*c==cuenta==total and inicio+52*cuenta<=len(datos),'Rejilla incorrecta')
        for j in range(cuenta):
            off=inicio+52*j
            x,z,y,_,_,_,_,_,_,num,idx,*tabla=u('>iiiII6H5I',datos,off)
            comprobar(idx==j and tabla[-1]%4==0 and tabla[-1]+20*num<=len(datos),'Subtabla de eventos truncada')
            yield capa,j,off,(x,y,z),paso,tabla[-1],num

