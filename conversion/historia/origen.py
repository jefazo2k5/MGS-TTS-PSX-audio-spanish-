"""Perfil de decisiones extraído del guion de campaña, no del selector de demos."""
import json,sys
from pathlib import Path
from psx import gcx_psx as p
from Narrativa_S22.darpa_stage_patch import need
from functools import lru_cache

PROG='1100000a'
ELECCION='1403005c'
def stages(s):
    return ['demo'+s[:2]+letter for letter in s[2:]]
def items(block,prior=()):
    for x in block['commands']:
        yield x,prior
        if x['cmd']=='if':
            prev=[]
            for arm in x['branches']:
                cond=arm.get('test',{}).get('hex')
                yield from items(arm,prior+tuple(prev)+(((cond,True),) if cond else ()))
                if cond:prev.append((cond,False))
        for v in [x.get('args',[])]+list(x.get('options',{}).values()):
            for piece in v:
                if isinstance(piece,dict) and 'commands' in piece:yield from items(piece,prior)
def vars_of(t):
    if type(t)==dict:return {t.get('var','?')}
    if type(t)==int:return set()
    return vars_of(t[1])|vars_of(t[2])
def tests(guards,prog,rama=0):
    st={PROG:prog,ELECCION:rama}
    for expr,expected in guards:
        tree=p.decode_expr(expr)
        if vars_of(tree)-set(st):
            # Rechazar si una variable no mapeada puede afectar a la decisión.
            if not any(t in expr for t in (PROG,ELECCION)):raise ValueError('Guarda externa sin equivalencia')
            def reduce(t):
                if not(vars_of(t)-set(st)):return bool(p.calc(t,st))
                if type(t)!=list:return None
                op,a,b=t;left,right=reduce(a),reduce(b)
                if op=='&&' and False in (left,right):return False
                if op=='||' and True in (left,right):return True
            result=reduce(tree)
            if result is None:raise ValueError('Condición PSX ambigua')
        else:result=bool(p.calc(tree,st))
        if result!=expected:return False
    return True
