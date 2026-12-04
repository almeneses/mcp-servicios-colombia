# CONSTITUTION — MCP Servicios Colombia

> **Verdad central del proyecto.** Este documento define el propósito, el stack, la
> estructura, las convenciones y el flujo de trabajo de `mcp-servicios-colombia`. Si algo aquí
> contradice al código, el código manda **y este archivo se actualiza**.

> ⚠️ **Directiva de mantenimiento:** cada vez que se realicen cambios significativos
> (nuevas funcionalidades, cambios arquitectónicos, adición de clases/módulos o ajustes
> de tecnologías), **se debe actualizar este archivo en el mismo commit** para mantener
> la verdad central del proyecto bien documentada.

---

## 0. Identidad del proyecto

| Campo | Valor |
|-------|-------|
| **Nombre** | MCP Servicios Colombia |
| **Descripción** | Servidores MCP para conectarse con servicios públicos de Colombia. |
| **Repositorio** | https://github.com/almeneses/mcp-servicios-colombia |
| **Autoría** | Alejandro Meneses — almeneses (GitHub) |
| **Licencia** | MIT |
| **Rama principal** | `main` |
| **Estado** | En construcción 🚧 — 2 de 5 servidores listos |

## 1. Propósito y no-propósito

### Propósito

Dar a cualquier agente de IA (Claude, Hermes, Cursor, VS Code) una vía estándar y tipada para
consultar información pública colombiana —contratación, registros, trámites, datos abiertos—
sin que cada usuario tenga que escribir el scraping o los filtros a mano.

### No-propósito

- No es un frontend ni un dashboard: es una capa de herramientas para agentes.
- No reemplaza a los sistemas oficiales ni es fuente de verdad legal.
- No automatiza trámites que exigen autenticación con cédula o certificado sin que el usuario
  aporte sus propias credenciales.
- No hace pagos, no radica solicitudes y no actúa en nombre del usuario ante entidades.

## 2. Alcance

### Dentro del alcance

- Un módulo por servicio público en `src/mcp_servicios_co/servers/`.
- Herramientas MCP de solo lectura sobre APIs públicas (preferiblemente datos abiertos).
- Cliente HTTP compartido con reintentos, timeouts y caché.
- Pruebas unitarias (sin red) y de integración (contra la API real, marcadas `live`).

### Fuera del alcance (por ahora)

- Escritura o envío de información a entidades.
- Autenticación con certificado digital (DIAN) hasta que exista un caso de uso definido.
- Servicios que dependen de captcha sin API oficial (RUES queda bloqueado por esto).

## 3. Stack técnico

| Categoría | Tecnología |
|-----------|------------|
| **Lenguaje** | Python ≥ 3.10, sin versión clavada (se corre en la última disponible) |
| **Gestor de paquetes y entorno** | [`uv`](https://docs.astral.sh/uv/) — virtualenv creado y gestionado por `uv` |
| **Build backend** | `hatchling` (src-layout) |
| **Paquete Python** | `mcp_servicios_co` |
| **SDK MCP** | [`mcp`](https://pypi.org/project/mcp/) ≥ 2.3 (`MCPServer`, ex-`FastMCP`) |
| **HTTP** | [`httpx`](https://www.python-httpx.org/) |
| **Testing** | [`pytest`](https://docs.pytest.org/) + `pytest-asyncio` |
| **Linting / Formato** | [Ruff](https://docs.astral.sh/ruff/) |
| **Pre-commit** | [pre-commit](https://pre-commit.com) |
| **CI/CD** | [GitHub Actions](.github/workflows/ci.yml) |
| **Dependencias automáticas** | [Dependabot](.github/dependabot.yml) |

> ⚠️ **Regla dura:** toda gestión de dependencias y entornos pasa por `uv`. Está
> **prohibido** `pip` y `requirements.txt`. El virtualenv `.venv/` lo crea `uv sync`.

> 📌 **Versión de Python:** no se fija con `.python-version`. `requires-python` declara el
> **mínimo soportado** (`>=3.10`) y `uv sync` usa la versión más reciente disponible en la
> máquina. La matriz de CI comprueba el mínimo y las versiones nuevas.

## 4. Estructura del repositorio

```text
mcp-servicios-colombia/
├── src/mcp_servicios_co/
│   ├── core/                # cliente HTTP compartido (reintentos, caché, errores)
│   └── servers/             # un módulo por servicio público, cada uno con su MCPServer
├── tests/                   # pruebas (pytest); las `live` golpean APIs reales
├── scripts/                 # utilidades (smoke test sobre stdio)
├── docs/                    # documentación extendida
├── .github/                 # gobernanza (PR/issue templates, CI, Dependabot, labels)
├── CONSTITUTION.md          # este archivo — verdad central
├── README.md                # puerta de entrada pública
├── CONTRIBUTING.md          # guía de contribución
├── CODE_OF_CONDUCT.md       # código de conducta
├── Makefile                 # automatización de tareas
├── pyproject.toml           # metadatos y dependencias (uv)
├── uv.lock                  # lockfile determinista (versionado)
└── .pre-commit-config.yaml  # hooks de calidad
```

## 5. Convenciones de código

- **Estilo:** [PEP 8](https://peps.python.org/pep-0008/) y [PEP 257](https://peps.python.org/pep-0257/),
  impuesto por **Ruff** (`line-length = 100`, comillas dobles).
- **Tipado:** anotaciones en funciones y firmas públicas.
- **Nomenclatura:** `snake_case` (funciones/variables), `PascalCase` (clases),
  `UPPER_CASE` (constantes).
- **Docstrings:** en módulos, clases y funciones públicas, en español.
- **Pruebas:** `pytest` con el patrón **AAA** (*Arrange · Act · Assert*).
- **Idioma:** UI, comentarios, docstrings, README y commits en español; identificadores de
  código en inglés.
- **Reglas propias:**
  - Toda llamada HTTP externa pasa por `core.http.get_json`. Ningún servidor usa `httpx` directo.
  - Cada herramienta devuelve `dict` serializable; los errores de la API se levantan como
    `ApiError` con un mensaje que el agente pueda mostrar sin traducir.
  - Una prueba `live` por servidor: si la API cambia de forma, la CI lo dice.
  - Sin credenciales en el repo; los servicios que las requieran las toman de variables de entorno.

## 6. Calidad y automatización

| Herramienta | Rol | Comando |
|-------------|-----|---------|
| `uv` | Entornos y dependencias | `uv sync` |
| Ruff | Lint + formato | `make lint` / `make format` |
| `pytest` | Pruebas | `make test` / `make test-live` |
| `pre-commit` | Hooks antes de cada commit | `make pre-commit` |
| GitHub Actions | CI (pre-commit + pruebas) | `.github/workflows/ci.yml` |

- Ningún commit se salta los hooks (`--no-verify` está prohibido salvo causa justificada y documentada).
- La **CI debe estar en verde** antes de fusionar un Pull Request.
- Toda dependencia nueva entra con `uv add` / `uv add --dev` (nunca editando `uv.lock` a mano).

## 7. Repositorio y Git

- **Remoto (SSH):** `git@github.com:almeneses/mcp-servicios-colombia.git`
- **Rama principal:** `main`
- **Estrategia de ramas:** `feat/...`, `fix/...`, `docs/...`, `refactor/...`, `test/...`, `chore/...`; integración vía Pull Request.
- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/) —
  `feat:`, `fix:`, `docs:`, `refactor:`, `style:`, `test:`, `chore:`.
- **Identidad git:** automática vía `includeIf`. Todo repo bajo `~/projects/` hereda de
  `~/.gitconfig-personal`:
  - Nombre: `Alejandro Meneses`
  - Correo: `almenesesp@gmail.com`
  - Llave SSH: `~/.ssh/id_ed25519` (`IdentitiesOnly=yes`, registrada en GitHub como `almeneses`)
  - Remotos en **SSH** (`git@github.com:almeneses/<repo>.git`), no HTTPS.

## 8. Flujo diario (commit + push)

```bash
# 1. Ver cambios
git status

# 2. Verificación completa (lint + formato + pruebas)
make check

# 3. Agregar y commitear (los hooks se ejecutan solos)
git add -A
git commit -m "tipo: mensaje descriptivo"

# 4. Subir a GitHub
git push
```

## 9. Historial de decisiones técnicas

| Fecha | Decisión | Motivo |
|-------|----------|--------|
| 2026-12-04 | Elegir Python + MCP SDK oficial para todos los servidores | Es el estándar del ecosistema y arranca sin ceremonia |
| 2026-12-04 | Usar `MCPServer` (`mcp>=2.3`) en vez de `FastMCP` | `FastMCP` fue renombrado en el SDK 2.x |
| 2026-12-04 | `requires-python >=3.10` sin `.python-version` | Librería instalable por terceros: el mínimo importa, no el máximo |
| 2026-12-04 | Adoptar `uv` como gestor único de entornos y dependencias | Reproducibilidad; prohibido `pip`/`requirements.txt` |
| 2026-12-04 | Adoptar Ruff (lint + formato) y pre-commit | Calidad automatizada antes de cada commit |
| 2026-12-04 | Adoptar Conventional Commits | Historial legible y automatizable |
| 2026-12-04 | Adoptar licencia MIT y `CONSTITUTION.md` como fuente única de verdad | Claridad legal y operativa |
| 2026-12-04 | El catálogo de Socrata usa `limit`, no `$limit` | `$limit` en `/api/catalog/v1` devuelve 0 resultados sin error |
| 2026-12-04 | SECOP se sirve desde datos.gov.co, no desde un portal aparte | Evita scraping: `jbjy-vk9h` (SECOP II) y `rpmr-utcd` (Integrado) son Socrata con SoQL |

## 10. Notas y tareas pendientes

- [x] Servidor `datos-gov-co` con `buscar_datasets`, `columnas_dataset`, `consultar_dataset`.
- [x] Servidor `secop` con `contratos_por_entidad`, `contratos_por_proveedor`, `resumen_contratos`.
- [ ] Servidor `simit` (comparendos por documento).
- [ ] Evaluar `rues` (requiere captcha: buscar API oficial o descartar).
- [ ] Publicar en PyPI cuando haya al menos 3 servidores estables.
- [ ] Diagrama de arquitectura en `docs/` (opcional, con Archify).
- [ ] Proteger `main` con PR obligatorio y CI verde.
