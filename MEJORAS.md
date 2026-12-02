# CLI_OPEN — matriz vigente de mejoras y pendientes

Corte de evidencia: 2026-12-02, [7452c94](https://github.com/njua4551-commits/CLI_OPEN/commit/7452c94d50b910022d948e577e5bc3a6dfe19032). OpenCode v2.3.2, SDK c0ad18b402eb2827fc1ee71c171b1177b3fc02d1, Bun 1.4.4. **NO-GO para integración completa N01–N18.** Los 18 requisitos tienen incrementos de implementación, no cierre integral. TUI ordinaria utilizable para la lectura observada en CachyOS Linux x86_64; N09 estricto no se activa automáticamente en esa ruta.

## Uso obligatorio

VERIFICADO: probado en el alcance indicado; conservar y no reimplementar. PARCIAL: existe código/integración, queda activación, prueba o cobertura. PENDIENTE: falta implementación, activación o evidencia (distinguir antes de editar). APLAZADO: fuera de la iteración o sujeto a puerta previa. NATIVO: reutilizar sin duplicar; conservación por diseño no prueba compatibilidad universal.

Esta es la única matriz operativa por funcionalidad; [ESTADO](ESTADO.md) resume el checkpoint y [CONTINUAR](CONTINUAR.md) ordena el trabajo residual. El [contrato N01–N18](docs/INTEGRACION_NATIVA.md#contrato-obligatorio-de-implementación-bloqueante-para-el-cierre), F0–F7 y [SECURITY](SECURITY.md) siguen siendo obligatorios. No cambiar requisitos, pin, autoridad de sesiones, permisos ni límites para conseguir un resultado verde. Prueba sintética, proveedor real, TUI real, facturación y CI exacto son evidencias distintas.

## N01–N18 — alcance obligatorio

Todas las filas globales siguen PARCIAL hasta satisfacer su contrato completo. La segunda columna indica qué avances no se deben repetir; la tercera es el trabajo residual.

| ID / objetivo original | Implementado y evidencia | Pendiente para cierre |
| --- | --- | --- |
| N01 TUI y comandos originales | VERIFICADO: home, paleta, selector, Settings y lectura nativa ordinaria real con OpenAI en CachyOS. | Verificar Enter, comandos, menús, errores, permisos y regresiones del flujo ordinario completo. No reconstruir TUI. |
| N02 Proveedores/conexiones | NATIVO: catálogo, variantes, API/OAuth; OpenAI ordinario y OpenRouter supervisado reales registrados. | Cualificar conexiones existentes, incluido 9Router, OAuth/API y cambio de proveedor/modelo sin perder mejoras ni alterar credenciales; resolver MCP que falló al arrancar. |
| N03 Sesiones e historial | VERIFICADO: reanudación nativa en fixture; recuperación privada sin replay tras cancelación de hijo. Autoridad nativa única. | Creación, interrupción, recuperación y continuación en TUI ordinaria y supervisada; estados inciertos y límites. |
| N04 Memoria selectiva persistente | IMPLEMENTADO en candidato source: almacén privado, recuperación selectiva, caducidad, invalidación, guardado/eliminación, consentimiento explícito temporal por proyecto/sesión/proveedor/modelo/destino, revocación, proyección automática primaria y comprobación del destino HTTP antes del envío. | Cualificar CI y TUI real; confirmar negativa de revocación y no divulgación. Rutas WebSocket, hooks HTTP, auxiliares, hijos y N09 estricto no reciben memoria automática; no se afirma cobertura universal. |
| N05 Contexto/compactación | IMPLEMENTADO en candidato: deduplicación y logs, orientación selectiva a glob/grep/read nativos, pistas léxicas opcionales con consentimiento, presupuesto dinámico de contexto adicional a partir del límite y estimación nativos, compactación original. | Cualificar CI, contexto real, compactación automática/manual, preservación de historial y ahorro medido. El margen adicional no es un límite duro de tokens del proveedor. |
| N06 Razonamiento adaptativo | PARCIAL: heurística local sin llamada clasificadora; variantes declaradas low/medium/high y techo; pruebas de política/lowering. | Activación normal, variantes y fallback transparente, selección explícita y pruebas reales autorizadas. Sin cambio silencioso de proveedor. |
| N07 Delegación automática | VERIFICADO: delegación manual padre/Explore real OpenRouter, cuatro reservas completas; cancelación y reinicio sin replay; reparación de liquidación incierta y auto-denegación. | PENDIENTE activación auto: concurrencia de varios hijos, presupuesto familiar agregado, profundidad, permisos descendientes, cancelación/recuperación de familia; después cualificar auto. No repetir implementación manual exitosa. |
| N08 Code Mode general | NATIVO + PARCIAL: ejecutor, composición y límites; regresiones sintéticas. | Composición, cancelación, límites, permisos y resultados en TUI real y N09; sin segundo intérprete. |
| N09 Presupuestos/consumo | VERIFICADO: owner privado, HTTP/WS, reservas, límites, incertidumbre; OpenRouter real 429, liquidación, familia manual y reinicio sin replay. | Turno interactivo TUI supervisada, interrupción/reapertura; concurrencia y cobertura de reintentos, títulos, compactación, generación, hijos y efectos. ChatGPT OAuth estricto no cualificado por cap positivo requerido; mantener denegación. |
| N10 Autocorrección/validación | VERIFICADO: propuesta OpenRouter real, comando nativo privado y Bubblewrap juntos, validación exacta Git sin publicación ni cambios a refs/worktree original. | /n10-review interactivo, evidencia y cancelación; luego corrección automática acotada, detección de bucles y pruebas por lenguaje. Auto sigue desactivado. |
| N11 Agentes/plugins/Skills | NATIVO + PARCIAL: registros y snapshots de Skills probados. | Activación interactiva, recarga de plugins, permisos, alcance y regresión de funciones existentes. |
| N12 MCP Cloudflare Code Mode | VERIFICADO sintético: 2.500 operaciones, descubrimiento, ejecución selectiva, permisos y revocación; modo directo preservado por diseño. | Contexto final wire, anexos, composición, límites/salidas y modos directo/progresivo con conexiones del operador; sin segundo MCP. |
| N13 Pair Device | PARCIAL: alcance, consentimiento, expiración, revocación y pruebas de política. | Dispositivo real, supervisión móvil, progreso, agentes, consumo, aprobaciones y revocación; no exponer credenciales ni duplicar servicio. |
| N14 ChatGPT supervisado opcional | PARCIAL: binding de sesión y reconciliación textual; OpenAI ordinario no acredita OAuth estricto. | Cualificar OAuth y recuperación con autorización separada, paridad de sesión/permisos y cap; modalidad opcional. |
| N15 SO/recursos | VERIFICADO: detección/políticas de plataforma en CI previo, namespace y Bubblewrap Linux local. CPU/RAM observables, sin cuota agregada dura ni cgroup delegado. | Límites Linux agregados, procesos/cancelación; equivalencia supervisada Windows/macOS/WSL no cualificada, aplazada en iteración Linux. Mantener denegación. |
| N16 Economía de tokens | VERIFICADO sintético: MCP directo 365.134 bytes vs progresivo 2.976 (99,18% menos bytes, una llamada de descubrimiento extra, cero inferencias); regresión de uso ausente corregida. | Comparar misma tarea/modelo, tokens entrada/salida/cache, llamadas, calidad y costo verificable; no equiparar bytes con ahorro total de tokens. |
| N17 Settings | VERIFICADO TUI real: guardar métricas, confirmar aplicación y persistir tras reinicio; handoff probado. | Activación efectiva e individual de memoria, contexto, razonamiento, delegación, economía, MCP y límites según backend; no confundir preview y política activa. |
| N18 Compatibilidad/seguridad | VERIFICADO sintético: OpenAI Chat y Anthropic Messages, tools/no tools, reasoning, cambio de modelo y denegación. | Proveedores reales autorizados por familia, endpoints privados, transporte y ruta ordinaria; CI exacto y auditoría global. Informar incompatibilidades, sin fallback silencioso. |

## F0–F8 y propuestas de la investigación inicial

Fuentes: [informe técnico](INFORME_TECNICO.md), [plan original](PLAN_PARA_CODEX.md), [matriz F7](docs/MATRIZ_F7.md), [informe de integración histórico](docs/history/INFORME_INTEGRACION_NATIVA_06915aa.txt). Los IDs B son referencias de seguimiento, no fases nuevas. Actualizar el ID N asociado en vez de duplicar tareas. F8/F9 requieren sus puertas y autorización.

| ID / mejora original | Estado acotado | Residual |
| --- | --- | --- |
| B01 Supervisor, doctor, PLAN/DIAG/WORKSPACE, broker | PARCIAL: consultas tipadas, diagnóstico, gateway, políticas; Linux probado en alcances específicos. | F0–F7, N09/N15: conservar aislamiento, límites y rutas. |
| B02 Edición aislada, Git, revisión y rollback (Codex/OpenHands) | VERIFICADO worker desechable y validación Git; recuperación parcial. | N03/N09/N10: reconciliación, publicación explícita y rollback. |
| B03 Modelos locales, gratuitos, privados (Qwen Code) | PARCIAL: perfiles loopback y catálogo nativo; OpenRouter/OpenAI reales en rutas acotadas. | N02/N18: Ollama, llama.cpp, LM Studio, vLLM, Kaggle, 9Router y otros compatibles; distinguir local de remoto y verificar cuotas. |
| B04 Enrutamiento adaptativo (Kilo CLI) | PARCIAL: resolver y variantes nativas, heurística de esfuerzo; elección completa por costo/latencia/privacidad no demostrada. | N06/N09/N18: política opt-in y consentimiento, sin cambios silenciosos. |
| B05 Contexto, memoria, caché (Aider/Amp) | PARCIAL: memoria con invalidación y presupuesto dinámico adicional, glob/grep/read paginado, cachés nativas, envolvente acotada. | N04/N05/N16: cualificación de TUI y ahorro medido, cobertura de rutas no elegibles. |
| B06 Repo Map incremental Tree-sitter/LSP | APLAZADO: D24 documenta falta de runtime/símbolos adecuados en el pin. | Reabrir con evidencia; sin indexador paralelo. |
| B07 Investigación profunda de dependencias/símbolos (Amp) | PARCIAL: búsqueda y subagentes nativos. | N04/N07: cualificar LSP si disponible e investigación de utilidad medible. |
| B08 Code Mode y descubrimiento MCP (Cloudflare) | VERIFICADO sintético. | N08/N12/N16; no reimplementar MCP. |
| B09 Filtrado determinista de logs/resultados | IMPLEMENTADO en candidato: agrupa INFO/ERROR adyacentes idénticos, cuenta repeticiones, conserva referencia de herramienta cuando existe y redacta patrones conocidos en shell de texto elegible sin cambiar el historial. | Cualificar CI, TUI/proveedor, fidelidad y uso real; no DLP universal ni ahorro de tokens demostrado. |
| B10 Autocorrección y validación por lenguaje (OpenHands/Codex) | PARCIAL: validación aislada real; auto no cualificado. | N10: bucles, replanteo con evidencia, pruebas/linters existentes Node/TS, Python, Rust, Go, Java, C/C++, Bash. |
| B11 Multiagente, worktrees, coordinación (Antigravity/jcode) | VERIFICADO manual padre-hijo; worktrees y límites parciales. | N07/N09/N10: concurrencia adaptativa, profundidad, informes acotados, conflictos y presupuesto agregado. Swarm no es otro motor. |
| B12 Skills/Recipes/Specs (Goose/Kiro) | NATIVO: comandos, Skills y Markdown; selección parcial. | N11: workflows parametrizados y especificaciones con utilidad medible. |
| B13 Headless, JSON, CI/CD y hooks (Cline/Claude Code/Codex) | NATIVO: run/eventos; hooks externos no cualificados. | Evaluar hooks compatibles acotados, opt-in y headless con presupuesto tras estabilización. |
| B14 Móvil, tareas asíncronas, pausa (amux/Warp Oz) | PARCIAL: Pair scope y Job; cancelación/reinicio manual probados en ciertos perfiles. | N13/N03/N07: móvil real, pausa segura y reconciliación. |
| B15 Diagnósticos programados sin inferencia | PARCIAL: broker existe; programación por SO no cualificada. | Evaluar read-only con límites y consentimiento; no crear automatización autónoma nueva ahora. |
| B16 Rendimiento TUI, CPU/RAM (Crush/jcode) | PARCIAL: TUI preservada, diagnósticos; beneficios/recursos agregados no demostrados. | N15/N16: medir latencia, RSS/CPU, procesos y limpieza. |
| B17 Dependencias entre tareas, hibernación y comunicación avanzada | APLAZADO F8: Job existente no prueba scheduler durable/hibernación. | Cualificar prerequisitos, ciclos, recuperación y permisos; no motor, scheduler ni bus paralelo. |
| B18 Benchmarks | PENDIENTE: fixtures y mediciones parciales. | Comparar pin original y CLI_OPEN con misma tarea/modelo; tokens, coste, éxito, reintentos, latencia, CPU/RAM, frío/caliente. |
| B19 Distribución multiplataforma | PARCIAL: preparación CachyOS y runtime fijado. | Paquetes reproducibles Linux (CachyOS/Arch, Ubuntu, Debian, Fedora), otros SO después de cualificación; licencias. |
| B20 Computer Use, visión y escritorio | APLAZADO por estabilización. | No empezar sin nueva autorización y puertas satisfechas. |
| B21 Ejecutores remotos, snapshots del SO y distribuido (Cursor/Warp Oz) | APLAZADO F9. | Mantener desactivado hasta cualificación de autorización, aislamiento y recuperación. |
| B22 /update propio | PENDIENTE: propuesta posterior al informe inicial, actualización manual documentada; actualizador propio sin evidencia. | Tras estabilización y autorización: versión propia independiente, solo avisos de revisiones/releases CLI_OPEN aprobadas, verificación de integridad/CI, confirmación y rollback; preservar sesiones y parches. |

## Evidencia reciente que no es trabajo pendiente

- [N07 completion/repair](docs/PRUEBAS.md#n07-guarded-completion-and-uncertain-settlement-repair): Liquid free OpenRouter, 4 reservas completas, 4.449 input y 495 output; padre/hijo succeeded. Pruebas locales owner (2), cancelación (2 con 12 expectativas), host (5 expectativas). Cancelación real separada dejó hijo incierto y reinicio sin replay. No acredita auto, múltiples hijos o facturación.
- [N09](docs/PRUEBAS.md#n09-real-openrouter-rate-limit-result): 1.042 input, 40 output, cap 96, 429 sin fallback; servidor privado, no TUI interactiva ni OAuth estricto.
- [N10](docs/PRUEBAS.md#n10-live-openrouter-proposal-and-native-review): propuesta real y worker aislado juntos, sin alterar refs/worktree original; pendiente entrada interactiva y auto.
- [N01–N18 follow-up](docs/PRUEBAS.md#n01n18-local-follow-up): TUI/Settings, catálogo 2.500 operaciones, fixtures N16/N18, preparación fuente. El fallo de arranque MCP sigue abierto.
- [CI 46847376377](https://github.com/njua4551-commits/CLI_OPEN/actions/runs/46847376377): cinco jobs verdes en 50fd113; no es CI de 7452c94, no se confirmó ejecución push para este corte.

## Mantenimiento

Leer AGENTS, ESTADO, CONTINUAR y esta matriz al iniciar. Confirmar HEAD, runtime, cambios locales y evidencia nueva; buscar ID y criterio original. No reiniciar Fase 0 ni rehacer avances verificados salvo regresión demostrada. Si solo falta prueba, cualificar sin reescribir. Respetar autorizaciones y bloqueos. Al cerrar un incremento, actualizar la fila (SHA, ruta, plataforma, proveedor, prueba positiva/negativa, límite y residual), retirar tareas cerradas de CONTINUAR, actualizar ESTADO y registrar evidencia en PRUEBAS, cambios/decisiones en sus registros. Mantener historial con su SHA; no copiar pendientes obsoletos a la cola viva. Usar el [prompt de auditoría final](docs/PROMPT_AUDITORIA_FINAL.md) independiente. No declarar GO hasta satisfacer cada requisito obligatorio.
