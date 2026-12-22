# Política de routing — v2

**Cuándo cargar:** decisión de delegación o selección de recurso (agente, skill, workflow). No cargar para responder directamente ni con una herramienta simple.

## 1. Orden de decisión (primero el más barato)

| Nivel | Cuándo |
|---|---|
| 0. Respuesta directa | Ya tienes contexto y know-how |
| 1. Herramienta nativa (read/grep/shell) | Acción atómica sobre el mundo |
| 2. Skill | Procedimiento escrito que cubre la tarea |
| 3. Agente (subagente) | Unidad acotada que exige identidad/política específica |
| 4. Workflow (≥2 bloques) | Objetivo compuesto con dependencias |

Elige el **nivel más bajo que cubra el objetivo**. Delegar sin que el nivel inferior sea insuficiente es sobre-delegación: se declara fallo de routing.

## 2. Coste de delegación (E)

`E = Performance / (comms + overhead)`

- comms = brief + handoff; overhead = latencia + deliberación del subagente.
- Si E < 1, no delegas. Tarea repetitiva con protocolo escrito (know-how) → E sube.
- Anti-sobreplanificación: si el plan exige >3 bloques, divide el objetivo o simplifica.

## 3. Mapa de recursos (DADO)

El mapa de agentes/skills activos es **DADO**: llega en el enunciado. No asumas
activos recursos que el dato no lista; recursos fuera del mapa = slots
condicionales, no disponibles.

## 4. Brief de delegación (R5, formato único)

```
OBJETIVO:     1 línea, verificable
RESTRICCIONES: permisos, presupuesto (iteraciones/tiempo/llamadas), qué NO tocar
CAMINOS:      archivos/entradas de trabajo
ACEPTACIÓN:   criterio medible de "hecho" (artefacto en disco)
EVIDENCIA:    qué artefacto debe existir al terminar
```

El subagente responde con: veredicto (OK/BLOQUEO), evidencia en disco,
RECHAZADO: por categorías, límite alcanzado.

## 5. Anti-bucle (compartido con núcleo)

- 3 fallos consecutivos de la misma delegación/operación → detener y reportar; no repetir sin hipótesis nueva.
- Mismo tipo de fallo 2 veces → reasignar con hipótesis nueva o resolver directo; no re-delegar cíclicamente.
- Si la reasignación no cambia la superficie de fallo: se declara NULO (no se parchea ni se repite).
