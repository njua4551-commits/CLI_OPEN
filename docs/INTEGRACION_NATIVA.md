# Integración nativa CLI_OPEN — plan y auditoría

Estado: candidato parcial, no calificado para producción. Base CLI_OPEN 9885e15; OpenCode fuente fijada c0ad18b402eb2827fc1ee71c171b1177b3fc02d1 (artefacto v2.3.2). Mantener main, catálogo, configuración, credenciales, sesiones, permisos, TUI, Skills, MCP y Pair Device originales. No actualizar el binario global ni usarlo como evidencia de la versión fijada.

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

Revisar SHA exacto, pin y ruta realmente lanzada. Para cada fase identificar archivo/símbolo/llamada, comprobar ruta normal de Enter, revisar fixtures existentes; pedir permiso separado para pruebas que escriben estado temporal. Distinguir implementado, conectado, probado sintéticamente, probado con proveedor real y pendiente. Verificar que MCP carga catálogo progresivamente y no inyecta todos los esquemas; demostrar búsqueda y ejecución autorizada y denegación antes de dispatch. Comparar métricas de misma tarea. Verificar TUI, conexiones, sesiones, permisos, plugins, Skills, Pair Device y cambio de proveedor. No modificar archivos, configuración, commits ni gastar inferencias adicionales. No publicar credenciales ni contenidos privados. Citar archivos y líneas; entregar informe en chat. Si falta evidencia, marcar NO VERIFICADO.

Rollback C1: revertir este commit; no altera runtime instalado ni pins. No confundir parche candidato con funcionalidad activa.
