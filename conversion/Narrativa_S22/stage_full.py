#!/usr/bin/env python3
"""Lossless GCX resource extraction from the user's PAL STAGE archive.

Schema 2 keeps the entire resource extent recorded in the STAGE resource index:
procedure area, following LE main length/body, and any remaining resource bytes.
Only Python's standard library is used. Importing this module performs no I/O.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import tempfile
import zipfile
import zlib
from pathlib import Path

STAMP = bytes.fromhex("d9912240")
SCHEMA = 2
MAX_GROUP_BYTES = 128 * 1024 * 1024
MAX_STAGE_BYTES = 512 * 1024 * 1024
REFERENCES = {
    1: {"bytes": 198715392,
        "sha256": "918700e2f0b4a2bdbea4443ba65873c2592ec6b2f2ffe54208c7d8ae83ca654f",
        "origin": "DVD1/files/stage.dat in MGS_EVIDENCIA_PAL.zip"},
    2: {"bytes": 203001856,
        "sha256": "17d30c8e266dbf63b3988e5eeef455238772ec9219d39b10a6cd71b4d3798441",
        "origin": "declared whole-STAGE hash in the user's DVD2 schema-1 manifest"},
}


class FormatError(ValueError):
    """The supplied bytes do not satisfy the supported archive structure."""


def require(condition, message):
    if not condition:
        raise FormatError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _uint(data, offset, endian=">"):
    require(0 <= offset and offset + 4 <= len(data),
            f"Campo de longitud truncado en 0x{offset:X}")
    return struct.unpack_from(endian + "I", data, offset)[0]


def _aligned(value):
    return (value + 2047) // 2048 * 2048


def parse_gcx_payload(payload, raw_offset=0):
    """Validate one COMPLETE indexed GCX resource and return its layout.

    All offsets without the suffix ``_in_group`` are relative to ``payload``.
    ``main_offset`` addresses the main BODY, after its four-byte LE length.
    The resource tail is preserved, without assuming that it is zero padding.
    A schema-1 prefix ending after procedures is rejected as truncated.
    """
    require(isinstance(raw_offset, int) and raw_offset >= 0,
            "Offset de recurso inválido")
    require(len(payload) >= 20 and payload[:4] == STAMP,
            "Cabecera GCX ausente o truncada")
    pos = 4
    procedures = []
    while True:
        require(pos + 8 <= len(payload), "Tabla de procedimientos truncada")
        ident, offset = struct.unpack_from(">II", payload, pos)
        if ident == offset == 0:
            break
        require(ident != 0 and len(procedures) < 8192,
                "Entrada de procedimiento inválida")
        procedures.append({"hash": f"{ident:08x}", "offset": offset})
        pos += 8
    strings_length_offset = pos + 8
    strings_span = _uint(payload, strings_length_offset, "<")
    require(strings_span >= 4, "Longitud de tabla de cadenas inválida")
    code_length_offset = strings_length_offset + strings_span
    code_bytes = _uint(payload, code_length_offset, "<")
    code_offset = code_length_offset + 4
    main_length_offset = code_offset + code_bytes
    require(main_length_offset <= len(payload),
            "Área de procedimientos fuera del recurso")
    require(all(p["offset"] < code_bytes for p in procedures),
            "Offset de procedimiento fuera del área de código")
    require(main_length_offset + 4 <= len(payload),
            "Falta el campo de longitud del código principal: "
            "el recurso está recortado como el formato antiguo")
    main_length = _uint(payload, main_length_offset, "<")
    main_offset = main_length_offset + 4
    end = main_offset + main_length
    require(end <= len(payload), "Cuerpo principal truncado o longitud inválida")
    return {
        "procedures": len(procedures),
        "procedure_table": procedures,
        "strings_offset": strings_length_offset + 4,
        "strings_bytes": strings_span - 4,
        "code_offset": code_offset,
        "code_bytes": code_bytes,
        "code_sha256": sha256(payload[code_offset:main_length_offset]),
        "legacy_prefix_bytes": main_length_offset,
        "legacy_prefix_sha256": sha256(payload[:main_length_offset]),
        "main_length_offset": main_length_offset,
        "main_offset": main_offset,
        "main_offset_in_group": raw_offset + main_offset,
        "main_length": main_length,
        "main_sha256": sha256(payload[main_offset:end]),
        "trailing_offset": end,
        "trailing_bytes": len(payload) - end,
        "trailing_sha256": sha256(payload[end:]),
        "bytes": len(payload),
        "sha256": sha256(payload),
    }


def stage_index(data):
    """Return validated stage index rows without decompressing groups."""
    require(2048 <= len(data) <= MAX_STAGE_BYTES and len(data) % 2048 == 0,
            "Tamaño de STAGE inválido o archivo truncado")
    count = int.from_bytes(data[8:10], "big")
    require(0 < count <= 169 and 16 + count * 12 <= 2048,
            "Número de escenarios inválido")
    rows = []
    for index in range(count):
        name_bytes = data[16 + index * 12:24 + index * 12]
        try:
            name = name_bytes.rstrip(b"\0").decode("ascii")
        except UnicodeDecodeError as exc:
            raise FormatError("Nombre de escenario no ASCII") from exc
        require(name and "\0" not in name, "Nombre de escenario inválido")
        start = _uint(data, 24 + index * 12) * 2048
        require(2048 <= start < len(data), "Escenario fuera del archivo")
        if rows:
            require(rows[-1]["start"] < start, "Escenarios solapados o desordenados")
            rows[-1]["end"] = start
        rows.append({"index": index, "name": name, "start": start})
    rows[-1]["end"] = len(data)
    return rows


def _groups(data, stage):
    """Yield validated resource-index groups and their decompressed bytes."""
    start, end = stage["start"], stage["end"]
    count = _uint(data, start)
    require(0 < count < 10000 and start + _aligned(4 + count * 8) <= end,
            "Tabla de recursos fuera del escenario")
    entries = [(_uint(data, start + 4 + i * 8),
                _uint(data, start + 8 + i * 8)) for i in range(count)]
    require(entries[-1] == (0, 0), "Falta el terminador de recursos del escenario")
    compressed_pos = start + _aligned(4 + count * 8)
    index = 0
    while index < count - 1:
        tag, raw_size = entries[index]
        require(tag >> 24 == 0x7F and tag != 0x7F000000 and index + 2 < count,
                "Cabecera de grupo inesperada")
        compressed_tag, stored_offset = entries[index + 1]
        require(compressed_tag >> 24 == 0x7E, "Falta descriptor de compresión")
        compressed_size = compressed_tag & 0xFFFFFF
        require(0 < raw_size <= MAX_GROUP_BYTES and 0 < compressed_size
                and compressed_pos + _aligned(compressed_size) <= end,
                "Grupo comprimido fuera de límites")
        after = index + 2
        assets = []
        while after < count - 1 and entries[after][0] >> 24 != 0x7F:
            resource_tag, offset = entries[after]
            require(resource_tag >> 24 not in (0, 0x7E),
                    "Descriptor de recurso inesperado")
            require(0 <= offset < raw_size, "Recurso fuera del grupo")
            if assets:
                require(assets[-1]["offset"] < offset,
                        "Offsets de recursos duplicados o desordenados")
            assets.append({"tag": resource_tag, "offset": offset,
                           "table_index": after})
            after += 1
        require(assets and assets[0]["offset"] == 0, "Inicio de recursos inválido")
        require(after < count - 1 and entries[after] == (0x7F000000, raw_size),
                "Terminador/tamaño del grupo inconsistente")
        compressed = data[compressed_pos:compressed_pos + compressed_size]
        decoder = zlib.decompressobj()
        try:
            raw = decoder.decompress(compressed, raw_size + 1)
        except zlib.error as exc:
            raise FormatError("Flujo zlib inválido") from exc
        require(decoder.eof and len(raw) == raw_size and not decoder.unused_data
                and not decoder.unconsumed_tail,
                "Flujo zlib truncado, concatenado o de tamaño incorrecto")
        for i, asset in enumerate(assets):
            asset["end"] = assets[i + 1]["offset"] if i + 1 < len(assets) else raw_size
        group = {
            "index": index, "tag": f"{tag:08x}", "raw_bytes": raw_size,
            "raw_sha256": sha256(raw), "compressed_offset": compressed_pos,
            "compressed_bytes": compressed_size,
            "compressed_sha256": sha256(compressed),
            "descriptor_offset": stored_offset, "resources": assets,
        }
        yield group, raw
        compressed_pos += _aligned(compressed_size)
        index = after + 1
    require(index == count - 1 and compressed_pos == end,
            "Los grupos no cubren exactamente el escenario")


def iter_gcx(stage_data):
    """Yield ``(metadata, full_payload)`` for indexed type-0x06 resources.

    Iteration must complete to validate all stages and compressed spans.
    Group indices and raw offsets match the previous collector and SQLite.
    """
    for stage in stage_index(stage_data):
        for group, raw in _groups(stage_data, stage):
            for resource in group["resources"]:
                if resource["tag"] >> 24 != 0x06:
                    continue
                offset, end = resource["offset"], resource["end"]
                payload = raw[offset:end]
                layout = parse_gcx_payload(payload, offset)
                metadata = {
                    "stage": stage["index"], "name": stage["name"],
                    "group": group["index"], "raw_offset": offset,
                    "member": f"scripts/{stage['index']:03d}_{group['index']:03d}_{offset:08x}.gcx",
                    "resource_tag": f"{resource['tag']:08x}",
                    "resource_table_index": resource["table_index"],
                    "resource_end_in_group": end,
                    "group_raw_bytes": group["raw_bytes"],
                    "group_sha256": group["raw_sha256"],
                    **layout,
                }
                yield metadata, payload


def _exclusive_publish(partial, output):
    """Publish an already validated ZIP without replacing existing paths."""
    try:
        os.link(partial, output)
        return
    except FileExistsError:
        raise FormatError("El destino ya existe; elige un nombre nuevo") from None
    except OSError:
        pass
    with output.open("xb") as target:
        try:
            with partial.open("rb") as source:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    target.write(block)
        except BaseException:
            target.close()
            output.unlink(missing_ok=True)
            raise


def extract_stage(stage_data, output, dvd=2, verify_reference=True, source=None):
    """Create and verify a new schema-2 ZIP; never overwrite output."""
    require(dvd in REFERENCES, "Número de DVD inválido")
    output = Path(output).resolve()
    require(output.suffix.lower() == ".zip" and not output.exists(),
            "Elige un archivo ZIP nuevo; no se sobrescribe ningún destino")
    require(2048 <= len(stage_data) <= MAX_STAGE_BYTES,
            "Tamaño de STAGE fuera de límites")
    stage_hash = sha256(stage_data)
    reference = REFERENCES[dvd]
    if verify_reference:
        require(len(stage_data) == reference["bytes"] and stage_hash == reference["sha256"],
                f"STAGE no coincide con el DVD {dvd} PAL esperado; "
                "comprueba el disco y utiliza el archivo original")
    stages = stage_index(stage_data)
    manifest = {
        "schema": SCHEMA, "generator": "rebuild_mgs_stage_full_v2",
        "dvd": dvd, "stage_sha256": stage_hash, "stage_size": len(stage_data),
        "source": source or {"kind": "stage.dat"},
        "reference_checked": bool(verify_reference),
        "reference_hash_origin": reference["origin"],
        "layout": "complete_type_06_resource_extent_from_stage_index",
        "offsets": "main_offset/code_offset relative to GCX; main_offset_in_group relative to decompressed group",
        "stages": [], "scripts": [], "rejected": [],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mgs_stage_", dir=output.parent) as temp:
        partial = Path(temp) / "verified.zip"
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED,
                             compresslevel=6, allowZip64=True) as archive:
            for stage in stages:
                group_count = 0
                for group, raw in _groups(stage_data, stage):
                    group_count += 1
                    for resource in group["resources"]:
                        if resource["tag"] >> 24 != 0x06:
                            continue
                        offset, end = resource["offset"], resource["end"]
                        payload = raw[offset:end]
                        layout = parse_gcx_payload(payload, offset)
                        row = {
                            "stage": stage["index"], "name": stage["name"],
                            "group": group["index"], "raw_offset": offset,
                            "member": f"scripts/{stage['index']:03d}_{group['index']:03d}_{offset:08x}.gcx",
                            "resource_tag": f"{resource['tag']:08x}",
                            "resource_table_index": resource["table_index"],
                            "resource_end_in_group": end,
                            "group_raw_bytes": group["raw_bytes"],
                            "group_sha256": group["raw_sha256"],
                            **layout,
                        }
                        archive.writestr(row["member"], payload)
                        manifest["scripts"].append(row)
                manifest["stages"].append({**stage, "groups": group_count})
            require(manifest["scripts"], "No se encontraron recursos GCX")
            manifest["totals"] = {
                "stages": len(stages),
                "groups": sum(s["groups"] for s in manifest["stages"]),
                "scripts": len(manifest["scripts"]),
                "resource_bytes": sum(s["bytes"] for s in manifest["scripts"]),
                "procedure_code_bytes": sum(s["code_bytes"] for s in manifest["scripts"]),
                "main_bytes": sum(s["main_length"] for s in manifest["scripts"]),
                "trailing_bytes": sum(s["trailing_bytes"] for s in manifest["scripts"]),
            }
            archive.writestr("INVENTARIO_STAGE.json",
                             json.dumps(manifest, indent=2, ensure_ascii=False))
        validate_archive(partial, expected_dvd=dvd)
        _exclusive_publish(partial, output)
    return manifest


def validate_archive(path, expected_dvd=None):
    """Validate the schema, all complete payloads, lengths and stored hashes.

    This verifies the delivered ZIP. The whole-STAGE hash can only be recomputed
    when the source STAGE/ISO is supplied; this function does not claim otherwise.
    """
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Miembros ZIP duplicados")
        require("INVENTARIO_STAGE.json" in names, "Falta INVENTARIO_STAGE.json")
        require(archive.getinfo("INVENTARIO_STAGE.json").file_size <= 16 * 1024 * 1024,
                "Manifiesto demasiado grande")
        manifest = json.loads(archive.read("INVENTARIO_STAGE.json"))
        require(isinstance(manifest, dict), "Manifiesto inválido")
        if manifest.get("schema") == 1:
            raise FormatError("Formato antiguo schema=1: faltan campos/cuerpos principales. "
                              "Vuelve a extraer desde stage.dat o el DVD2 original")
        require(manifest.get("schema") == SCHEMA, "Versión de manifiesto no compatible")
        require(manifest.get("dvd") in REFERENCES, "DVD del manifiesto inválido")
        if expected_dvd is not None:
            require(manifest["dvd"] == expected_dvd, "El ZIP corresponde a otro DVD")
        require(isinstance(manifest.get("stage_size"), int)
                and 2048 <= manifest["stage_size"] <= MAX_STAGE_BYTES
                and manifest["stage_size"] % 2048 == 0,
                "Tamaño STAGE del manifiesto inválido")
        require(isinstance(manifest.get("stage_sha256"), str)
                and re.fullmatch(r"[0-9a-f]{64}", manifest["stage_sha256"]),
                "Hash STAGE del manifiesto inválido")
        if manifest.get("reference_checked"):
            reference = REFERENCES[manifest["dvd"]]
            require((manifest["stage_size"], manifest["stage_sha256"])
                    == (reference["bytes"], reference["sha256"]),
                    "Identidad STAGE diferente de la referencia declarada")
        stages = manifest.get("stages")
        require(isinstance(stages, list) and 0 < len(stages) <= 169,
                "Lista de escenarios inválida")
        for index, stage in enumerate(stages):
            require(isinstance(stage, dict) and stage.get("index") == index
                    and isinstance(stage.get("name"), str) and stage["name"]
                    and isinstance(stage.get("groups"), int) and stage["groups"] > 0,
                    "Metadatos de escenario inválidos")
            start, end = stage.get("start"), stage.get("end")
            require(isinstance(start, int) and isinstance(end, int)
                    and 2048 <= start < end <= manifest["stage_size"]
                    and start % 2048 == end % 2048 == 0,
                    "Límites de escenario inválidos")
            if index:
                require(stages[index - 1]["end"] == start, "Escenarios discontinuos")
        require(stages[-1]["end"] == manifest["stage_size"],
                "Los escenarios no alcanzan el final de STAGE")
        scripts = manifest.get("scripts")
        require(isinstance(scripts, list) and 0 < len(scripts) <= 8192,
                "Lista de scripts inválida")
        expected_names = {"INVENTARIO_STAGE.json"}
        keys = set()
        for row in scripts:
            require(isinstance(row, dict), "Entrada de script inválida")
            stage_id, group_id = row.get("stage"), row.get("group")
            require(isinstance(stage_id, int) and 0 <= stage_id < len(stages)
                    and row.get("name") == stages[stage_id]["name"]
                    and isinstance(group_id, int) and 0 <= group_id < 10000,
                    "Identidad de escenario/grupo inválida")
            require(isinstance(row.get("group_raw_bytes"), int)
                    and 0 < row["group_raw_bytes"] <= MAX_GROUP_BYTES,
                    "Tamaño de grupo inválido")
            member = row.get("member", "")
            require(isinstance(member, str) and
                    re.fullmatch(r"scripts/[0-9]{3}_[0-9]{3,5}_[0-9a-f]{8}\.gcx", member),
                    "Nombre de miembro GCX inválido")
            require(member not in expected_names, "Recurso GCX duplicado")
            expected_names.add(member)
            require(member in names, "Falta un miembro GCX")
            info = archive.getinfo(member)
            require(0 < info.file_size <= MAX_GROUP_BYTES and info.file_size == row.get("bytes"),
                    "Tamaño de miembro GCX inconsistente")
            payload = archive.read(member)
            raw_offset = row.get("raw_offset")
            layout = parse_gcx_payload(payload, raw_offset)
            require(member == f"scripts/{stage_id:03d}_{group_id:03d}_{raw_offset:08x}.gcx",
                    "Nombre de miembro distinto de su identidad")
            for field, value in layout.items():
                require(row.get(field) == value, f"Metadato o hash GCX incorrecto: {field}")
            require(row.get("resource_end_in_group") == raw_offset + len(payload)
                    and row["resource_end_in_group"] <= row.get("group_raw_bytes", -1),
                    "Límite de recurso inconsistente")
            key = row.get("stage"), row.get("group"), raw_offset
            require(key not in keys, "Identidad de recurso duplicada")
            keys.add(key)
        require(set(names) == expected_names, "Miembros ZIP no declarados")
        require(archive.testzip() is None, "CRC ZIP incorrecto")
        require(manifest.get("rejected") == [], "El extractor declara recursos rechazados")
        totals = manifest.get("totals", {})
        require(totals.get("scripts") == len(scripts)
                and totals.get("stages") == len(stages)
                and totals.get("groups") == sum(s["groups"] for s in stages)
                and totals.get("main_bytes") == sum(s["main_length"] for s in scripts)
                and totals.get("resource_bytes") == sum(s["bytes"] for s in scripts)
                and totals.get("procedure_code_bytes") == sum(s["code_bytes"] for s in scripts)
                and totals.get("trailing_bytes") == sum(s["trailing_bytes"] for s in scripts),
                "Totales del manifiesto inconsistentes")
        return manifest
