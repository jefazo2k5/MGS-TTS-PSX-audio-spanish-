"""Static GCL main-body reader. Based on the supplied S17 token layout.

This indexes bytes and references, never runs scripts or authorizes playback.
Opaque argument payloads are retained and explicitly reported. In particular,
some commands store binary arrays that are not a nested sequence of GCL tokens.
"""
from __future__ import annotations

import collections
import hashlib

RADIO_HASH = bytes.fromhex('cbcb4a')
EVAL_COMMAND = bytes.fromhex('c92b08')
IF_COMMAND = bytes.fromhex('860d00')


class ParseError(ValueError):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ParseError(message)


def token(data, offset, end):
    require(0 <= offset < end <= len(data), 'Token fuera de límites')
    tag = data[offset]
    high, low = tag >> 4, tag & 15
    start = offset + 1
    if high == 4 or high >= 10:
        stop = start
    elif 3 <= high <= 8:
        extra = max(0, low - 12)
        require(start + extra <= end, 'Longitud de token truncada')
        length = low if not extra else int.from_bytes(data[start:start+extra], 'little')
        start += extra
        stop = start + length
    elif high in (1, 2):
        stop = start + (3 if high == 1 else 4)
    elif tag == 7:
        require(start < end, 'Cadena truncada')
        stop = start + 1 + data[start]
        start += 1
    elif tag == 14:
        stop = start + 2
    elif high == 0:
        widths = {0:0, 1:2, 2:1, 3:1, 4:1, 6:3, 8:3, 9:4, 10:4, 13:4}
        require(tag in widths, f'Tipo de token desconocido: {tag:02x}')
        stop = start + widths[tag]
    else:
        raise ParseError(f'Tipo de token desconocido: {tag:02x}')
    require(offset < start <= stop <= end,
            f'Token {tag:02x} fuera de su contenedor en 0x{offset:x}')
    return tag, start, stop


def command_args(data, start, end):
    require(start + 3 < end, 'Cabecera de comando truncada')
    pos = start + 3
    size = 1 if data[pos] < 128 else 2 if data[pos] < 192 else 3
    require(pos + size <= end, 'Campo de argumentos truncado')
    return pos + size


def nodes(data):
    """Return structurally parsed nodes plus explicitly opaque command spans.

    A malformed outer block is fatal. For a command with opaque binary
    arguments, the complete command span remains accounted for, while none of
    its partial children are used. A radio signature inside such a span makes
    the analysis incomplete, rather than silently dropping a possible call.
    """
    opaque = []

    def walk(begin, end, parents=(), depth=0):
        require(depth < 128, 'Anidamiento excesivo')
        result = []
        pos = begin
        while pos < end:
            tag, start, stop = token(data, pos, end)
            node = (pos, tag, start, stop, parents)
            result.append(node)
            high = tag >> 4
            if high in (5, 7, 8):
                child = start + {5:1, 7:3, 8:0}[high]
                require(child <= stop, 'Cabecera de bloque truncada')
                result.extend(walk(child, stop, parents+(pos,), depth+1))
            elif high == 6:
                child = command_args(data, start, stop)
                before = len(opaque)
                try:
                    sub = walk(child, stop, parents+(pos,), depth+1)
                except ParseError as exc:
                    del opaque[before:]
                    body = data[child:stop]
                    opaque.append({'offset':pos, 'end':stop,
                                   'command':data[start:start+3].hex(),
                                   'sha256':sha(data[pos:stop]),
                                   'possible_radio':b'\x06'+RADIO_HASH in body,
                                   'reason':str(exc)})
                else:
                    result.extend(sub)
            pos = stop
        return result

    parsed = walk(0, len(data)) if data else []
    return parsed, opaque


def radio_references(data, valid_blocks):
    """Decode literal radio options and preserve ancestor conditions as bytes."""
    parsed, opaque = nodes(data)
    children = collections.defaultdict(list)
    bypos = {}
    for node in parsed:
        children[node[4]].append(node)
        bypos[node[0]] = node
    references, unresolved = [], []
    for pos, tag, start, end, parents in parsed:
        if tag >> 4 != 6 or data[start:start+3] != EVAL_COMMAND:
            continue
        args_start = command_args(data, start, end)
        if data[args_start:args_start+4] != b'\x06'+RADIO_HASH:
            continue
        for oi, ot, ox, oj, op in children[parents+(pos,)]:
            if ot >> 4 != 5:
                continue
            key = chr(data[ox])
            args = children[op+(oi,)]
            if key in 'boc':
                # Literal targets must be positively accounted for. A dynamic
                # expression without any 0x0A token used to disappear silently.
                first = 1 if key == 'o' else 0
                bound = set()
                for ai in range(first, len(args)-1):
                    if args[ai][1] == 1 and args[ai+1][1] == 10:
                        bound.update((ai, ai+1))
                dynamic = []
                for ai, arg in enumerate(args):
                    if ai in bound:
                        continue
                    atag = arg[1]
                    # Packed small constants, compact selectors and an optional
                    # literal callback (0x08) are observed in the real D1 data.
                    if atag >> 4 >= 10 or atag >> 4 == 4 or atag == 8:
                        continue
                    dynamic.append(arg[0])
                if not bound or dynamic:
                    unresolved.append({'command':pos, 'option':oi, 'kind':key,
                                       'reason':'opcion_radio_no_literal',
                                       'operand_offsets':dynamic})
            for k, (vi, vt, vx, vj, vp) in enumerate(args):
                if vt != 10:
                    continue
                packed = int.from_bytes(data[vx:vj], 'little')
                block = (packed & 0xFFFFFF) * 16
                if k == 0 or args[k-1][1] != 1:
                    unresolved.append({'command':pos, 'option':oi, 'kind':key,
                                       'packed':packed, 'reason':'frecuencia_no_literal'})
                    continue
                previous = args[k-1]
                frequency = int.from_bytes(data[previous[2]:previous[3]], 'little')
                if block not in valid_blocks:
                    unresolved.append({'command':pos, 'option':oi, 'kind':key,
                                       'packed':packed, 'block':hex(block),
                                       'reason':'bloque_ausente_indice_codec'})
                    continue
                conditions = []
                for pi, ancestor in enumerate(parents):
                    node = bypos[ancestor]
                    if node[1] >> 4 != 6 or data[node[2]:node[2]+3] != IF_COMMAND:
                        continue
                    exprs = [{'offset':n[0], 'hash':sha(data[n[0]:n[3]]),
                              'raw':data[n[0]:n[3]].hex()}
                             for n in children[node[4]+(ancestor,)] if n[1] >> 4 == 3]
                    conditions.append({'if_offset':ancestor,
                                       'branch_container':parents[pi+1] if pi+1<len(parents) else pos,
                                       'expressions':exprs})
                references.append({'command':pos, 'option':oi, 'kind':key,
                                   'operand':vi,
                                   'frequency':frequency, 'block':hex(block),
                                   'packed_high':packed >> 24, 'packed':packed,
                                   'conditions':conditions,
                                   'command_hex':data[pos:end].hex(),
                                   'option_hex':data[oi:oj].hex(),
                                   'command_sha256':sha(data[pos:end]),
                                   'option_sha256':sha(data[oi:oj]),
                                   'context':[[p,data[p:p+6].hex()] for p in parents]})
    return {'references':references, 'opaque_commands':opaque,
            'unresolved':unresolved,
            'complete_radio_index':not unresolved and not any(o['possible_radio'] for o in opaque),
            'semantic_execution_verified':False}
