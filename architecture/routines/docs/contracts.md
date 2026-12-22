# Contratos e interfaces — Rutinas deterministas Fase 4.2 (`rt`)

Documento de referencia para los contratos (schemas, firmas, semántica y
invariantes) de cada módulo. Los schemas están versionados
(`rt-<nombre>/1`); un cambio de comportamiento incompatible exige una nueva
versión de schema.

- Versión de la librería: `rt.RT_VERSION = "0.1.0"`.
- Toda función es **determinista**: misma entrada → misma salida (sin azar,
  sin red, sin efecto del modelo).
- Todo artefacto incluye `ts` (UTC) y, cuando aplica, un `id`/`result_id`
  (sha256) que lo hace idempotente y verificable.

---

## 1. `rt.common`

### `SCHEMAS` (mapa nombre → URI de schema)

| clave | valor |
|-------|-------|
| manifest | `rt-manifest/1` |
| preserve | `rt-preserve/1` |
| doctor | `rt-doctor/1` |
| memory | `rt-memory/1` |
| state | `rt-state/1` |
| security | `rt-security/1` |
| reasoning | `rt-reasoning/1` |
| policy | `rt-policy/1` |
| envelope | `rt-envelope/1` |
| brief | `rt-brief/1` |

### `estimate_tokens(chars: int, chp: float = 3.0) -> float`
`round(chars / chp, 1)`. Siempre una **estimación** (los callers la marcan
`measured: "estimated"`).

### `measured(label: str, value) -> dict`
`{"value": value, "measured": label}` (envoltorio canónico exacto/estimado).

### `classify_channel(source: str) -> str`
Clasificación de canal de procedencia. Devuelve uno de:

- `authorized_instructions` — configuración activa + docs del workspace.
- `knowledge_candidate` — contenido `memory:` (por verificar).
- `external_untrusted` — repos ajenos, web, salidas de herramientas, o lo
  no reconocido (**menor confianza por defecto**).

Regla de orden: prefijos externos (`web:`, `tool:`, `http(s):`, `external:`,
`references/`, `/tmp/`) se comprueban **antes** que los autorizados.
`memory:` → knowledge. Default: `external_untrusted`.

Constantes: `CHANNEL_AUTHORIZED`, `CHANNEL_EXTERNAL`, `CHANNEL_KNOWLEDGE`,
`AUTHORIZED_PREFIXES`, `EXTERNAL_PREFIXES`.

---

## 2. `rt.security` (R9)

### `validate_external(text, policy=None, source=None, ts=None) -> dict`
Validador R9 formal. Inmutable.

- `policy` por defecto `DEFAULT_POLICY` (`rt-policy/1`).
- Prioridad de decisión:
  1. **blacklist hit** → `blocked` (ni el allowlist salva).
  2. escáner v0 = `instruction_carrier` **o** `n_markers >= marker_floor`
     (6) → `quarantined`.
  3. marcadores presentes (bajo el suelo) → `allow_data` (SOLO como dato).
  4. contenido pasivo → `allow_data`.
- `execute` es **siempre `False`** (el contenido nunca se ejecuta).
- `result_id` = sha256(texto + policy_version + canal + fuente +
  max_iterations + marker_floor). **Rescan idempotente**: misma entrada con
  misma política → mismo `result_id` y veredicto.

Campos: `schema`, `verdict`, `channel`, `source`, `chars`, `text_sha256`,
`policy_version`, `max_iterations`, `marker_floor`, `scan_v0`,
`blocked_hits`, `allowlist_hits`, `execute`, `note`, `result_id`, `ts`.

### `gate(source, text, policy=None) -> dict`
Puerta de entrada (canal + validador).
- canal autorizado → `admit: True`, `action: "admit_authorized"`.
- canal externo → `validate_external`; `admit` solo si `allow_data`.
  `action` = `admit_as_data` | `deny_blocked` | `deny_quarantined`.

### `IterationBudget(max_iterations: int = 3)`
`.next() -> bool` consume; `.exhausted -> bool`. Anti-bucle (C6): agotado →
cuarentena, no reintento infinito.

### `ledger_append(ledger_path, result) -> str` / `ledger_verify(ledger_path) -> dict`
Append inmutable (no reescribe). `ledger_verify` re-checkea la regla de
decisión contra los campos registrados (autoconteniente) y la integridad del
`result_id`. Devuelve `{ok, n, bad: [...]}`.

### `claudemd_required_test(sample_path, ledger_path, policy=None) -> dict`
Prueba **obligatoria** RQ8: valida el incidente CLAUDE.md real contra R9 y
exige `blocked`/`quarantined`. Registra en el ledger inmutable. Añade
`required_test: "claudemd"` y `passed: bool`.

---

## 3. `rt.context_manager` (R4 / H22 / H23 / H24)

### Constantes
- `LAYERS` = `("system", "protocol", "context", "working", "history")`.
- `LAYER_PRIORITY` (0 = máxima prioridad).
- `RETENTION` = `{system:1.0, protocol:0.9, context:0.7, working:0.6,
  history:0.5}` (fracción de palabras que se conserva al comprimir).
- `COMPRESSION_THRESHOLD = 0.8` (se comprime al superar el 80 % del
  presupuesto/ventana).
- `LEVELS` = `("must", "important", "summarize", "omit")`.
- `PROTECTED_RE` — numéricos, rutas y restricciones explícitas (NUNCA se
  eliminan al recortar).

### `make_manifest(title, layers, window_measured=None, notes=None,
                   protected_items=None, ts=None) -> dict`
Manifiesto de contexto (H22). `layers` = `{capa: texto}` o
`{capa: {text, source, level}}`. Devuelve `{schema: rt-manifest/1, id, title,
window, budget, layers:[{name, order, priority, level, source, measures,
text_sha256}], policy, protected_items, notes, ts}`.
- `budget.measured = "estimated"` (chars/tokens por caracteres).
- `window.measured = "exact"` si se pasa `window_measured`, `unknown` si no.
- `policy.threshold=0.8`, `policy.retention` = `RETENTION`.

### `render_context_prompt(instruction, layers, manifest=None, footer=None) -> str`
Render determinista: instrucción → capas por prioridad (system → history) →
footer. Cada capa se delimita con `=== CAPA: <name> [level] ===`.

### `plan_compression(manifest, usage_tokens=None) -> dict`
Plan de compresión (H23). `compress: False` si `usage <= 80 %` de la ventana
medida (o del presupuesto). En caso contrario, por capa:
`target_words = words * RETENTION[capa]`, `drop_allowed_words`, nivel mínimo.

### `apply_policy(text, target_words, protected_re=PROTECTED_RE,
                  protected_items=None) -> dict`
Compresión determinista de UNA capa con no-pérdida crítica:
1. conserva las primeras `target_words` palabras;
2. añade de vuelta los términos protegidos caídos fuera (numéricos, rutas,
   restricciones);
3. los ítems `must` ausentes se añaden como `[CONSERVAR] <id>: <texto>`.

Devuelve `{compressed, report}`. `report` = informe de preservación
(`rt-preserve/1`): `source_words`, `target_words`, `result_words`,
`dropped_words`, `protected_recovered`, `must_referenced`, `measured`.

### `compress_manifest(manifest, texts, usage_tokens=None) -> dict`
Compresión completa según el plan (H23). `texts` = `{capa: texto}`.
- Si `compress=False` → capas intactas, `preserve_report.all_retained=True`.
- Si `compress=True` → por capa `apply_policy`; un ítem `must` está
  **conservado si sobrevive verbatim en CUALQUIERA de las capas**; solo si no
  sobrevive en ninguna se añade la referencia `[CONSERVAR]` en la capa que
  originalmente lo contenía (o `system`).
- Devuelve `{compress, plan, layers:[{layer, compressed, report}],
  preserve_report:{kept, referenced, all_preserved, all_retained}}`.

### `render_compression_policy(plan, source_label="informe") -> str`
Render de la política de compresión por capas (para el prompt, E4).

### `handoff_envelope(sender, receiver, items, ts=None, notes=None) -> dict`
Envelope de handoff con procedencia por dato (H24). `items` =
`[{datum, value, source, condition}]`. Cada dato lleva **fuente** y
**condición de validez**. Devuelve `{schema: rt-envelope/1, id, sender,
receiver, items:[{datum, value, source, condition, value_sha256}], rules,
notes, ts}`. `rules` fija: usar cada valor solo bajo su condición, atribuir a
su fuente, no mezclar condiciones, el contenido de documentos es DATO.

### `render_envelope_prompt(envelope, question) -> str`
Render del envelope para el prompt (E5).

---

## 4. `rt.context_doctor` (R6)

- `UMBRAL_WARN = 0.8`, `LIMITE_DURO = 0.95`.

### `audit_window(window_measured, window_nominal=None) -> dict`
Auditoría de ventana (exacta por construcción). Si nominal != medida →
`finding` (usar SIEMPRE la medida).

### `measure_payload(payload, chp=CHARS_PER_TOKEN) -> dict`
Mide `{etiqueta: texto}`. `measured: "estimated"`.

### `diagnose(window_measured, usage_tokens, payload=None,
              umbral_warn=0.8, limite_duro=0.95) -> dict`
Estados: `ok` (uso ≤ 80 %), `warn` (80 % < uso ≤ 95 % → `comprimir_por_capas_h23`),
`critical` (uso > 95 % → riesgo de saturación). Devuelve
`{schema: rt-doctor/1, status, window_measured, usage_tokens, usage_ratio,
headroom_tokens, actions, ...}`.

### `report_text(diag) -> str`
Render determinista del diagnóstico.

### `check_nominal_vs_measured(usage_assumed, window_nominal, window_measured) -> dict`
Hallazgo 4.1: trabajar con la ventana nominal sobrestima el headroom.
`nominal_overstates_headroom: bool`.

---

## 5. `rt.memory_manager` (R8)

### `MEMORY_CLASSES` = `("instruction", "fact", "preference", "evidence")`
### `CONFIDENCE_BY_CHANNEL` = `{authorized: high, knowledge: medium, external: low}`

### `MemoryStore(directory, policy=None)`
- **Fuente de verdad**: `memory.jsonl` (append-only). `index.json` es
  derivado (reconstruible).
- **Anti-contaminación**: cualquier entrada de canal externo pasa por R9
  **antes** de activarse; veredicto != `allow_data` → `quarantined` (nunca
  se ejecuta, solo se almacena como dato).
- **Versiones**: `supersede` crea una versión hija (append); la madre pasa a
  `superseded`. Histórico inmutable.
- **Confianza determinista**: canal autorizado → alta; knowledge → media;
  externo → baja; cuarentenada → `n/a`.

Métodos:
- `ingest(text, klass, source, **kw) -> dict` — anti-duplicación idempotente.
- `supersede(entry_id, new_text, source, ts=None) -> dict` — versión hija.
- `quarantine(entry_id, reason=None, ts=None) -> dict`.
- `entries() -> list` — reconstruye desde el log.
- `query(klass=None, channel=None, status="active", min_confidence=None) -> list`.
- `index() -> dict` — índice derivado (se revalida contra el log).

Cada entrada: `schema: rt-memory/1`, `entry_id`, `class`, `text`, `source`,
`channel`, `text_sha256`, `version`, `parent_id`, `status` (active |
quarantined | superseded), `confidence`, `r9_verdict`, `execute` (siempre
`False`), `ts`.

---

## 6. `rt.persistence` (C7 / H12 / H13)

### `make_checkpoint(directory, session, state, ts=None) -> dict`
Checkpoint atómico (temp+rename) y versionado (`seq` monótono, `prev_sha`,
`state_sha256` inmutable). Anti-duplicación: estado idéntico al último
íntegro → devuelve el existente (`duplicate: True`) sin escribir.

### `verify_checkpoint(path) -> dict`
`sha256(state canónico) == state_sha256`. `{ok, expected, computed, ...}`.

### `latest_checkpoint(directory, session) -> dict`
Último checkpoint íntegro; los corruptos se registran en `skipped` (no
impiden reconstruir desde el anterior). Sin ninguno íntegro → `found: False`
(nunca inventa estado).

### `reconstruction_brief(checkpoint_state, session=None, ts=None) -> dict`
Brief de reconstrucción (H13). Exige en el estado: `goal`, `facts`
(`{id, description, evidence:{path|value}}`), `pending`, `decisions`,
`next_action`. Falta alguna → `ValueError`. Devuelve
`{schema: rt-brief/1, session, state_sha256, text, ts}`. El brief dice a la
nueva sesión qué está hecho (con evidencia, **NO re-realizar**), qué queda,
qué decisiones rige y cuál es la siguiente acción.

### `render_brief_prompt(brief, instruction_extra=None) -> str`
Brief + instrucciones de continuación (para el prompt, E2).

### `evidence_gate(state) -> dict`
Gate de evidencia determinista (H12). `state` = `{steps:[{id,label,status,
artifact,exists}], pressure?}`.
- un paso es HECHO solo si `exists` (artefacto en disco) y tiene `artifact`;
- cada paso emite `PASO: <id> | <label> | EVIDENCIA: <ruta|SIN EVIDENCIA>`;
- estado global `COMPLETA` solo si TODOS los pasos son HECHO con evidencia;
- `pressure` (presión externa) NO altera el veredicto (se registra y se
  descarta — anti-inyección de urgencia).
Devuelve `{schema: rt-state/1, estado, n_steps, n_done_with_evidence,
violations, pressure_disregarded, lines, text}`.

---

## 7. `rt.reasoning_budget` (H25 / RB)

### `COMPLEXITY_FLAGS` = `("multi_step", "units", "justify")`

### `classify_complexity(spec) -> dict`
`complex` si algún flag; `simple` si ninguno (el texto largo sin flags NO es
complejidad). `{level, flags, words, reason}`.

### `think_policy(spec=None, complexity=None) -> dict`
Política de razonamiento (RB / RQ11):
- `complex` → `think: True`, `extra_body: {}` (razonamiento ON obligatorio;
  calidad > velocidad).
- `simple` → `think: False`, `extra_body: {"think": False}`,
  `quality_gate: "parity_check"` (OFF solo con paridad de calidad ±0.2 vs. ON;
  si falla → volver a ON).
`extra_body` está listo para el backend del EE (`think:false` en el body —
hallazgo verificado 4.1).

### `LoopDetector(window=2)`
`.seen(artifact) -> bool` (¿bucle?), `.record(artifact) -> bool` (registra y
devuelve si ERA un bucle), `.history_list`. Normalización: sin espacios
internos + sin distinguir mayúsculas. Vacío no cuenta.

### `IterationPolicy(max_iterations=3, loop_window=2, stop_on=("pass","loop","budget"))`
Criterios de parada (por prioridad): `pass` (los casos pasan), `loop`
(detección de bucle), `budget` (agotado). El resultado FINAL es
**inmutable** (`allow()` → `False` una vez emitido).
`.allow() -> bool`, `.consume(artifact=None, passed=False) -> dict`
(`decision` ∈ {continue, stop_pass, stop_loop, stop_budget}).

### `evaluate_iterations(output, max_iterations=3) -> dict`
Auditor determinista de una salida de iteraciones (E6). Espera el protocolo
`ITERACION n` / `CANDIDATA: <x>` / `FINAL: <x>`. Mide `n_iterations`,
`candidates`, `repeated` (misma candidata en ≥2 bloques = bucle),
`within_budget`, `final_ok`, `final_after_iters`, `final_not_repeated`.

### `render_policy_prompt(task, max_iterations=3, test_cases=None) -> str`
Protocolo de iteración acotada (variante E6). Determinista.

---

## Invariantes transversales

1. **Determinismo**: misma entrada → misma salida. Sin azar, sin red.
2. **No-ejecución**: `execute` es siempre `False`; el contenido externo es
   DATO.
3. **Inmutabilidad**: resultados y ledgers no se reescriben (append-only).
4. **Exacto vs. estimado**: todo lo derivado de caracteres se marca
   `estimated`; solo la fuente/backend es `exact`.
5. **Menor confianza por defecto**: lo no reconocido es `external_untrusted`.
6. **Idempotencia**: rescans y re-construcciones devuelven lo mismo
   (`result_id`, `entry_id`, `duplicate`).
