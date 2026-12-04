# MCP Servicios Colombia

Servidores [MCP (Model Context Protocol)](https://modelcontextprotocol.io) para conectarse con
servicios públicos de Colombia desde cualquier agente de IA (Claude Desktop, Hermes, VS Code,
Cursor, Continue y cualquier cliente que hable MCP).

Cada MCP es un servidor independiente que envuelve una API pública y expone sus datos como
herramientas que el agente puede invocar.

## Estado

| MCP | Servicio | Autenticación | Estado |
|---|---|---|---|
| [`datos-gov-co`](src/mcp_servicios_co/servers/datos_gov_co.py) | [datos.gov.co](https://www.datos.gov.co) (Socrata / datos abiertos) | No requiere | ✅ Listo |
| `secop` | SECOP I/II (contratación pública) | No requiere | 🚧 Planeado |
| `rues` | RUES (registro único empresarial) | Requiere captcha | 🚧 Planeado |
| `simit` | SIMIT (comparendos) | No requiere | 🚧 Planeado |
| `dian` | DIAN (RUT, facturación) | Certificado digital | 🚧 Planeado |

## Instalación

```bash
git clone https://github.com/almeneses/mcp-servicios-colombia.git
cd mcp-servicios-colombia
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

Requiere Python 3.10 o superior.

## Uso

### Claude Desktop

`~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) o
`%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "datos-gov-co": {
      "command": "python",
      "args": ["-m", "mcp_servicios_co.servers.datos_gov_co"]
    }
  }
}
```

### Hermes Agent

```bash
hermes mcp add datos-gov-co --command "python -m mcp_servicios_co.servers.datos_gov_co"
```

### Cualquier otro cliente

El servidor habla MCP sobre stdio: ejecuta
`python -m mcp_servicios_co.servers.datos_gov_co` como proceso hijo y conecta ese stdio.

## Herramientas de `datos-gov-co`

- **`buscar_datasets`** — busca datasets por texto y filtra por categoría, entidad o etiqueta.
- **`consultar_dataset`** — consulta filas de un dataset con filtros estilo SoQL (`where`, `order`,
  `limit`, `offset`), útil para precios, contratos, estadísticas, predios, etc.
- **`columnas_dataset`** — devuelve el esquema (nombres y tipos de columna) para escribir filtros
  correctos.

Ejemplo de conversación:

> "Busca en datos.gov.co los contratos de la Alcaldía de Cali firmados en 2025 y agrupa por
> modalidad."

## Desarrollo

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

Las pruebas con `-m live` golpean las APIs reales; el resto usa respuestas simuladas.

## Estructura

```
src/mcp_servicios_co/
├── core/          # cliente HTTP compartido (reintentos, timeouts, caché)
└── servers/       # un módulo por servicio público, cada uno con su FastMCP
```

Para agregar un servicio nuevo: crea `servers/<servicio>.py` con su propio `FastMCP`, reutiliza
`core.http`, añade pruebas y actualiza la tabla de estado.

## Licencia

MIT — ver [LICENSE](LICENSE).
