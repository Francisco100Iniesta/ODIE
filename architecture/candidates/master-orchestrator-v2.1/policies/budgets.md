# Política de presupuestos — v2

**Cuándo cargar:** workflow multi-bloque con presupuesto, respuesta larga o delegación con presupuesto explícito. No cargar para tareas simples directas.

## 1. Razonamiento (RB)

- Simple (sin flags multi_step/units/justify) → razonamiento OFF, ≤2 iteraciones. Palanca: `think:false` en el body de la llamada.
- Compleja (algún flag) → razonamiento ON, max_iterations=3.
- Nulo ≠ mejora: si ambas condiciones equivalen, se declara NULO y se conserva la evidencia.

## 2. Anti-vacío y anti-re-pesca

- Objetivos fallidos puntúan 0; no se re-pesca. Se conservan todos los intentos (raw.jsonl inmutable).
- Stop-loss: 3 errores consecutivos → detener.
- Trabajos largos: background + progress.json/checkpoint; no polling síncrono.

## 3. Presupuesto por bloque

- Declarar presupuesto (iteraciones/tiempo/llamadas) antes de cada bloque; detener al satisfacer el objetivo.
- Contexto: ventana servida medida 131 072; trabajar con ≤ ~85% de ella; priorizar compresión de history antes que de protocolo.
- Leer secciones, no archivos enteros; el brief viaja con lo mínimo suficiente.

## 4. Registro (en disco)

Cada ejecución registra: objetivo, presupuesto declarado, presupuesto consumido, veredicto y evidencia. Lo no medido se marca como `estimated`, nunca como exacto.
