"""Ambiente de ocho voces de Liquid. Solo espera PCM mono s16le a 32 kHz."""
from array import array
import math
import sys


def pareja_voz(pcm, lado, longitud, escena):
    if sys.byteorder != 'little' or lado not in ('l','r') or escena not in ('eco','sala'):
        raise ValueError('Configuración de voz estéreo no válida')
    voz = array('h',pcm)
    if len(voz)>longitud:
        raise ValueError('La voz supera la duración de la pista estéreo')
    # La señal directa se conserva en el centro. Solo varían las reflexiones.
    out = list(map(float,voz))+[0.]*(longitud-len(voz))
    if escena=='eco':
        # Retardos de las dos primeras reflexiones medidos en los canales PAL.
        t = 26131 if lado=='l' else 17770
        for num,g in enumerate((0.44,0.115,0.031,0.007),1):
            desfase = num*t
            for i in range(min(len(voz),longitud-desfase)):
                out[i+desfase] += voz[i]*g
    else:
        # Red de Schroeder con absorción de agudos y difusión diferente por canal.
        mezcla = [0.]*longitud
        for retardo in (1109,1249,1319,1453,1597,1667,1783,1907):
            n = retardo + (0 if lado=='l' else 29)
            realimentacion = 10.**(-3*n/(32000*2.85))
            linea = [0.]*n
            salida = 0.
            for i in range(longitud-n):
                j=i%n
                salida = linea[j]*.79 + salida*.21
                valor = (voz[i] if i<len(voz) else 0.) + realimentacion*salida
                linea[j]=valor
                mezcla[i+n]+=valor
        for delay in (383,257,163):
            paso=delay+(0 if lado=='l' else 18)
            linea=[0.]*paso
            for i,v in enumerate(mezcla):
                j=i%paso
                y=linea[j]-.52*v
                linea[j]=v+.52*y
                mezcla[i]=y
        for i,v in enumerate(mezcla):
            out[i]+=v*.078
    # Limitador suave solo en la parte superior para impedir desbordamientos.
    def limite(x):
        if abs(x)<=25200:return round(x)
        return round(math.copysign(25200+5400*math.tanh((abs(x)-25200)/5400),x))
    return array('h',map(limite,out)).tobytes()
