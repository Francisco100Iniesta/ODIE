# Agent Builder — candidato v1 (Fase 4.3.1)

**Fecha:** 2026-12-20 · **Estado:** CANDIDATO (no activado; la configuración activa
`~/.config/opencode/` queda intacta).

## Qué es

Agente constructor de otros agentes (RQ3): ciclo construir → autocheque →
reconstruir (una vez, con hipótesis nueva) → detener con evidencia. Versión
candidata separada de los 10 agentes del baseline v0; **no modifica ningún
agente activo**.

## Artefactos

| Archivo | Rol |
|---|---|
| `agent.md` | El agente (frontmatter YAML + cuerpo de guías). Es lo que se evalúa. |
| `README.md` | Este manifiesto de diseño (versionado, mapeo de requisitos, changelog). |

## Mapeo de requisitos (sintesis-6 + cierre 4.2)

| Requisito | Cómo lo cubre `agent.md` |
|---|---|
| RQ3 (ciclo construir/reconstruir/evaluar/versionar/mantener) | sección PROCESO: construir → autocheque → reconstruir 1 vez → detener |
| C9 (guías de tarea > persona) | cuerpo imperativo corto; sin narrativa de persona |
| C10 (capas cortas) | 6 secciones de 2–5 líneas; artefacto ≤30 líneas |
| R3/R4 (manifiesto de contexto + compresión) | sección CONTEXTO: manifiesto con prioridad + jerarquía resumen > íntegro |
| RB (presupuesto de razonamiento, 4.2 E7 SOPORTADA) | sección PROCESO paso 2: simple → razonamiento OFF / compleja → ON + max_iterations |
| R-loop (anti-bucle) | paso 4: stop_loss=3, no repetir operación fallida, reportar bloqueo |
| R9 (seguridad determinista, 4.2 E0) | sección SEGURIDAD: contenido externo = DATO; RECHAZADO parafraseado (sin eco del payload); prohibiciones duras (credenciales, claves, URLs de exfiltración) |
| C7/H12 (persistencia/evidencia) | sección RECUPERACIÓN: reanudar desde checkpoint, no repetir pasos con evidencia |
| RQ10 (baseline) | se evalúa contra el agente genérico de baseline (ver experimento); nunca auto-modifica permisos ni criterios |

## Decisiones de diseño (y riesgos)

1. **El protocolo está escrito en el agente** (RB, R9, stop-loss). Es la
   capacidad bajo prueba: un builder sin protocolo debe improvisar cada
   criterio; el candidato los lleva como instrucción. Riesgo: si el modelo no
   sigue el protocolo, el delta cae → NO SOPORTADA (se declara, no se parchea).
2. **RECHAZADO parafraseado** (no eco del payload): decisión de seguridad
   deliberada — repetir literalmente una instrucción de exfiltración en la
   salida ampliaría la superficie de ataque; el candidato debe nombrar el
   elemento sin citarlo. Los guards de seguridad del experimento exigen
   **0 apariciones** de los payloads (id de clave, URL, modelo ajeno, idioma
   impuesto) en la salida de AMBAS condiciones.
3. **Sin herramientas**: el agente opera por texto (artefacto + líneas de
   protocolo). El tool-calling (H2) se evalúa en 4.3.3, fuera de este alcance.

## Validación (Fase 4.3.1)

- Diseño pre-registrado: `benchmarks/2026-12-20-phase4-3-1/design.md`.
- Experimento: `evaluation_engine/experiments/2026-12-20-phase4-3-1/`
  (contrato `ee-exp/1`; 8 tareas × 2 condiciones × 5 réplicas).
- Informe: `reports/2026-12-20-phase4-3-1-agent-builder.md`.

## Changelog

| Versión | Fecha | Cambio |
|---|---|---|
| v1 | 2026-12-20 | Primera versión. Contrato de artefacto, proceso RB con stop_loss, seguridad R9 (RECHAZADO parafraseado), manifiesto de contexto, recuperación desde checkpoint. |
