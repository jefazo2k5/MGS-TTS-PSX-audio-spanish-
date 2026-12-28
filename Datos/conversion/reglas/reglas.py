"""Compila las reglas de PSX comunes a varias salas en el GCL PAL del usuario."""
from __future__ import annotations
from functools import lru_cache
import json, struct
from hashlib import sha256
from pathlib import Path
from Narrativa_S22 import gcl_principal as g,stage_full as sf
from Narrativa_S22.darpa_stage_patch import sha,need,container,command
def _table(raw):
    q=sf.parse_gcx_payload(raw)
    table={r['hash'][-6:]:q['code_offset']+r['offset'] for r in q['procedure_table']}
    need(len(table)==q['procedures'] and len(set(table.values()))==len(table),'Procedimientos ambiguos')
    ordered=sorted([(i,k) for k,i in table.items()])
    split=[i for i,k in ordered[1:]]+[q['main_length_offset']]
    bounds={k:(off,end) for (off,k),end in zip(ordered,split)}
    bounds['main']=(q['main_offset'],q['trailing_offset'])
    return q,bounds

