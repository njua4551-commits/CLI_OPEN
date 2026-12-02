# Integración nativa CLI_OPEN — plan y auditoría

Estado: candidato parcial, no calificado para producción. Base CLI_OPEN 9885e15; OpenCode fuente fijada c0ad18b402eb2827fc1ee71c171b1177b3fc02d1 (artefacto v2.3.2). Mantener main, catálogo, configuración, credenciales, sesiones, permisos, TUI, Skills, MCP y Pair Device originales. No actualizar el binario global ni usarlo como evidencia de la versión fijada.

## Referencia técnica y continuidad

El informe original del usuario, elaborado sobre 06915aa, se conserva íntegramente como texto en [INFORME_INTEGRACION_NATIVA_06915aa.txt](history/INFORME_INTEGRACION_NATIVA_06915aa.txt). Incluye los puntos de integración, contratos, riesgos, fases y pruebas para cada subsistema. Consultar [CONTINUAR.md](../CONTINUAR.md) al iniciar otro chat. Las decisiones posteriores y N01–N18 prevalecen ante discrepancias: conservar el pin v2.3.2 hasta revisión autorizada; MCP debe incluir descubrimiento progresivo y ejecución compuesta estilo Cloudflare; los hooks de sesión no son una puerta de admisión fallable comprobada. No interpretar el informe histórico como estado actual ni autorización para modificar archivos o ejecutar inferencias.

## Contrato obligatorio de implementación (bloqueante para el cierre)

Este contrato recoge los requisitos actualizados del usuario. **No es una lista de ideas opcionales:** todas las filas deben implementarse, conectarse al flujo normal y verificarse antes de declarar completa la integración. Que una función sea configurable u opcional para el usuario no hace opcional su implementación. No sustituye las protecciones F0–F7 ni las puertas de seguridad existentes. En caso de contradicción, resolverla y documentarla antes de cambiar el motor. Las pruebas sintéticas no acreditan un proveedor real.

| ID | Componente | Decisión obligatoria | Criterio de aceptación |
| --- | --- | --- | --- |
| N01 | TUI y comandos | Conservar OpenCode completo; extensión aditiva CLI_OPEN Settings | Enter normal, selector, comandos, menús, errores y permisos originales operativos |
| N02 | Proveedores y conexiones | Conservar el catálogo, OAuth/API, conexiones previas (incluido 9Router), modelos y variantes | Cambiar de modelo/proveedor no pierde las mejoras compatibles ni altera credenciales |
| N03 | Sesiones e historial | Una única autoridad nativa para sesiones, mensajes, historial y continuidad | Crear, reanudar, interrumpir y recuperar sesiones sin segundo transcript ni replay incierto |
| N04 | Memoria selectiva persistente | Integrar nuestro almacén al contexto nativo, con consentimiento, revocación, alcance y límites | Persistencia y selección demostrables; sin secretos, autoridad ni memoria duplicada |
| N05 | Contexto y compactación | Ampliar el mecanismo nativo, aprovechar las optimizaciones existentes, no duplicar instrucciones o resúmenes | Medición de solicitudes reales; conservar historial y contar las inferencias auxiliares |
| N06 | Razonamiento adaptativo | Adaptar esfuerzo/variantes según tarea y capacidades declaradas del modelo | Sin llamadas clasificadoras adicionales ni cambios silenciosos de proveedor; fallback explícito si no soportado |
| N07 | Delegación automática | Integrar la política CLI_OPEN con Job/Subagent nativos | Modo configurable; presupuesto compartido, límites de profundidad, permisos y cancelación padre-hijo |
| N08 | Code Mode general | Reutilizar y extender el ejecutor nativo confinado, no crear otro intérprete | Composición de herramientas autorizadas, límites, cancelación y resultados verificados |
| N09 | Presupuestos y control de consumo | Integrar nuestro ledger durable al despacho nativo y a los efectos de herramientas | Reserva previa y liquidación; cubrir reintentos, compactación, títulos, generación e hijos; denegar cuando proceda; no replay incierto |
| N10 | Autocorrección y validación | Adaptar nuestro ciclo de validación al motor y worktrees nativos | Pruebas autorizadas, corrección con límites y evidencia; sin publicación automática |
| N11 | Agentes, plugins y Skills | Conservar funcionalidad y registros nativos, extender alcance y selección de contexto sin duplicarlos | Carga y ejecución permitida conforme a la política original, sin regresiones ni permisos añadidos |
| N12 | MCP Code Mode estilo Cloudflare | Implementar nuestra optimización de descubrimiento progresivo y ejecución bajo demanda sobre conexiones y ejecutor existentes | No anunciar todos los esquemas; búsqueda/ejecución de un catálogo sintético de 2.500 operaciones inocuas, acceso permitido y denegado, revocación, límites de salidas, medición inicial y total; preservar modo directo cuando corresponda |
| N13 | Pair Device | Ampliar el original con supervisión/estado, alcance, consentimiento, expiración y revocación | Emparejamiento nativo operativo; comprobar mejoras sin duplicar servicio, exponer credenciales ni iniciar conexiones remotas implícitas |
| N14 | ChatGPT supervisado | Mantener modalidad especializada opcional, nunca requisito para optimizaciones generales | Conservar protecciones actuales hasta cualificar paridad; misma autoridad nativa de sesión y permisos; OAuth real solo con autorización |
| N15 | Sistema operativo y recursos | Detección automática Linux, Windows, macOS y WSL; adaptar rutas, comandos y límites al entorno | Pruebas separadas de aislamiento, límites, procesos y cancelación; capacidades no soportadas declaradas, no simuladas |
| N16 | Optimización de tokens | Aplicar contexto compacto, descubrimiento MCP progresivo y reutilización nativa | Comparar misma tarea/modelo antes y después; separar bytes, tokens estimados, reportados, costes y llamadas adicionales |
| N17 | Configuración de extensiones | Opciones de CLI_OPEN Settings conectadas a políticas reales del host | Activación/desactivación individual persistente cuando corresponda; estado honesto, no solo controles visuales |
| N18 | Compatibilidad y seguridad | Una ruta principal nativa con mejoras independientes del proveedor técnicamente compatible | Pruebas con dos adaptadores/proveedores simulados distintos, modelos con/sin herramientas y razonamiento, permiso denegado, cambio de proveedor y suite de regresión; proveedores externos cualificados separadamente |

**Regla de cierre:** no marcar una fila como completada por existir un parche, una opción de TUI, una prueba unitaria o una ruta supervisada separada. Registrar SHA, archivo/símbolo, evidencia de conexión al flujo ordinario, prueba positiva y negativa, limitaciones y estado en los registros existentes. Una incompatibilidad real de un modelo se declara explícitamente; no se elimina la funcionalidad original ni se falsea soporte. Los requisitos pendientes o no verificados impiden declarar integración completa. No añadir funciones ajenas a este alcance mientras falten estos requisitos.

El prompt canónico de auditoría posterior es [PROMPT_AUDITORIA_FINAL.md](PROMPT_AUDITORIA_FINAL.md). Debe utilizarse al terminar la implementación, desde la TUI normal de CLI_OPEN, con un checkout limpio y la versión efectivamente lanzada. La auditoría no autoriza modificaciones ni publicación.

## Registro de implementación por requisito

Estados separados: pendiente, candidato, integrado en código (sin pruebas), verificado. No equivale a cierre del contrato N01–N18.

| ID | Integración en código | Validación pendiente |
| --- | --- | --- |
| N03 | Ruta ordinaria: selección/reanudación nativa explícita y observación del historial desde la API de la TUI; implementadas, sin ejecutar pruebas | Persistencia/reanudación real, cancelación, recuperación incierta, migración de rutas supervisadas sin perder límites/consentimiento; N03 global sigue PARCIAL |
| N04 | Recuperación selectiva, guardado y eliminación local desde Settings nativo; integrado en código sin pruebas | Inyección automática segura al contexto, validación de privacidad y proveedores; N04 global sigue PARCIAL |
| N05 | Plugin de servidor con hooks nativos, deduplicación conservadora y fragmento de compactación opcional; integrado en código, no activado ni probado | Activación/carga real, regresión de compaction, ahorro final, memoria N04 y ledger N09; N05 global PARCIAL |
| N06 | Plugin de resolución de variante con heurística local, autorización por modelo y techo de esfuerzo; implementado sin activar ni probar | Carga real, lowering y continuidad, presupuesto N09, TUI y proveedores; N06 global PARCIAL |

Uso: `bin/cli-open tui --continue` o `bin/cli-open tui --session ID` (OpenCode puede crear el ID si no existe); ambas opciones funcionan también con `--native-only`. En la TUI, CLI_OPEN Settings > Native session and history observa solo el caché de la sesión activa, no una copia del transcript. No se envían mensajes automáticamente. Las rutas supervisadas permanecen aisladas hasta cualificar la admisión y el ledger N09; no migrar estados privados ni permitir replays inciertos. Pruebas añadidas, no ejecutadas por el editor. El prompt final conserva el criterio de verificación completo.

### N04 — incremento de memoria nativa

Integrado en código, sin pruebas ejecutadas: CLI_OPEN Settings > Native project memory usa el almacén persistente original, con búsqueda selectiva y presupuesto de 2.048 bytes para el contexto, guardado explícito deduplicado y eliminación por ID. El texto viaja por stdin al helper local, no por argv; no se escribe una copia de la respuesta en los informes. La sesión/ubicación debe coincidir con el proyecto del lanzador; se rechazan otros proyectos y workspaces. El borrador se muestra como datos sin autoridad y el usuario debe copiarlo al compositor y autorizar el envío por separado. No se crean sesiones ni se despacha inferencia.

N04 global sigue PARCIAL: no existe todavía inyección automática al hook de contexto ordinario con consentimiento ligado al destino y a la sesión. La API de evento tui.prompt.append del pin solo filtra por directorio; no se utiliza para transmitir memoria privada a múltiples instancias. La escritura explícita no habilita divulgación automática; olvidar un registro no elimina mensajes previos. Pendientes: pruebas de selección, persistencia, revocación, aislamiento, privacidad, y futuro hook con destino verificado (incluidos cambios de modelo/proveedor). Mantener las preferencias y rutas supervisadas existentes.

### N05 — incremento de contexto y compactación nativos

Código conectado al contrato del host nativo, activación explícita pendiente: `implementacion/native-integration/context-policy/server.ts` registra los hooks context, compaction y generate del pin. `policy.mjs` elimina solamente partes de sistema de texto plano idénticas y adyacentes, con opción optimize:true, sin tocar cache, metadata, historial, tool calls, permisos, modelo, opciones ni resultados de compaction. No se crea un segundo resumidor y no se inyecta memoria privada. Métricas opcionales de texto de sistema UTF-8 antes/después; no son bytes finales de wire ni tokens reportados. El hook no realiza inferencias adicionales ni puede admitir/rechazar un dispatch.

Activación (operador, no automática): `bin/cli-open native-context-config` imprime un fragmento JSON para agregar el plugin de servidor a la lista existente plugins del opencode.json/opencode.jsonc nativo (no cli.json de TUI). No reemplazar el archivo o array; preservar todos los plugins, proveedores, permisos y otros ajustes. Añadir `--metrics` para mediciones numéricas debug; `--economy-compaction` añade únicamente compaction.background:false, que desactiva resúmenes especulativos, no la compactación automática/manual nativa ni sus demás configuraciones. Es opción, no ahorro demostrado; puede aumentar latencia cuando se necesite compactar. Eliminar solo la entrada del plugin y restaurar el valor previo de background para revertir. No se modifica la configuración del operador ni se reinicia su servicio. El host nativo debe cargar el plugin y su estado debe comprobarse antes de declarar activación.

Pruebas Python/Node añadidas a la suite portable, no ejecutadas por el editor. Pendientes: carga del plugin en host real fijado, dos adaptadores sintéticos, payload antes/después, compaction automática/manual y ausencia de regresiones, medición final y presupuesto N09. La incorporación automática de memoria N04 sigue pendiente de consentimiento ligado al destino. N05 global sigue PARCIAL: no se garantiza reducción de tokens, ni integración activa por defecto. No confundir métricas del hook con facturación.

### N06 — incremento de razonamiento adaptativo nativo

Implementado en código, sin activación ni pruebas de host: `implementacion/native-integration/adaptive-reasoning/server.ts` registra experimental.model.resolve. El hook solo modifica la variante de peticiones primary de sesiones raíz en la ubicación nativa actual, cuando el operador ha autorizado exactamente providerID/modelID y un techo low/medium/high. Conserva la selección explícita de variante (incluido default explícito), modelo, proveedor, permisos y sesiones; no adapta title, generate, compaction ni subagentes. Lee el contexto activo mediante Session.context (SessionStore.context -> SessionHistory.load), no invoca otro modelo. La heurística local de intención en español/inglés se basa en el último mensaje de usuario, no en longitud ni una inferencia adicional; omite eventos sintéticos o ventanas sin un mensaje válido. Puede equivocarse y no equivale a una evaluación semántica. Selecciona únicamente variantes declaradas low/medium/high, con fallback inferior dentro del techo, omite variantes ambiguas o con headers/body fuera de la lista conservadora; no inventa parámetros wire. Si no hay variante compatible, conserva el comportamiento nativo. El catálogo no acredita por sí solo el soporte real.

Activación explícita: `bin/cli-open native-reasoning-config --provider ID --model ID --max-effort medium` imprime un fragmento para agregar al array plugins existente de opencode.json/opencode.jsonc del servidor. No modifica configuración; no reemplazar otros plugins ni proveedores. Puede agregar entradas de otros modelos a options.models sin duplicar provider/model. High solo si se elige ese techo; el límite es de selección de variante, no de tokens o gasto. `--metrics` registra solo el ID de variante elegido en debug, sin texto. No inicia inferencia. Desactivar eliminando solo la entrada del plugin o enabled:false.

Pendientes: activación real del plugin, contrato de variant lowering y estabilidad de request en múltiples iteraciones, overhead de lectura de historial, variantes personalizadas, ajustes desde TUI (N17), integración de presupuesto N09 y pruebas con distintos adaptadores sintéticos y proveedores autorizados. El hook no es barrera de admisión ni controla coste. N06 global PARCIAL. Tests Python/Node añadidos, no ejecutados por el editor.

## MCP Code Mode estilo Cloudflare

Referencia oficial: https://blog.cloudflare.com/code-mode-mcp/ (20 febrero 2026). Cloudflare documenta más de 2.500 operaciones con dos herramientas y alrededor de 1.000 tokens iniciales. Referencia, no medición de CLI_OPEN. No se requiere alojar los MCP en Cloudflare. Mantener las conexiones originales, descubrimiento progresivo, recuperar esquemas relevantes, composición en el intérprete nativo y devolver solo resultados necesarios. No incorporar eval, shell, credenciales ni red adicional. Permiso nativo y política local se aplican por operación, incluso anidada; la búsqueda no concede autoridad.

Evidencia del pin: packages/core/src/tool/mcp.ts registra MCP con codemode salvo exclusión explícita y llama Permission.assert antes de Mcp.callTool. packages/core/src/tool.ts crea un snapshot filtrado y expone execute; packages/core/src/codemode/tool.ts ofrece search dentro del runtime y llama herramientas nativas. packages/core/src/codemode/catalog.ts reconoce que el presupuesto de namespaces no está estrictamente limitado. packages/core/src/codemode/instructions.ts es propietario de instrucciones iniciales y deltas. No montar otro MCP client, catálogo, transporte ni intérprete. Conservar el modo directo existente si execute está denegado o el servidor pide codemode:false.

### Candidato C1

Ruta: implementacion/native-integration/codemode-catalog.patch. Modifica las instrucciones nativas del pin y añade test Bun upstream de 2.500 operaciones. Para >128 herramientas/namespaces o texto inicial >3.800 bytes, sustituye la enumeración por instrucciones constantes de descubrimiento. Los cambios de catálogo compacto invalidan el anterior. El inventario real, esquemas, búsqueda y permisos no se alteran. Los catálogos pequeños conservan instrucciones nativas. No limita el contexto completo: instrucciones de servidores MCP, resultados, otras herramientas y mensajes tienen su propio coste; persisten deltas previos en historial. No habilita execute ni cambia permisos. C1 no activa ni parchea el runtime instalado. Aplicar a una copia de compilación, nunca al checkout cuya integridad verifica CLI_OPEN; revisar y fijar hashes reproducibles del artefacto nuevo antes de activarlo.

Validación: git apply --check en copia exacta del pin; ejecutar packages/core/test/codemode/instructions.test.ts y catalog.test.ts con Bun fijado; integrar 2.500 herramientas sintéticas inocuas en varios namespaces y uno solo; probar búsqueda, ejecución permitida, denegación, revocación, cambios de catálogo, reconexión, cancelación, resultados grandes, llamadas anidadas y modo directo. Medir bytes iniciales, deltas, esquemas directos, instrucciones MCP, resultados, tokens estimados y reportados por separado. Comparar misma tarea/mismo modelo y contar llamadas adicionales de descubrimiento. Criterio: ninguna pérdida de herramientas autorizadas ni operación denegada llega al MCP. Prueba incluida todavía no ejecutada en fuente preparada.

## Fases y puertas de aceptación

| Fase | Estado | Cambios y criterio |
| --- | --- | --- |
| 0. Referencia runtime | publicada (9885e15) | doctor --require-ready, fuente/lock/artefactos verificados |
| 1. Adaptador compatibilidad | pendiente | Concentrar imports privados task_sdk.ts/native_interactive.ts; un Session/Agent/Tool registry nativo, preservar selector y configuración |
| 2. Contexto y memoria | pendiente | context/compaction/generate hooks; memoria opt-in ligada al proyecto y destino, no insertar datos como autoridad, sin duplicar transcript |
| 3. Presupuestos | pendiente, bloqueante | Admisión/liquidación fallables en motor nativo; identidad exacta, reserva antes de cada dispatch, incluir título/generate/compaction/retry/hijos, cancelación e incertidumbre |
| 4. MCP/Code Mode | C1 candidato sin activar | Aplicar, compilar y verificar parche; presupuesto y permisos por llamada; controlar esquemas y salidas sin ampliar acceso; medir |
| 5. Razonamiento adaptativo | pendiente | Variantes declaradas, proveedor/modelo seleccionado, sin inferencia clasificadora ni cambios silenciosos; unsupported explícito |
| 6. Delegación | pendiente | Job/Subagent nativos, presupuesto agregado, profundidad, permisos, cancelación padre-hijo, reanudación segura |
| 7. Autocorrección | pendiente | Worktree nativo, comando de prueba aprobado, feedback acotado no confiable, reintento definido/autorizado; no publicación automática |
| 8. Plataforma | pendiente | Linux primero, aislamiento verificado; Windows/macOS/WSL separados, sin declarar soporte por detección |
| 9. Settings/Pair Device | parcial | UI aditiva, settings efectivos en host; pairing nativo, consentimiento, scope, expiración y revocación, sin credenciales ni apertura automática |
| 10. ChatGPT supervisado | parcial | Conservar ruta especializada hasta paridad; mismo Session nativo y autoridad OAuth original; pruebas externas solo autorizadas |
| 11. Regresión final | pendiente | CI exacto, perfiles offline, TUI interactiva, dos proveedores sintéticos distintos, cambiar modelo y comprobar políticas; pruebas externas separadas |

En el pin, packages/core/src/plugin/hooks.ts declara que solo tool.execute.before tiene canal de fallo Tool.Error; session hooks no. El ledger necesita puerta explícita que no dependa de que un plugin opcional siga cargado. No ocultar herramientas en el modelo como sustituto del control de ejecución. No mezclar resultados sintéticos con facturación ni atribuir mejoras del supervisor al compositor normal.

## Auditoría posterior (agente local, solo lectura)

Ejecutar el [prompt canónico de auditoría final](PROMPT_AUDITORIA_FINAL.md) sin alterar el checkout. Registrar sus resultados en los registros existentes mediante un cambio posterior autorizado. La auditoría debe distinguir la ruta nativa normal de las rutas especializadas, y nunca declarar equivalencia a partir de documentación o pruebas aisladas.

Rollback C1: revertir este commit; no altera runtime instalado ni pins. No confundir parche candidato con funcionalidad activa.
