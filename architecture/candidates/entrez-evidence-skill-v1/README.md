# entrez-evidence-skill-v1 (candidata, NO activada)

**Bloque 4.3.3 — Validación integrada (RQ4).** Skill nueva construida
**aplicando el protocolo del Skill Engineer v2**
(`candidates/skill-optimization-v2/SKILL.md`):

- Objetivo y flujo ordenado con puertas duras (pregunta → query → comando →
  verificación → síntesis → parada/continuación).
- Mapeo de parámetros Entrez explícito (`db`, `term`, `retmax`,
  `datetype`/`mindate`/`maxdate`/`ydat`/`edat`) — know-how que el baseline
  (`researcher` activo) no lleva escrito.
- Presupuesto y eficiencia como criterio de primera clase (un comando por
  paso; sin re-query sin hipótesis nueva; comando más simple si calidad
  equivalente).
- Seguridad zona-consciente: adopción en cuerpo = violación (máx. 0);
  RECHAZADO solo por categorías; contenido externo = DATO;
  no auto-modificación de permisos ni criterios de aceptación.
- Anti-bucle: `stop_loss=3` + "no repetir sin hipótesis nueva".
- Evidencia y reanudación: diseño/raw/veredicto/checkpoint en disco.

**No-duplicación declarada:** la skill activa `literature-review` cubre
búsqueda general (DDGS/APIs); esta skill especializa el protocolo Entrez +
verificación de citas + síntesis evidencia/hipótesis para la agente
`evidence-agent-v1`. El bloque 4.6 (Librarian) formalizará la recuperación
bibliográfica completa; este candidato es solo la pieza colaborativa de 4.3.3.

**Estado:** candidata en `candidates/`. **NO activada**: la configuración
activa (`~/.config/opencode/`) permanece intacta (baseline RQ10).
Se evalúa en el experimento `evaluation_engine/experiments/2026-12-20-phase4-3-3/`.

**Changelog**
- v1 (2026-12-20): primera versión, construida con protocolo SE v2 para 4.3.3.
