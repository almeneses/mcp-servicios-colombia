"""Pruebas del cliente HTTP compartido."""

from __future__ import annotations

import httpx
import pytest

from mcp_servicios_co.core import http


class _Respuesta:
    def __init__(self, status_code: int, payload=None, text: str = ""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def _sin_cache(monkeypatch):
    http.clear_cache()
    monkeypatch.setattr(http.time, "sleep", lambda _s: None)
    yield
    http.clear_cache()


def test_devuelve_json_y_cachea(monkeypatch):
    llamadas = []

    def fake_get(*args, **kwargs):
        llamadas.append(args[0])
        return _Respuesta(200, {"ok": True})

    monkeypatch.setattr(httpx, "get", fake_get)

    assert http.get_json("https://ejemplo.co/a") == {"ok": True}
    assert http.get_json("https://ejemplo.co/a") == {"ok": True}
    assert len(llamadas) == 1  # la segunda sale de caché


def test_reintenta_en_500_y_luego_acierta(monkeypatch):
    respuestas = [_Respuesta(503, text="arriba"), _Respuesta(200, {"ok": True})]
    monkeypatch.setattr(httpx, "get", lambda *a, **k: respuestas.pop(0))

    assert http.get_json("https://ejemplo.co/b") == {"ok": True}


def test_400_no_se_reintenta(monkeypatch):
    llamadas = []

    def fake_get(*args, **kwargs):
        llamadas.append(1)
        return _Respuesta(400, text="where inválido")

    monkeypatch.setattr(httpx, "get", fake_get)

    with pytest.raises(http.ApiError) as exc:
        http.get_json("https://ejemplo.co/c")
    assert "400" in str(exc.value)
    assert len(llamadas) == 1


def test_agota_reintentos(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Respuesta(503, text="arriba"))
    with pytest.raises(http.ApiError):
        http.get_json("https://ejemplo.co/d", retries=2)
