# Presupuesto de contexto, tokens, tiempo y razonamiento — v1

**Cuándo cargar este documento:** antes de lanzar un workflow multi-bloque,
una tarea de respuesta larga o una delegación con presupuesto explícito.
No cargarlo para tareas simples directas.

**Base:** 4.2 E7 (RB SOPORTADA: `think:false` en body = palanca de coste
confirmada), 4.3.1 (coste ×1.2–×3.4 del protocolo largo), 4.3.3 (gate ×2.0
no violado; confundo de thinking = hallazgo P0 del EE), síntesis-6 §6
(presupuesto 85% efectivo, umbral 80%).

## 1. Contexto (ventana servida)

- Ventana **medida**: 131 072 (100% VRAM, Ollama 0.40.23). No asumir más.
- H8/H9 **pendientes** (Fase 4.5): no fijar presupuestos absolutos de
  contexto largos; usar solo reglas relativas.
- Reglas relativas (válidas hoy):
  - Usar ≤ ~85% de la ventana servida como tope efectivo de trabajo.
  - Umbral 80% de uso → compresión/resumen de capas (la rutina
    `rt.context_manager` construye el plan; su eficacia es NULO por techo
    — usar como artefacto, no como mejora de calidad).
  - Prioridad de compresión: history > working > context > protocol >
    system (system nunca se compacta).
- Carga progresiva: leer secciones, no archivos enteros; el brief de
  subagente viaja con lo mínimo suficiente (routing.md §6).

## 2. Razonamiento (RB — validado 4.2 E7)

- **Simple** (sin flags multi_step/units/justify) → razonamiento OFF,
  ≤2 iteraciones. Palanca: `think:false` **en el body** de la llamada
  (Ollama 0.40.23; `no_think` en options no funciona).
- **Compleja** (algún flag) → razonamiento ON, `max_iterations=3`.
- Eficiencia de razonamiento = **métrica de primera clase** (4.2/4.3):
  cualquier candidato se compara contra baseline con gate ×2.0 sobre
  thinking/tokens; no premiar protocolos inflados (4.3.1 §7.4).
- **Nulo ≠ mejora:** si ambas condiciones equivalen (techo del control),
  se declara NULO y se conserva la evidencia; no se reinterpreta como
  ganancia (4.2 §4; 4.3.3 §5).

## 3. Tiempo

- Todo bloque declara un presupuesto de tiempo (wall) antes de ejecutar;
  los experimentos de Fase 4 usan ≤14 400 s (4.3.1/4.3.2/4.3.3).
- Stop-loss: 3 errores consecutivos → detener (EE `stop_loss=3`).
- Trabajos largos: ejecutar en background + `progress.json`/checkpoint
  (nativo de EE y de `rt.persistence`); no polling síncrono (4.2 §9).

## 4. Llamadas / tokens

- Declarar nº máximo de llamadas y réplicas antes de ejecutar (EE:
  `max_calls`, presupuesto por condición).
- Anti-vacío y anti-re-pesca: objetivos fallidos puntúan 0; se conservan
  todos los intentos (`raw.jsonl` inmutable).
- **Conocimiento de fallo de presupuesto (4.2/4.3.3, declarado):**
  1. "thinking largo para el topado" (réplica trunca aunque la sonda esté bien);
  2. "bucle no terminante" (thinking consume TODO el presupuesto, respuesta 0).
  El piso de réplicas (≥800 tokens) no protege contra estas dos clases;
  en el EE el arreglo (re-sonda ante truncas) **pende de aprobación** —
  hasta entonces, marcar como limitación los veredictos de respuesta larga.

## 5. Presupuesto de planificación (anti-sobreplanificación)

- Máximo 3 bloques por objetivo (regla de esta fase); si se necesita más,
  dividir el objetivo, no alargar el plan.
- Planificar solo el siguiente bloque en detalle (carga progresiva del
  plan); el resto queda como intención + criterio de aceptación.
- No re-planificar sin nueva evidencia en disco.

## 6. Registro

Cada ejecución registra (en disco, no en memoria): objetivo, presupuesto
declarado, presupuesto consumido, veredicto y evidencia. Lo no medido se
marca como estimado (`measured: "estimated"`), nunca como exacto (principio
de exactitud, routines README §"Principio de exactitud").
