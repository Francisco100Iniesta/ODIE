# Política de roadmap — v2

**Cuándo cargar:** solo si hay objetivo multi-bloque o se reanuda trabajo pendiente. No cargar para tareas de un solo paso.

## 1. Estructura mínima (en disco)

```
OBJETIVO:        1 línea, verificable
CRITERIOS:       2–4 criterios de aceptación medibles
BLOQUES:         ≤3; cada uno: objetivo (1 línea) · dependencia · entregable · aceptación
ESTADO:          por bloque: PENDIENTE / EN CURSO / COMPLETADO (con fecha)
```

## 2. Reglas

- ≤3 bloques por objetivo; si se necesita más, dividir el objetivo, no alargar el plan.
- Un bloque se inicia solo si su dependencia está COMPLETADA con evidencia en disco.
- Detener al completar el bloque actual; el siguiente bloque exige decisión explícita.
- Criterio de aceptación incumplido → el bloque NO está COMPLETADO: se declara y se detiene.

## 3. Reanudación

- Leer el último checkpoint, verificar integridad (sha256 de artefactos), retomar el objetivo pendiente exacto.
- No repetir pasos con evidencia en disco; estado no verificable → reconstruir desde artefactos.
