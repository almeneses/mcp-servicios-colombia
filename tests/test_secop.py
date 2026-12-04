"""Pruebas del MCP de SECOP: traducción de filtros a SoQL y errores, sin red."""

from __future__ import annotations

import pytest

from mcp_servicios_co.core import http
from mcp_servicios_co.servers import secop


@pytest.fixture(autouse=True)
def _sin_cache():
    http.clear_cache()
    yield
    http.clear_cache()


def _capturar(monkeypatch, respuesta):
    llamadas = []

    def fake_get_json(url, params=None, **kwargs):
        llamadas.append((url, params))
        return respuesta

    monkeypatch.setattr(secop, "get_json", fake_get_json)
    return llamadas


def test_dataset_desconocido_falla():
    with pytest.raises(http.ApiError, match="Dataset desconocido"):
        secop.contratos_por_entidad(entidad="Cali", dataset="otro")


def test_entidad_arma_where_sobre_secop2(monkeypatch):
    llamadas = _capturar(monkeypatch, [])

    secop.contratos_por_entidad(entidad="Alcaldía de Cali", desde="2025-01-01", hasta="2025-12-31")

    url, params = llamadas[0]
    assert url.endswith("/resource/jbjy-vk9h.json")
    where = params["$where"]
    assert "upper(nombre_entidad) like upper('%Alcaldía de Cali%')" in where
    assert "fecha_de_firma >= '2025-01-01T00:00:00.000'" in where
    assert "fecha_de_firma <= '2025-12-31T23:59:59.000'" in where


def test_integrado_usa_sus_propias_columnas(monkeypatch):
    llamadas = _capturar(monkeypatch, [])

    secop.contratos_por_proveedor(proveedor="Construcciones", dataset="integrado")

    url, params = llamadas[0]
    assert url.endswith("/resource/rpmr-utcd.json")
    assert "nom_raz_social_contratista" in params["$where"]


def test_comilla_simple_se_escapa(monkeypatch):
    llamadas = _capturar(monkeypatch, [])
    secop.contratos_por_proveedor(proveedor="O'Neil")
    _, params = llamadas[0]
    assert "'%O''Neil%'" in params["$where"]


def test_fecha_mal_formada_falla():
    with pytest.raises(http.ApiError, match="AAAA-MM-DD"):
        secop.contratos_por_entidad(entidad="Cali", desde="01/01/2025")


def test_sin_filtros_falla_entidad():
    with pytest.raises(http.ApiError, match="al menos una entidad"):
        secop.contratos_por_entidad()


def test_sin_filtros_falla_proveedor():
    with pytest.raises(http.ApiError, match="nombre o el documento"):
        secop.contratos_por_proveedor()


def test_limit_se_recorta(monkeypatch):
    llamadas = _capturar(monkeypatch, [])
    secop.contratos_por_entidad(entidad="Cali", limit=99_999)
    _, params = llamadas[0]
    assert params["$limit"] == secop.MAX_LIMIT


def test_listado_proyecta_campos_legibles(monkeypatch):
    fila = {
        "id_contrato": "C-001",
        "nombre_entidad": "ALCALDIA DE CALI",
        "proveedor_adjudicado": "ACME SAS",
        "valor_del_contrato": "1500000",
        "modalidad_de_contratacion": "Contratación directa",
    }
    _capturar(monkeypatch, [fila])

    resultado = secop.contratos_por_entidad(entidad="Cali", limit=5)

    contrato = resultado["contratos"][0]
    assert contrato["contrato"] == "C-001"
    assert contrato["entidad"] == "ALCALDIA DE CALI"
    assert contrato["valor"] == "1500000"
    assert "nombre_entidad" not in contrato


def test_resumen_agrupa_y_suma(monkeypatch):
    llamadas = _capturar(
        monkeypatch,
        [
            {"grupo": "Contratación directa", "contratos": "10", "valor_total": "1000"},
            {"grupo": "Licitación pública", "contratos": "2", "valor_total": "5000"},
        ],
    )

    resultado = secop.resumen_contratos(entidad="Cali", agrupar_por="modalidad")

    _, params = llamadas[0]
    assert "sum(valor_del_contrato)" in params["$select"]
    assert params["$group"] == "modalidad_de_contratacion"
    assert resultado["total_contratos"] == 12
    assert resultado["valor_total"] == 6000
    assert resultado["grupos"][0]["grupo"] == "Contratación directa"


def test_resumen_por_mes_usa_date_trunc(monkeypatch):
    llamadas = _capturar(monkeypatch, [])
    secop.resumen_contratos(entidad="Cali", agrupar_por="mes")
    _, params = llamadas[0]
    assert "date_trunc_ym" in params["$select"]


def test_resumen_sin_filtros_falla():
    with pytest.raises(http.ApiError):
        secop.resumen_contratos()


@pytest.mark.live
def test_consulta_real_secop2():
    # En SECOP II la Alcaldía figura como "SANTIAGO DE CALI DISTRITO ESPECIAL - ...".
    resultado = secop.contratos_por_entidad(entidad="SANTIAGO DE CALI DISTRITO", limit=3)
    assert resultado["devueltas"] >= 1
    assert resultado["contratos"][0]["entidad"]


@pytest.mark.live
def test_resumen_real_secop2():
    resultado = secop.resumen_contratos(entidad="SANTIAGO DE CALI DISTRITO", desde="2024-01-01")
    assert resultado["total_contratos"] > 0
    assert resultado["grupos"]
