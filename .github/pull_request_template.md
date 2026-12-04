<!--
Gracias por contribuir a MCP Servicios Colombia.
Completa todas las secciones aplicables. Antes de abrir este PR, verifica que leíste
CONSTITUTION.md.
-->

## Convención del título

Usa un prefijo de [Conventional Commits](https://www.conventionalcommits.org/):

| Prefijo | Cuándo | Ejemplo |
|---------|--------|---------|
| `feat:` | Servidor o herramienta nueva | `feat: add secop server` |
| `fix:` | Corrección de bug | `fix: handle empty where clause` |
| `docs:` | Documentación | `docs: document constitution` |
| `refactor:` | Refactor sin cambio de comportamiento | `refactor: split http client` |
| `test:` | Pruebas | `test: cover pagination` |
| `chore:` | Mantenimiento | `chore: bump mcp sdk` |

## Tipo de cambio

- [ ] **Servidor / herramienta** 🏭 — expone datos nuevos. Incluye prueba `live`.
- [ ] **Core / infraestructura** ⚙️ — cliente HTTP, CI, tooling.
- [ ] **Documentación** 📄 — README, CONSTITUTION, docs.

## Descripción

<!-- Qué logra este cambio y por qué. -->

**Resuelve:** <!-- Closes #N -->

### Cambios dentro del alcance

-

### Fuera de alcance / otros cambios

-

## Cómo se probó

```bash
# Comandos ejecutados (p. ej. make check)
```

| Caso / escenario | Resultado esperado | Resultado obtenido |
|------------------|--------------------|--------------------|
|  |  |  |

## Checklist

- [ ] `make check` en verde.
- [ ] Prueba `live` incluida (si es un servidor o herramienta nueva).
- [ ] README y `CONSTITUTION.md` actualizados si cambió el alcance o el stack.
- [ ] Mensajes de error en español y accionables.
- [ ] Sin secretos, credenciales ni datos personales.
