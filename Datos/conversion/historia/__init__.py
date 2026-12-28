from reglas.reglas import _table
from .gcl import *
def command_at(raw,bounds,k):
    return raw[slice(*bounds[k])]
def sustituir(raw,proc_id,edits):
    q,b=_table(raw);original=command_at(raw,b,proc_id)
    body=Body(original)
    jobs={}
    for pos,pre,post in edits:
        need(body.bytes(pos)==pre and pos not in jobs,'Orden PAL no reconocida')
        jobs[pos]=post
    after=body.change(jobs)
    # La inversa utiliza las posiciones estructurales de la salida, sin
    # buscar firmas ambiguas en el recurso comprimido.
    def path(src,u):
        parents=src.by[u][4]+(u,)
        return [src.kids[a].index(v) for a,v in zip(parents,parents[1:])]
    check=Body(after);undo={}
    for pos,pre,post in edits:
        dest=0
        for i in path(body,pos):dest=check.kids[dest][i]
        need(check.bytes(dest)==post,'Desvío al reconstruir la decisión')
        undo[dest]=pre
    need(check.change(undo)==original,'No se recupera el cuerpo PAL original')
    return edit_main(raw,after) if proc_id=='main' else edit_procedure(raw,proc_id,after)
