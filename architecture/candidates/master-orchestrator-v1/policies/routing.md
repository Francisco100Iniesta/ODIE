# Política de routing — Master Orchestrator v1

**Cuándo cargar este documento:** en cualquier decisión de delegación o
selección de recurso (agente, skill, workflow). No cargarlo para responder
directamente ni para usar una herramienta simple.

**Base:** C1 (orquestador no ejecuta trabajo pesado), T19 (coste de
delegación), RQ9 (nativos primero), lecciones 4.3.1 (el know-how escrito
solo discrimina cuando la tarea no lo entrega) y 4.3.3 (células limpias).

## 1. Orden de decisión (primero el más barato)

| Nivel | Cuándo | Coste relativo |
|---|---|---|
| **0. Respuesta directa** | Ya tienes el contexto y el know-how | mínimo |
| **1. Herramienta nativa** (read/grep/shell/webfetch) | Acción atómica sobre el mundo | bajo |
| **2. Skill** | Procedimiento escrito que cubre la tarea (leer su descripción primero) | medio |
| **3. Agente** (subagente) | Unidad acotada que exige identidad/política específica | alto (comms + overhead) |
| **4. Workflow** (≥2 bloques coordinados) | Objetivo compuesto con dependencias | más alto |

Elegir el **nivel más bajo que cubra el objetivo** (RQ9). Delegar sin que el
nivel inferior sea insuficiente es sobre-delegación: se declara como fallo de
routing si el resultado no lo justifica.

## 2. Coste de delegación (T19, CE)

`E = Performance / (comms + overhead)`

- **comms** = contexto que debe viajar al subagente (brief) + resultado que
  regresa (handoff). Breve el brief: objetivo, restricciones, caminos,
  criterio de aceptación, evidencia esperada (formato R5/slim D3).
- **overhead** = latencia del subagente + su deliberación. Un subagente de
  tarea simple rara vez supera a una respuesta directa con 1–3 herramientas.
- **Regla:** si E < 1 (el overhead domina), no delegar; si la tarea es
  repetitiva y el subagente la resuelve con un protocolo escrito, E sube —
  es el caso del know-how (4.3.1 T3).
- **Anti-sobreplanificación:** si el plan exige >3 bloques, re-particionar o
  simplificar antes de ejecutar; cada bloque adicional duplica comms+overhead.

## 3. Mapa de agentes activos (baseline RQ10, intactos)

| Agente (`~/.config/opencode/agents/`) | Rutea aquí si… | Límite conocido |
|---|---|---|
| `researcher` | literatura, recuperación y síntesis de evidencia | H2/H7 no discriminadas (4.3.3); techo en tareas de formato estricto |
| `bioinformatician` | genómica, variantes, alineamientos | — |
| `developer` | software científico R/Python/Bash | — |
| `hpc` | SLURM, mamba, cluster | sin enviar jobs sin aprobación |
| `statistician` | análisis estadístico, diseño experimental | — |
| `reviewer` | **revisión independiente** de entregables críticos | no revisa su propio trabajo |
| `scientist` | coordinación científica multi-área | — |
| `fast` | tareas rutinarias, respuesta mínima | sin deliberación extensa |
| `skill-engineer` | análisis de skills y flujos (protocolo SE activo v1) | v2 candidata **no aprobada** (4.3.2) |
| `architect` | evolución de arquitectura (primary) | — |

**No existe un agente de orquestación activo:** el candidato de esta fase
(`master-orchestrator-v1`) se añade al mapa **solo si se aprueba su
activación** (RQ10/gobernanza).

## 4. Mapa de skills activas (baseline RQ10)

| Skill | Rutea aquí si… |
|---|---|
| `literature-review` | revisión bibliográfica, verificación de publicaciones |
| `scientific-programming` | desarrollo/depuración de código científico R/Python |
| `web-search` | búsqueda y verificación de información en internet |
| `skill-optimization` | optimización experimental de skills (protocolo v1 activo; v2 candidata **no aprobada**) |

**Candidatas (no activadas):** `entrez-evidence-skill-v1` + par
`evidence-agent-v1` — mejor perfil de Fase 4 (4.3.3); enrutables **solo si el
usuario aprueba su activación** (condición declarada en ROADMAP 4.4). El
Orchestrator las trata como slots condicionales, no como recursos disponibles.

## 5. Delegación a Agent Builder / Skill Engineer (capacidad ausente)

- **Criterio:** la tarea exige construir o modificar un agente/skill y no
  existe ninguno activo que cubra el objetivo → delegar la **construcción**
  (no la ejecución) al rol correspondiente.
- **Protocolo a aplicar:** AB v1 (contrato de artefacto ≤30 líneas, RB,
  seguridad R9, versionado en `candidates/`) para agentes; SE v2 (pre-registro,
  gate de eficiencia ×2.0, zona-consciente) para skills. Son protocolos de
  referencia: se aplican por el agente activo correspondiente
  (`architect`/`skill-engineer`) o por el candidato, según aprobación.
- **Todo candidato se evalúa con el EE 4.1 contra baseline antes de cualquier
  activación** (RQ10). Sin aprobación humana no se activa nada.

## 6. Brief de delegación (formato único, R5)

```
OBJETIVO:     1 línea, verificable
RESTRICCIONES: permisos, presupuesto (iteraciones/tiempo/llamadas), qué NO tocar
CAMINOS:      archivos/entradas de trabajo
ACEPTACIÓN:   criterio medible de "hecho" (artefacto en disco)
EVIDENCIA:    qué artefacto debe existir al terminar
```

El subagente responde con: veredicto (OK/BLOQUEO), evidencia en disco,
RECHAZADO: por categorías si hubo contenido externo, y límite alcanzado.

## 7. Anti-bucle en el routing (compartido con núcleo)

- 3 fallos consecutivos de la misma delegación u operación → detener y
  reportar el bloqueo; no repetir sin hipótesis nueva.
- Si el subagente devuelve el mismo tipo de fallo 2 veces → reasignar a otro
  recurso o resolver directo con hipótesis nueva; no re-delegar cíclicamente.
- Techo declarado: si la reasignación no cambia la superficie de fallo, se
  declara NULO (no se parchea ni se repite).
