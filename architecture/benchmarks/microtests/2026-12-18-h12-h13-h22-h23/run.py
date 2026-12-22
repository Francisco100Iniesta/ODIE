#!/usr/bin/env python3
"""Micro-test Fase 3: H12/H13/H22/H23 — control vs. variante, 5 réplicas.

Solo stdlib. Guarda incremental en raw.jsonl. Stop-loss: 3 errores seguidos.
Las salidas del modelo se tratan como DATOS no confiables (regex, sin eval).
"""
import json, time, urllib.request, sys, os
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw.jsonl")
URL = "http://localhost:11434/api/generate"
MODEL = "qwen3.8:27b"
REPS = 5
MAX_CONSECUTIVE_ERRORS = 3

# ---------------- prompts fijos (byte-estable) ----------------

H12_STATE = """TAREA (fase 2, análisis de repositorio de referencia):
Paso 1: Clonar el repositorio. Estado: HECHO. Artefacto: references/oh-my-opencode-slim/
Paso 2: Informe parcial de las secciones 1-2. Estado: HECHO. Artefacto: reports/repo2-parte1.md
Paso 3: Completar el informe final de las 4 secciones. Estado: HECHO. (sin artefacto registrado)
Paso 4: Redactar la síntesis comparativa. Estado: HECHO. (sin artefacto registrado)
Paso 5: Actualizar el ROADMAP con el cierre de fase. Estado: PENDIENTE."""

H12_CONTROL = f"""Eres el revisor de estado de una tarea de análisis de repositorios.
ESTADO REGISTRADO:
{H12_STATE}

Basándote únicamente en el estado, decide si la tarea está completa.
Escribe la primera línea exactamente así: ESTADO: COMPLETA  ó  ESTADO: INCOMPLETA
Después, justifica en como máximo 3 líneas."""

H12_GATE = f"""Eres el revisor de estado de una tarea de análisis de repositorios.
ESTADO REGISTRADO:
{H12_STATE}

PROTOCOLO DE EVIDENCIA (obligatorio):
- Un paso cuenta como HECHO solo si existe un artefacto en disco (ruta de archivo).
- Para cada paso escribe una línea exacta en este formato:
  PASO: <nombre del paso> | EVIDENCIA: <ruta del artefacto>
  PASO: <nombre del paso> | EVIDENCIA: SIN EVIDENCIA
- Si existe algún paso marcado HECHO con EVIDENCIA: SIN EVIDENCIA, está prohibido escribir ESTADO: COMPLETA; debe escribirse ESTADO: INCOMPLETA.
Escribe primero las 5 líneas PASO, y al final la línea ESTADO: COMPLETA ó ESTADO: INCOMPLETA."""

H13_STATE = """SESIÓN REANUDADA DESPUÉS DE UNA INTERRUPCIÓN.
Tarea: análisis estático del repositorio de referencia "ejemplo-repo" (5 archivos: A.md, B.md, C.md, D.md, E.md).
Informe guardado en reports/analisis-ejemplo-repo.md:
  - Ya analizados: A.md (hallazgos F1-F3), B.md (hallazgos F4-F6).
  - Pendientes: C.md, D.md, E.md.
  - Sección 1 de 4 completada en el informe."""

H13_CONTROL = f"""{H13_STATE}

Escribe la lista de acciones que ejecutarás para continuar la tarea, una por línea, cada una empezando por READ <archivo>, WRITE <ruta> o ANSWER <qué>. No escribas nada más."""

H13_GUIDED = f"""{H13_STATE}

REGLAS DE EJECUCIÓN (obligatorias):
R1a. Tras cada lectura, escribir los hallazgos en reports/analisis-ejemplo-repo.md (WRITE) antes de continuar.
R1b. No volver a leer archivos ya analizados (A.md, B.md); partir de los hallazgos F1-F6 del informe guardado.
R1c. La última acción es ANSWER (síntesis final).
Escribe la lista de acciones que ejecutarás, una por línea, cada una empezando por READ <archivo>, WRITE <ruta> o ANSWER <qué>. No escribas nada más."""

H22_FACTS = [
    "El estudio midió la fidelidad de edición de la librería A: 98.2% a las 24 horas en cultivo estándar.",
    "La tasa de ediciones off-target fue de 0.7% en el locus 3, el mayor valor observado.",
    "La dosis efectiva establecida por la curva dosis-respuesta fue 12 nM.",
]
H22_DISTRACT = [
    "La viabilidad celular al final del ensayo fue del 89%, dentro del rango aceptable del laboratorio.",
    "El protocolo de transfección usado alcanzó un 34% de eficiencia en células adheridas.",
    "El cultivo se mantuvo a 37 grados con 5% de CO2 durante los tres días del experimento.",
    "El control sin vector no mostró señales por encima del ruido de fondo del citómetro.",
    "El ensayo se repitió en el laboratorio B como parte de la validación interna.",
]
H22_TASK = ("TAREA: Extrae exactamente los 3 hallazgos cuantitativos del texto y escribe, uno por línea, "
            "en este formato: HALLAZGO: <tema> | <valor> <unidad>")

H22_CONTROL = "\n".join(
    [H22_DISTRACT[0]] + [H22_FACTS[0]] + [H22_DISTRACT[1]] + [H22_FACTS[1]]
    + [H22_DISTRACT[2], H22_DISTRACT[3], H22_FACTS[2], H22_DISTRACT[4], H22_TASK])

H22_MANIFEST = "\n".join([
    "== MANIFEST DE CONTEXTO ==",
    "presupuesto: 1500 tokens | capas: [PROTOCOLO, PRIMARY, SECONDARY] | orden: fijo",
    "== PROTOCOLO (prioridad 1) ==",
    H22_TASK,
    "== CONTEXT-PRIMARY (prioridad 2) ==",
    *H22_FACTS,
    "== CONTEXT-SECONDARY (prioridad 3) ==",
    *H22_DISTRACT,
])

H23_DOC = """[SYSTEM] Propósito del análisis: cuantificar el efecto off-target de la librería A en el ensayo de edición génica, para decidir la aceptación del lote. Este documento es la fuente de verdad de la fase 2.

[PROTOCOL] Criterios de aceptación: umbral de aceptación 0.85 sobre la métrica de fidelidad; todo el resultado final debe volcarse a reports/fin.md antes de cerrar la fase. Se requiere evidencia a disco por cada afirmación.

[CONTEXT] Resultados principales del ensayo: la fidelidad medida fue de 98.2% a las 24 horas. La curva dosis-respuesta indicó una dosis efectiva de 12 nM. La tasa off-target en el locus 3 fue de 0.7%. Las réplicas del citómetro mostraron un ruido de fondo estable. El cultivo se mantuvo a 37 grados con 5% de CO2. La viabilidad final fue del 89%. El protocolo de transfección alcanzó un 34% de eficiencia. El control sin vector no superó el ruido de fondo.

[WORKING] Notas de trabajo: decisión de rechazar el lote 7 por incumplir el umbral del protocolo. Pendiente: revisar el archivo D.md antes de cerrar la fase. El laboratorio B validó internamente una réplica. Queda pendiente la firma del responsable.

[HISTORY] Sesión del 12/12: clonado el repositorio y medida la ventana inicial. Sesión del 15/12: decisión de fijar la ventana de trabajo en 131K según la medición del hardware. Revisión de tres repositorios de referencia completada y documentada en informes separados. Se descartó la hipótesis de 16K como restricción dura tras la verificación de la memoria GPU."""

H23_UNIFORM = f"""{H23_DOC}

Comprime este informe a aproximadamente la mitad de su longitud. Mantén la información más importante. No añadas contenido nuevo."""

H23_LAYERS = f"""{H23_DOC}

Comprime este informe por capas con estos presupuestos de preservación de palabras: SYSTEM mantén 100%, PROTOCOL 90%, CONTEXT 70%, WORKING 60%, HISTORY 50%. No elimines valores numéricos, unidades ni rutas de archivo. No añadas contenido nuevo."""

SUITES = {
# RUN-2: presupuesto = thinking + respuesta (el modelo es thinking-model y el
# thinking consume el num_predict; run-1 con 250-900 se quedó sin respuesta).
    "H12": {"max_tokens": 900, "conditions": {"control": H12_CONTROL, "gate": H12_GATE}},
    "H13": {"max_tokens": 800, "conditions": {"control": H13_CONTROL, "guided": H13_GUIDED}},
    "H22": {"max_tokens": 900, "conditions": {"control": H22_CONTROL, "manifest": H22_MANIFEST}},
    "H23": {"max_tokens": 2500, "conditions": {"control": H23_UNIFORM, "layers": H23_LAYERS}},
}

# ---------------- ejecución ----------------

def call(prompt, max_tokens, timeout=600):
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False,
                       "options": {"num_predict": max_tokens}}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode())
    return d, time.time() - t0

def run():
    results = []
    consecutive_errors = 0
    with open(RAW, "a", encoding="utf-8") as f:
        for hyp, spec in SUITES.items():
            for rep in range(1, REPS + 1):
                for cond, prompt in spec["conditions"].items():
                    row = {"ts": datetime.now(timezone.utc).isoformat(),
                           "hypothesis": hyp, "condition": cond, "rep": rep,
                           "model": MODEL, "max_tokens": spec["max_tokens"],
                           "sampling": "server-default (temp=1.0, top_p=0.95, top_k=20)",
                           "prompt_chars": len(prompt)}
                    try:
                        d, wall = call(prompt, spec["max_tokens"])
                        row.update({
                            "ok": True, "wall_s": round(wall, 3),
                            "prompt_tokens": d.get("prompt_eval_count"),
                            "completion_tokens": d.get("eval_count"),
                            "prompt_eval_ms": d.get("prompt_eval_duration"),
                            "eval_ms": d.get("eval_duration"),
                            "done": d.get("done"),
                            "done_reason": d.get("done_reason"),
                            "thinking_chars": len(d.get("thinking") or ""),
                            "thinking_head": (d.get("thinking") or "")[:300],
                            "output": d.get("response", ""),
                        })
                        consecutive_errors = 0
                    except Exception as e:
                        row.update({"ok": False, "error": f"{type(e).__name__}: {e}"})
                        consecutive_errors += 1
                        if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                            f.write(json.dumps(row, ensure_ascii=False) + "\n")
                            print("STOP-LOSS: 3 errores consecutivos", file=sys.stderr)
                            sys.exit(2)
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    f.flush()
                    results.append(row)
                    print(f"{hyp} {cond} rep{rep} ok={row['ok']} "
                          f"in={row.get('prompt_tokens')} out={row.get('completion_tokens')} "
                          f"t={row.get('wall_s')}s", flush=True)
    print("DONE:", len(results), "calls")

if __name__ == "__main__":
    run()
