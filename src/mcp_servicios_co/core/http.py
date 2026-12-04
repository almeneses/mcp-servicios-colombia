"""Cliente HTTP compartido: timeouts, reintentos y caché en memoria.

Los servicios públicos colombianos responden lento y a veces devuelven 5xx transitorios, así que
todo el proyecto pasa por aquí en vez de usar httpx directamente.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

DEFAULT_TIMEOUT = 30.0
DEFAULT_RETRIES = 3
USER_AGENT = "mcp-servicios-colombia/0.1 (+https://github.com/almeneses/mcp-servicios-colombia)"

# Caché TTL mínima: el catálogo de datasets cambia poco y repetir la misma búsqueda en un turno
# del agente es lo normal, no la excepción.
_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL_SECONDS = 300.0


class ApiError(RuntimeError):
    """Falla de un servicio público, ya con un mensaje que el agente puede mostrar."""

    def __init__(self, message: str, *, status: int | None = None, url: str | None = None):
        super().__init__(message)
        self.status = status
        self.url = url


def _cache_key(url: str, params: dict[str, Any] | None) -> str:
    if not params:
        return url
    order = sorted((str(k), str(v)) for k, v in params.items())
    return url + "?" + "&".join(f"{k}={v}" for k, v in order)


def clear_cache() -> None:
    """Vacía la caché (pruebas y `/refresh` manual)."""
    _CACHE.clear()


def get_json(
    url: str,
    params: dict[str, Any] | None = None,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    use_cache: bool = True,
) -> Any:
    """GET con reintentos exponenciales y caché TTL. Devuelve el JSON decodificado.

    Reintenta 429 y 5xx (los servicios públicos los devuelven de forma intermitente) y nunca
    reintenta 4xx de cliente: un filtro mal escrito debe llegar al agente como error inmediato.
    """
    key = _cache_key(url, params)
    if use_cache:
        hit = _CACHE.get(key)
        if hit and (time.monotonic() - hit[0]) < _CACHE_TTL_SECONDS:
            return hit[1]

    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            response = httpx.get(
                url,
                params=params,
                timeout=timeout,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                follow_redirects=True,
            )
        except httpx.HTTPError as exc:
            last_error = exc
            time.sleep(min(2**attempt * 0.5, 4.0))
            continue

        if response.status_code == 200:
            data = response.json()
            if use_cache:
                _CACHE[key] = (time.monotonic(), data)
            return data

        if response.status_code == 429 or response.status_code >= 500:
            last_error = ApiError(
                f"El servicio respondió {response.status_code}",
                status=response.status_code,
                url=url,
            )
            time.sleep(min(2**attempt * 0.5, 4.0))
            continue

        raise ApiError(
            f"El servicio rechazó la consulta ({response.status_code}): {response.text[:300]}",
            status=response.status_code,
            url=url,
        )

    detail = str(last_error) if last_error else "sin detalle"
    raise ApiError(f"No se pudo consultar {url} tras {retries} intentos: {detail}", url=url)
