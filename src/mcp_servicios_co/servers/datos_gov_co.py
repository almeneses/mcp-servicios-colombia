"""MCP de datos.gov.co — el portal de datos abiertos del Estado colombiano.

La plataforma es Socrata, así que todo se resuelve con dos APIs:

* Catálogo: ``/api/catalog/v1`` para descubrir datasets por texto.
* Filas: ``/resource/<id>.json`` con SoQL (``$where``, ``$order``, ``$select``, ``$limit``).
* Esquema: ``/api/views/<id>.json`` para saber cómo se llaman las columnas antes de filtrar.

No requiere credenciales.
"""

from __future__ import annotations

import os
from typing import Any

from mcp.server.mcpserver import MCPServer

from mcp_servicios_co.core import ApiError, get_json

BASE_URL = os.environ.get("DATOS_GOV_CO_BASE_URL", "https://www.datos.gov.co").rstrip("/")
MAX_LIMIT = 5000

mcp = MCPServer(
    "datos-gov-co",
    instructions=(
        "Acceso a datos abiertos del Estado colombiano (datos.gov.co). "
        "Primero usa buscar_datasets para encontrar el dataset, luego columnas_dataset para "
        "conocer sus campos, y por último consultar_dataset para traer filas con filtros SoQL."
    ),
)


def _recorte(value: str | None) -> str | None:
    """Normaliza un texto de filtro: vacío → None, y avisa si excede el largo razonable."""
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if len(value) > 2000:
        raise ApiError("El filtro es demasiado largo (más de 2000 caracteres).")
    return value


def _limit(limit: int, default: int = 50) -> int:
    try:
        value = int(limit)
    except (TypeError, ValueError):
        value = default
    return max(1, min(value, MAX_LIMIT))


def _resumir_dataset(item: dict[str, Any]) -> dict[str, Any]:
    resource = item.get("resource") or {}
    classification = item.get("classification") or {}
    metadata = item.get("metadata") or {}
    return {
        "id": resource.get("id"),
        "nombre": resource.get("name"),
        "descripcion": resource.get("description"),
        "entidad": resource.get("attribution"),
        "categoria": (classification.get("domain_category") or [None])[0]
        if isinstance(classification.get("domain_category"), list)
        else classification.get("domain_category"),
        "etiquetas": classification.get("domain_tags") or [],
        "actualizado": resource.get("updatedAt"),
        "filas": (metadata.get("custom_fields") or {}).get("Metadata", {}).get("Rows Updated At"),
        "url": f"{BASE_URL}/d/{resource.get('id')}" if resource.get("id") else None,
    }


@mcp.tool()
def buscar_datasets(
    query: str = "", limit: int = 10, categoria: str | None = None
) -> dict[str, Any]:
    """Busca datasets del portal de datos abiertos por texto libre.

    Args:
        query: Texto a buscar (tema, entidad, palabra clave). Vacío devuelve los más recientes.
        limit: Cuántos resultados devolver (1-50).
        categoria: Filtro opcional por categoría del portal, p. ej. "Salud y Protección Social".

    Returns:
        Lista de datasets con su id (el que se usa en consultar_dataset), nombre, entidad,
        categoría, fecha de actualización y url.
    """
    # El catálogo usa ``limit`` (sin prefijo); ``$limit`` solo existe en /resource y aquí
    # devuelve 0 resultados sin avisar.
    params: dict[str, Any] = {
        "limit": _limit(limit, 10),
        "only": "dataset",
        "order": "updatedAt",
    }
    if text := _recorte(query):
        params["q"] = text
    if cat := _recorte(categoria):
        params["categories"] = cat

    data = get_json(f"{BASE_URL}/api/catalog/v1", params)
    return {
        "total": data.get("resultSetSize", 0),
        "resultados": [_resumir_dataset(item) for item in data.get("results", [])],
    }


@mcp.tool()
def columnas_dataset(dataset_id: str) -> dict[str, Any]:
    """Devuelve las columnas (campo técnico, nombre legible y tipo) de un dataset.

    Úsalo antes de escribir un filtro `where`: SoQL exige el nombre técnico de la columna
    (por ejemplo `nombre_entidad`, no "Nombre de la entidad").

    Args:
        dataset_id: Id del dataset (el campo `id` que devuelve buscar_datasets).
    """
    if not (dataset_id or "").strip():
        raise ApiError("dataset_id es obligatorio (lo devuelve buscar_datasets).")
    data = get_json(f"{BASE_URL}/api/views/{dataset_id.strip()}.json")
    columnas = [
        {
            "campo": col.get("fieldName"),
            "nombre": col.get("name"),
            "tipo": col.get("dataTypeName"),
            "descripcion": col.get("description"),
        }
        for col in data.get("columns", [])
    ]
    return {
        "id": data.get("id"),
        "nombre": data.get("name"),
        "descripcion": data.get("description"),
        "actualizado": data.get("rowsUpdatedAt"),
        "columnas": columnas,
    }


@mcp.tool()
def consultar_dataset(
    dataset_id: str,
    where: str | None = None,
    select: str | None = None,
    order: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Consulta filas de un dataset con filtros SoQL (Socrata Query Language).

    Args:
        dataset_id: Id del dataset (el campo `id` que devuelve buscar_datasets).
        where: Filtro SoQL. Usa los nombres técnicos de columnas. Ejemplos:
            "departamento = 'VALLE DEL CAUCA'",
            "fecha_de_firma > '2025-01-01T00:00:00.000'",
            "valor_contrato > 100000000 AND estado_del_proceso = 'Celebrado'".
        select: Columnas y agregaciones, p. ej. "modalidad_de_contra..., count(*) as total".
        order: Orden, p. ej. "valor_contrato DESC" o "fecha_de_firma DESC".
        limit: Filas a devolver (1-5000, por defecto 50).
        offset: Desplazamiento para paginar.

    Returns:
        Las filas pedidas, el número devuelto y si probablemente hay más.
    """
    if not (dataset_id or "").strip():
        raise ApiError("dataset_id es obligatorio (lo devuelve buscar_datasets).")

    pedido = _limit(limit)
    params: dict[str, Any] = {"$limit": pedido}
    # ``$offset`` sólo tiene sentido junto a un orden estable; se acepta igual para paginar.
    if offset:
        try:
            params["$offset"] = max(0, int(offset))
        except (TypeError, ValueError) as exc:
            raise ApiError("offset debe ser un entero mayor o igual a cero.") from exc
    if clause := _recorte(where):
        params["$where"] = clause
    if columnas := _recorte(select):
        params["$select"] = columnas
    if orden := _recorte(order):
        params["$order"] = orden

    rows = get_json(f"{BASE_URL}/resource/{dataset_id.strip()}.json", params)
    if not isinstance(rows, list):
        raise ApiError(f"Respuesta inesperada del portal: {str(rows)[:200]}")
    return {
        "dataset_id": dataset_id.strip(),
        "devueltas": len(rows),
        "hay_mas": len(rows) == pedido,
        "siguiente_offset": (int(offset or 0) + len(rows)) if len(rows) == pedido else None,
        "filas": rows,
    }


def main() -> None:
    """Entrypoint stdio para clientes MCP."""
    mcp.run()


if __name__ == "__main__":
    main()
