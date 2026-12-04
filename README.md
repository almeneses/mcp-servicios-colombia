# MCP Servicios Colombia

[![CI](https://github.com/almeneses/mcp-servicios-colombia/actions/workflows/ci.yml/badge.svg)](https://github.com/almeneses/mcp-servicios-colombia/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Servidores [MCP (Model Context Protocol)](https://modelcontextprotocol.io) para conectarse con
servicios públicos de Colombia desde cualquier agente de IA (Claude Desktop, Hermes, VS Code,
Cursor, Continue y cualquier cliente que hable MCP).

Cada MCP es un servidor independiente que envuelve una API pública y expone sus datos como
herramientas que el agente puede invocar.

## Tabla de contenido

- [Estado](#estado)
- [Instalación](#instalación)
- [Uso](#uso)
- [Herramientas de `datos-gov-co`](#herramientas-de-datos-gov-co)
- [Desarrollo](#desarrollo)
- [Estructura](#estructura)
- [Cómo contribuir](#cómo-contribuir)
- [Licencia](#licencia)

## Estado

| MCP | Servicio | Autenticación | Estado |
|---|---|---|---|
| [`datos-gov-co`](src/mcp_servicios_co/servers/datos_gov_co.py) | [datos.gov.co](https://www.datos.gov.co) (Socrata / datos abiertos) | No requiere | ✅ Listo |
| [`secop`](src/mcp_servicios_co/servers/secop.py) | [SECOP II / SECOP Integrado](https://www.datos.gov.co) (contratación pública) | No requiere | ✅ Listo |
| `rues` | RUES (registro único empresarial) | Requiere captcha | 🚧 Planeado |
| `simit` | SIMIT (comparendos) | No requiere | 🚧 Planeado |
| `dian` | DIAN (RUT, facturación) | Certificado digital | 🚧 Planeado |

## Instalación

Requiere Python 3.10 o superior y [`uv`](https://docs.astral.sh/uv/) (crea y gestiona el
entorno virtual; no hace falta activarlo a mano).

```bash
git clone https://github.com/almeneses/mcp-servicios-colombia.git
cd mcp-servicios-colombia
uv sync          # crea .venv e instala dependencias desde uv.lock
```

Para desarrollo: `make dev` (sync + hooks de pre-commit).

## Uso

### Claude Desktop

`~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) o
`%APPDATA%\Claude\claude_desktop_config.json` (Windows). `uv run` resuelve el entorno solo:

```json
{
  "mcpServers": {
    "datos-gov-co": {
      "command": "uv",
      "args": [
        "run",
        "--directory", "/ruta/a/mcp-servicios-colombia",
        "python", "-m", "mcp_servicios_co.servers.datos_gov_co"
      ]
    }
  }
}
```

### Hermes Agent

```bash
hermes mcp add datos-gov-co --command "uv run --directory /ruta/a/mcp-servicios-colombia python -m mcp_servicios_co.servers.datos_gov_co"
```

### Cualquier otro cliente

El servidor habla MCP sobre stdio: ejecuta
`uv run --directory <repo> python -m mcp_servicios_co.servers.datos_gov_co` como proceso hijo
y conecta ese stdio.

## Herramientas de `secop`

- **`contratos_por_entidad`** — contratos de una alcaldía, gobernación, hospital… por nombre o
  NIT, con rango de fechas y valor mínimo.
- **`contratos_por_proveedor`** — contratos adjudicados a una empresa o persona por nombre,
  NIT o cédula.
- **`resumen_contratos`** — suma y cuenta agrupadas por modalidad, entidad, proveedor o mes
  (la agregación se hace en el servidor con SoQL, sin traer las filas).

Cambia `dataset: "secop2"` (contratos electrónicos) por `dataset: "integrado"` para incluir
también SECOP I.

## Herramientas de `datos-gov-co`

- **`buscar_datasets`** — busca datasets por texto y filtra por categoría del portal.
- **`columnas_dataset`** — devuelve el esquema (nombre técnico, nombre legible y tipo) de un
  dataset, necesario para escribir filtros correctos.
- **`consultar_dataset`** — consulta filas con SoQL (`where`, `select`, `order`, `limit`,
  `offset`): contratos, precios, estadísticas, predios, etc.

Ejemplo de conversación:

> "Busca en datos.gov.co los contratos de la Alcaldía de Cali firmados en 2025 y agrupa por
> modalidad."

## Desarrollo

```bash
make dev        # entorno + hooks
make check      # lint + formato + pruebas (lo mismo que corre la CI)
make test-live  # incluye las pruebas que golpean las APIs reales
```

Equivalente sin `make`:

```bash
uv sync --all-extras
uv run ruff check .
uv run ruff format --check .
uv run pytest -m "not live"
```

Las pruebas marcadas con `live` consultan las APIs reales: son las que detectan cambios de
esquema o comportamientos silenciosos de los portales.

## Estructura

```
src/mcp_servicios_co/
├── core/          # cliente HTTP compartido (reintentos, timeouts, caché)
└── servers/       # un módulo por servicio público, cada uno con su MCPServer
```

Para agregar un servicio nuevo: crea `servers/<servicio>.py` con su propio `MCPServer`, reutiliza
`core.http`, añade pruebas (incluida una `live`) y actualiza la tabla de estado. Los detalles
están en [`CONTRIBUTING.md`](CONTRIBUTING.md) y las reglas del proyecto en
[`CONSTITUTION.md`](CONSTITUTION.md).

## Cómo contribuir

Lee [`CONTRIBUTING.md`](CONTRIBUTING.md). Los PR usan
[Conventional Commits](https://www.conventionalcommits.org/) y deben pasar `make check` y la CI.

## Licencia

MIT — ver [LICENSE](LICENSE).
