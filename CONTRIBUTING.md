# Contribuir a MCP Servicios Colombia

Gracias por el interés. Este proyecto envuelve APIs públicas colombianas para que los agentes
de IA las puedan consultar; la calidad importa más que la velocidad.

Antes de empezar, lee [`CONSTITUTION.md`](CONSTITUTION.md): es la fuente única de verdad del
proyecto (stack, convenciones, flujo).

## Entorno

```bash
git clone git@github.com:almeneses/mcp-servicios-colombia.git
cd mcp-servicios-colombia
make dev        # uv sync + hooks de pre-commit
make check      # lint + formato + pruebas
```

Requiere [`uv`](https://docs.astral.sh/uv/). No se usa `pip` ni `requirements.txt`.

## Ramas y commits

- Ramas: `feat/...`, `fix/...`, `docs/...`, `refactor/...`, `test/...`, `chore/...`.
- Commits: [Conventional Commits](https://www.conventionalcommits.org/), en imperativo.
- Un PR = un cambio con un propósito. Si de paso tocas otra cosa, sepáralo.

## Agregar un servidor nuevo

1. Crea `src/mcp_servicios_co/servers/<servicio>.py` con su propio `MCPServer`.
2. Usa `core.http.get_json` para todas las llamadas; nunca `httpx` directo.
3. Escribe pruebas unitarias (sin red) y **una** `live` marcada con `@pytest.mark.live`
   que consulte la API real.
4. Registra el `[project.scripts]` correspondiente en `pyproject.toml`.
5. Actualiza la tabla de estado del README y la sección 10 de `CONSTITUTION.md`.

## Qué revisa un PR

- `make check` en verde y CI verde.
- Prueba `live` incluida: si la API cambia, queremos enterarnos en CI, no en producción.
- Mensajes de error en español y accionables (el usuario final es un agente que los repite).
- Sin secretos, sin datos personales, sin artefactos pesados.

## Reportar un bug

Abre un issue con la plantilla. Incluye: qué herramienta invocaste, con qué argumentos, qué
devolvió y qué esperabas. Si es un servidor nuevo que quieres que exista, usa la plantilla de
funcionalidad.
