"""MCP de SECOP — contratación pública colombiana (SECOP II y SECOP Integrado).

Ambos datasets viven en datos.gov.co (Socrata), así que se consultan con SoQL igual que
``datos_gov_co``, pero aquí las herramientas son de dominio: contratos por entidad, por NIT de
proveedor, por valor y por fecha, sin que el agente tenga que conocer los ids ni los campos.

Datasets:
    * SECOP II - Contratos Electrónicos (``jbjy-vk9h``): contratos electrónicos desde 2015.
    * SECOP Integrado (``rpmr-utcd``): vista unificada SECOP I + SECOP II.

No requiere credenciales.
"""

from __future__ import annotations

import os
import re
from typing import Any

from mcp.server.mcpserver import MCPServer

from mcp_servicios_co.core import ApiError, get_json

BASE_URL = os.environ.get("DATOS_GOV_CO_BASE_URL", "https://www.datos.gov.co").rstrip("/")

# Dataset de referencia. "integrado" cubre SECOP I y II; "secop2" solo contratos electrónicos.
DATASETS = {
    "secop2": {
        "id": "jbjy-vk9h",
        "nombre": "SECOP II - Contratos Electrónicos",
        "campos": {
            "entidad": "nombre_entidad",
            "nit_entidad": "nit_entidad",
            "departamento": "departamento",
            "ciudad": "ciudad",
            "id_contrato": "id_contrato",
            "referencia": "referencia_del_contrato",
            "estado": "estado_contrato",
            "modalidad": "modalidad_de_contratacion",
            "tipo": "tipo_de_contrato",
            "descripcion": "descripcion_del_proceso",
            "fecha_firma": "fecha_de_firma",
            "fecha_inicio": "fecha_de_inicio_del_contrato",
            "fecha_fin": "fecha_de_fin_del_contrato",
            "proveedor": "proveedor_adjudicado",
            "documento_proveedor": "documento_proveedor",
            "valor": "valor_del_contrato",
            "valor_pagado": "valor_pagado",
            "es_pyme": "es_pyme",
        },
    },
    "integrado": {
        "id": "rpmr-utcd",
        "nombre": "SECOP Integrado",
        "campos": {
            "entidad": "nombre_de_la_entidad",
            "nit_entidad": "nit_de_la_entidad",
            "departamento": "departamento_entidad",
            "ciudad": "municipio_entidad",
            "id_contrato": "numero_del_contrato",
            "referencia": "numero_de_proceso",
            "estado": "estado_del_proceso",
            "modalidad": "modalidad_de_contrataci_n",
            "tipo": "tipo_de_contrato",
            "descripcion": "objeto_a_contratar",
            "fecha_firma": "fecha_de_firma_del_contrato",
            "fecha_inicio": "fecha_inicio_ejecuci_n",
            "fecha_fin": "fecha_fin_ejecuci_n",
            "proveedor": "nom_raz_social_contratista",
            "documento_proveedor": "documento_proveedor",
            "valor": "valor_contrato",
            "valor_pagado": None,
            "es_pyme": None,
        },
    },
}

MAX_LIMIT = 2000
_MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}

mcp = MCPServer(
    "secop",
    instructions=(
        "Contratación pública colombiana: SECOP II y SECOP Integrado (datos.gov.co). "
        "Usa contratos_por_entidad o contratos_por_proveedor para búsquedas por nombre/NIT, "
        "y resumen_contratos para sumar valores agrupados. Las fechas van como AAAA-MM-DD."
    ),
)


def _dataset(nombre: str) -> dict[str, Any]:
    clave = (nombre or "secop2").strip().lower()
    if clave not in DATASETS:
        raise ApiError(
            f"Dataset desconocido: {nombre!r}. Usa 'secop2' (contratos electrónicos) "
            "o 'integrado' (SECOP I + II)."
        )
    return DATASETS[clave]


def _soql_str(value: str) -> str:
    """Literal SoQL: comillas simples escapadas. Evita romper el where con un apostrofo."""
    return "'" + (value or "").replace("'", "''") + "'"


def _fecha(value: str | None, campo: str) -> str | None:
    """Valida AAAA-MM-DD. Socrata rechaza el filtro entero si el formato está mal."""
    if not value:
        return None
    value = value.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ApiError(f"{campo} debe tener el formato AAAA-MM-DD (recibí {value!r}).")
    return value


def _limit(limit: int, default: int = 20) -> int:
    try:
        return max(1, min(int(limit), MAX_LIMIT))
    except (TypeError, ValueError):
        return default


def _filtros(
    ds: dict[str, Any],
    *,
    entidad: str | None = None,
    nit_entidad: str | None = None,
    proveedor: str | None = None,
    documento_proveedor: str | None = None,
    departamento: str | None = None,
    desde: str | None = None,
    hasta: str | None = None,
    valor_minimo: float | None = None,
) -> list[str]:
    """Traduce los filtros de dominio a cláusulas SoQL sobre las columnas reales del dataset."""
    c = ds["campos"]
    partes: list[str] = []
    if entidad:
        partes.append(f"upper({c['entidad']}) like upper({_soql_str('%' + entidad + '%')})")
    if nit_entidad:
        partes.append(f"{c['nit_entidad']} = {_soql_str(nit_entidad.strip())}")
    if proveedor:
        partes.append(f"upper({c['proveedor']}) like upper({_soql_str('%' + proveedor + '%')})")
    if documento_proveedor:
        partes.append(f"{c['documento_proveedor']} = {_soql_str(documento_proveedor.strip())}")
    if departamento:
        partes.append(
            f"upper({c['departamento']}) like upper({_soql_str('%' + departamento + '%')})"
        )
    if f := _fecha(desde, "desde"):
        partes.append(f"{c['fecha_firma']} >= '{f}T00:00:00.000'")
    if f := _fecha(hasta, "hasta"):
        partes.append(f"{c['fecha_firma']} <= '{f}T23:59:59.000'")
    if valor_minimo is not None:
        try:
            partes.append(f"{c['valor']} >= {int(float(valor_minimo))}")
        except (TypeError, ValueError) as exc:
            raise ApiError("valor_minimo debe ser un número.") from exc
    return partes


def _formatear(fila: dict[str, Any], ds: dict[str, Any]) -> dict[str, Any]:
    """Proyección legible: nombres de dominio en vez de columnas técnicas."""
    c = ds["campos"]
    salida = {
        "contrato": fila.get(c["id_contrato"]),
        "entidad": fila.get(c["entidad"]),
        "nit_entidad": fila.get(c["nit_entidad"]),
        "proveedor": fila.get(c["proveedor"]),
        "documento_proveedor": fila.get(c["documento_proveedor"]),
        "estado": fila.get(c["estado"]),
        "modalidad": fila.get(c["modalidad"]),
        "tipo": fila.get(c["tipo"]),
        "descripcion": fila.get(c["descripcion"]),
        "departamento": fila.get(c["departamento"]),
        "ciudad": fila.get(c["ciudad"]),
        "fecha_firma": fila.get(c["fecha_firma"]),
        "fecha_inicio": fila.get(c["fecha_inicio"]),
        "fecha_fin": fila.get(c["fecha_fin"]),
        "valor": fila.get(c["valor"]),
    }
    if c["valor_pagado"]:
        salida["valor_pagado"] = fila.get(c["valor_pagado"])
    if c["es_pyme"]:
        salida["es_pyme"] = fila.get(c["es_pyme"])
    return salida


def _consultar(
    ds: dict[str, Any], partes: list[str], limit: int, offset: int
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"$limit": _limit(limit)}
    if offset:
        params["$offset"] = max(0, int(offset))
    if partes:
        params["$where"] = " AND ".join(partes)
    params["$order"] = f"{ds['campos']['fecha_firma']} DESC"
    data = get_json(f"{BASE_URL}/resource/{ds['id']}.json", params)
    if not isinstance(data, list):
        raise ApiError(f"Respuesta inesperada de SECOP: {str(data)[:200]}")
    return data


def _listado(
    dataset: str, partes: list[str], limit: int, offset: int, filtros: dict[str, Any]
) -> dict[str, Any]:
    ds = _dataset(dataset)
    filas = _consultar(ds, partes, limit, offset)
    pedidas = _limit(limit)
    return {
        "dataset": ds["nombre"],
        "dataset_id": ds["id"],
        "filtros": {k: v for k, v in filtros.items() if v not in (None, "")},
        "devueltas": len(filas),
        "hay_mas": len(filas) == pedidas,
        "siguiente_offset": (int(offset or 0) + len(filas)) if len(filas) == pedidas else None,
        "contratos": [_formatear(f, ds) for f in filas],
    }


@mcp.tool()
def contratos_por_entidad(
    entidad: str | None = None,
    nit_entidad: str | None = None,
    departamento: str | None = None,
    desde: str | None = None,
    hasta: str | None = None,
    valor_minimo: float | None = None,
    limit: int = 20,
    offset: int = 0,
    dataset: str = "secop2",
) -> dict[str, Any]:
    """Lista contratos públicos de una entidad (alcaldía, gobernación, hospital, etc.).

    Args:
        entidad: Nombre o parte del nombre, sin importar mayúsculas. Ej. "Alcaldía de Cali".
        nit_entidad: NIT de la entidad, si lo conoces (más exacto que el nombre).
        departamento: Filtro por departamento, ej. "VALLE DEL CAUCA".
        desde: Fecha de firma desde (AAAA-MM-DD).
        hasta: Fecha de firma hasta (AAAA-MM-DD).
        valor_minimo: Solo contratos con valor igual o mayor (en pesos).
        limit: Contratos a devolver (1-2000, por defecto 20).
        offset: Para paginar.
        dataset: "secop2" (contratos electrónicos, por defecto) o "integrado" (SECOP I + II).

    Returns:
        Contratos ordenados del más reciente al más antiguo, en campos legibles.
    """
    partes = _filtros(
        _dataset(dataset),
        entidad=entidad,
        nit_entidad=nit_entidad,
        departamento=departamento,
        desde=desde,
        hasta=hasta,
        valor_minimo=valor_minimo,
    )
    if not partes:
        raise ApiError(
            "Indica al menos una entidad, NIT o departamento; sin filtro serían millones "
            "de contratos. Para explorar usa resumen_contratos."
        )
    return _listado(
        dataset,
        partes,
        limit,
        offset,
        {
            "entidad": entidad,
            "nit": nit_entidad,
            "departamento": departamento,
            "desde": desde,
            "hasta": hasta,
        },
    )


@mcp.tool()
def contratos_por_proveedor(
    proveedor: str | None = None,
    documento_proveedor: str | None = None,
    desde: str | None = None,
    hasta: str | None = None,
    valor_minimo: float | None = None,
    limit: int = 20,
    offset: int = 0,
    dataset: str = "secop2",
) -> dict[str, Any]:
    """Lista los contratos adjudicados a una empresa o persona (contratista).

    Args:
        proveedor: Nombre o parte del nombre del contratista, ej. "Construcciones ABC".
        documento_proveedor: NIT o cédula del contratista, si lo conoces (más exacto).
        desde: Fecha de firma desde (AAAA-MM-DD).
        hasta: Fecha de firma hasta (AAAA-MM-DD).
        valor_minimo: Solo contratos con valor igual o mayor (en pesos).
        limit: Contratos a devolver (1-2000, por defecto 20).
        offset: Para paginar.
        dataset: "secop2" (por defecto) o "integrado".

    Returns:
        Contratos del contratista, más reciente primero.
    """
    partes = _filtros(
        _dataset(dataset),
        proveedor=proveedor,
        documento_proveedor=documento_proveedor,
        desde=desde,
        hasta=hasta,
        valor_minimo=valor_minimo,
    )
    if not partes:
        raise ApiError("Indica el nombre o el documento del proveedor.")
    return _listado(
        dataset,
        partes,
        limit,
        offset,
        {"proveedor": proveedor, "documento": documento_proveedor, "desde": desde, "hasta": hasta},
    )


@mcp.tool()
def resumen_contratos(
    entidad: str | None = None,
    departamento: str | None = None,
    desde: str | None = None,
    hasta: str | None = None,
    agrupar_por: str = "modalidad",
    dataset: str = "secop2",
) -> dict[str, Any]:
    """Suma y cuenta contratos agrupados (por modalidad, entidad, proveedor o mes).

    Útil para preguntas de agregado: "¿cuánto contrató la Alcaldía de Cali en 2025 y por qué
    modalidad?". Hace la agregación en el servidor (SoQL), no trae las filas.

    Args:
        entidad: Nombre o parte del nombre de la entidad.
        departamento: Filtro por departamento.
        desde: Fecha de firma desde (AAAA-MM-DD).
        hasta: Fecha de firma hasta (AAAA-MM-DD).
        agrupar_por: "modalidad" (por defecto), "entidad", "proveedor" o "mes".
        dataset: "secop2" (por defecto) o "integrado".

    Returns:
        Total de contratos, valor sumado y las filas agrupadas con su monto.
    """
    ds = _dataset(dataset)
    c = ds["campos"]
    grupos = {
        "modalidad": c["modalidad"],
        "entidad": c["entidad"],
        "proveedor": c["proveedor"],
        "mes": f"date_trunc_ym({c['fecha_firma']})",
    }
    if agrupar_por not in grupos:
        raise ApiError(f"agrupar_por debe ser uno de: {', '.join(grupos)}.")

    partes = _filtros(ds, entidad=entidad, departamento=departamento, desde=desde, hasta=hasta)
    if not partes:
        raise ApiError(
            "Filtra al menos por entidad o departamento: sumar todo el país no es una "
            "consulta razonable en un turno."
        )

    params: dict[str, Any] = {
        "$select": f"{grupos[agrupar_por]} as grupo, count(*) as contratos, "
        f"sum({c['valor']}) as valor_total",
        "$group": grupos[agrupar_por],
        "$order": "valor_total DESC",
        "$limit": 50,
    }
    params["$where"] = " AND ".join(partes)
    data = get_json(f"{BASE_URL}/resource/{ds['id']}.json", params)
    if not isinstance(data, list):
        raise ApiError(f"Respuesta inesperada de SECOP: {str(data)[:200]}")

    grupos_out = []
    for fila in data:
        try:
            valor = float(fila.get("valor_total") or 0)
        except (TypeError, ValueError):
            valor = 0.0
        grupos_out.append(
            {
                "grupo": fila.get("grupo") or "(sin dato)",
                "contratos": int(fila.get("contratos") or 0),
                "valor_total": valor,
            }
        )
    return {
        "dataset": ds["nombre"],
        "agrupado_por": agrupar_por,
        "total_contratos": sum(g["contratos"] for g in grupos_out),
        "valor_total": sum(g["valor_total"] for g in grupos_out),
        "grupos": grupos_out,
    }


def main() -> None:
    """Entrypoint stdio para clientes MCP."""
    mcp.run()


if __name__ == "__main__":
    main()
