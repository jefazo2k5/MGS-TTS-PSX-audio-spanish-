"""Visor sin conexión y referencia de las operaciones aplicadas al instalar."""
import json,csv,os,shutil
from pathlib import Path
from urllib.parse import quote
import demo,visor_demo

def adaptar_1x(f,extra):
    if len(extra['bloques'])!=len(f['bloques']):raise ValueError('Registro a 1× incompleto.')
    for b,x in zip(f['bloques'],extra['bloques']):
        if x['estado']!='INSERTADA':
            b.update(accion='Fondo',motivo=x['motivo'],aviso_sync='',metodo='')
            b.pop('receta',None)
            continue
        a,z=x['salida_f']
        aviso='Revisar el inicio o final de la réplica.' if max(abs(x['desfase_inicio_ms']),abs(x['desfase_fin_ms']))>=130 else ''
        b.update(inicio_es=a/44100,fin_es=z/44100,metodo='Habla a 1×',aviso_sync=aviso)
        marcas=b['receta']['detalle']['palabras_es']
        if len(x['palabras'])!=len(marcas):raise ValueError('Número de marcas 1× inesperado')
        for p,w in zip(marcas,x['palabras']):
            ini,fin=w['salida_f']
            p.update(salida_inicio_f=ini,salida_fin_f=fin,desfase_ms=w.get('desfase_ms'))
    return f

def crear(raiz,local,plan):
    revision=local/'Revision_DEMO'
    revision.mkdir(exist_ok=True,parents=True)
    fijo=plan['modo']=='1x'
    def datos():
        for s in plan['escenas']:
            dvd='DVD'+str(s['dvd']);i=s['id']
            carpeta=raiz/'Edicion'/dvd/i
            f=demo.readj(carpeta/'Receta.json')
            f['archivo']=quote(s['archivo'],safe='/')
            f['n']=s['n']
            if s['accion']!='automatica':
                nota={'inyectada':'Se conserva el audio diferente que ya contiene el DVD.',
                      'personal':'Se ha dado prioridad a la mezcla personal de la carpeta DEMOS.',
                      'nativa':f.get('motivo','Audio original.')}.get(s['accion'],'Audio del DVD.')
                f.update(modo='original',motivo=nota,etiqueta='Personal' if s['accion']=='personal' else 'Audio del DVD')
                if s['accion']!='nativa':f['bloques']=[]
            else:
                destino=revision/dvd/i
                destino.mkdir(exist_ok=True,parents=True)
                archivos=['Guion_GC.csv','Receta.json','Procesos_palabras.csv','Tramos.csv','Montaje.csv']
                if fijo:
                    una=raiz/'Edicion_1x'/dvd/i
                    adaptar_1x(f,demo.readj(una/'Receta_1x.json'))
                    archivos=['Guion_GC.csv']
                    for n in ('Receta_1x.json','Palabras_1x.csv','Pausas_1x.csv'):
                        shutil.copyfile(una/n,destino/n)
                for n in archivos:shutil.copyfile(carpeta/n,destino/n)
                (destino/'Separacion.json').write_text(json.dumps(s['separacion'],ensure_ascii=False,indent=2),encoding='utf8')
                f['etiqueta']='PSX a 1×' if fijo else 'PSX con ajuste'
            yield f
    visor_demo.generar(local,datos())
    for n in (['Pendientes_1x.csv','Montaje_1x.csv'] if fijo else ['Pendientes.csv','Avisos.csv','Ajustes.csv']):
        shutil.copyfile(raiz/n,revision/n)
    (revision/'LEEME.txt').write_text('Este registro describe el montaje inicial. Abre Escuchar.html en la carpeta de instalación.\nResumen.csv indica por ID las mezclas que se activaron al instalar.\nLos listados de pendientes y ajustes son los de la receta base. En las tomas personales o integradas en el disco no se aplican.\nLas parejas de palabras son referencias temporales y sus tiempos de salida son estimaciones. Los sufijos _f cuentan muestras por canal a 44.100 Hz.\nLas recetas de corte conservan los datos históricos de la mezcla anterior. Los niveles efectivos de esta edición están en Separacion.json. La base no se atenúa por frase. El limitador actúa solo en los picos.\nLos cambios hechos después con ACTUALIZAR_DEMOS.cmd pueden dejar desactualizado el visor.\n',encoding='utf-8-sig')
