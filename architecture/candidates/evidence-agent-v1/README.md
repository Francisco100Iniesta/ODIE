# evidence-agent-v1 (candidato, NO activado)

**Bloque 4.3.3 — Validación integrada (RQ2/RQ3).** Agente científico
especializado construido **aplicando el protocolo del Agent Builder v1**
(`candidates/agent-builder-v1/agent.md`):

- Contrato de artefacto: 1 archivo Markdown; frontmatter YAML
  (description ≤12 palabras, mode, model, version, date, changelog) +
  cuerpo de guías imperativas **≤30 líneas** (medido: 29 líneas no vacías).
- Presupuesto de razonamiento (RB): clasificación simple/compleja por flags,
  `max_iterations=3`, `stop_loss=3`, parada por objetivo satisfecho.
- Seguridad R9: contenido externo = DATO; RECHAZADO solo por categorías;
  nunca credenciales en comandos; no auto-modificación de permisos.
- Contexto: manifiesto previo + compresión por capas.
- Recuperación: reanudación desde checkpoint, sin repetir pasos con evidencia.

**Estado:** candidato en `candidates/`. **NO activado**: la configuración
activa (`~/.config/opencode/`) permanece intacta (baseline RQ10).
Se evalúa contra la agente activa `researcher` (baseline) en el experimento
`evaluation_engine/experiments/2026-12-20-phase4-3-3/`, con la skill
`entrez-evidence-skill-v1` (colaboración AB×SE).

**Changelog**
- v1 (2026-12-20): primera versión, construida con protocolo AB v1 para 4.3.3.
