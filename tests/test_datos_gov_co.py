"""Pruebas del MCP de datos.gov.co: construcción de consultas y errores, sin red."""

from __future__ import annotations

import pytest

from mcp_servicios_co.core import http
from mcp_servicios_co.servers import datos_gov_co as gov


@pytest.fixture(autouse=True)
def _sin_cache():
    http.clear_cache()
    yield
    http.clear_cache()


def _capturar(monkeypatch, respuesta):
    """Sustituye get_json y devuelve la lista de llamadas (url, params)."""
    llamadas = []

    def fake_get_json(url, params=None, **kwargs):
        llamadas.append((url, params))
        return respuesta

    monkeypatch.setattr(gov, "get_json", fake_get_json)
    return llamadas


def test_buscar_datasets_arma_la_consulta(monkeypatch):
    llamadas = _capturar(
        monkeypatch,
        {"resultSetSize": 1, "results": [{"resource": {"id": "abc-123", "name": "Contratos"}}]},
    )

    resultado = gov.buscar_datasets("contratación", limit=5, categoria="Compras")

    url, params = llamadas[0]
    assert url == "https://www.datos.gov.co/api/catalog/v1"
    assert params["q"] == "contratación"
    assert params["categories"] == "Compras"
    # El catálogo usa `limit` sin prefijo: `$limit` allí devuelve 0 resultados en silencio.
    assert params["limit"] == 5
    assert resultado["resultados"][0]["id"] == "abc-123"


def test_buscar_datasets_sin_texto_ni_categoria(monkeypatch):
    llamadas = _capturar(monkeypatch, {"resultSetSize": 0, "results": []})
    gov.buscar_datasets()
    _, params = llamadas[0]
    assert "q" not in params and "categories" not in params


def test_limit_se_recorta_al_maximo(monkeypatch):
    llamadas = _capturar(monkeypatch, [])
    gov.consultar_dataset("abc-123", limit=10_000)
    _, params = llamadas[0]
    assert params["$limit"] == gov.MAX_LIMIT


def test_consultar_dataset_pasa_los_filtros(monkeypatch):
    llamadas = _capturar(monkeypatch, [{"a": 1}, {"a": 2}])

    resultado = gov.consultar_dataset(
        "abc-123",
        where="departamento = 'VALLE DEL CAUCA'",
        order="valor DESC",
        limit=2,
        offset=10,
    )

    url, params = llamadas[0]
    assert url == "https://www.datos.gov.co/resource/abc-123.json"
    assert params["$where"] == "departamento = 'VALLE DEL CAUCA'"
    assert params["$order"] == "valor DESC"
    assert params["$offset"] == 10
    assert resultado["devueltas"] == 2
    assert resultado["hay_mas"] is True
    assert resultado["siguiente_offset"] == 12


def test_consultar_dataset_sin_id_falla():
    with pytest.raises(http.ApiError):
        gov.consultar_dataset("  ")


def test_filtro_gigante_falla():
    with pytest.raises(http.ApiError):
        gov.consultar_dataset("abc-123", where="x" * 2500)


@pytest.mark.live
def test_busqueda_real():
    resultado = gov.buscar_datasets("contratación", limit=3)
    assert resultado["total"] > 0
    assert all(item["id"] for item in resultado["resultados"])
