# Prompt de auditoría funcional final de CLI_OPEN

> Consulta [MEJORAS.md](../MEJORAS.md) como índice vigente de evidencia y pendientes, no como sustituto de la comprobación funcional. La auditoría sigue siendo independiente y de solo lectura: verifica los requisitos completos, no reimplementes nada ni declares cierre a partir de la matriz.


Copia el siguiente texto en una sesión normal de CLI_OPEN cuando la implementación haya finalizado. La auditoría es independiente de la implementación; no autoriza editar nada.

---

Realiza una auditoría funcional de CLI_OPEN desde la sesión actual.

El objetivo es comprobar que estamos utilizando OpenCode completo con las mejoras de CLI_OPEN integradas realmente en su motor nativo, no solamente en el modo supervisado de ChatGPT, ni como opciones visuales sin conexión al motor. Usa como requisitos obligatorios N01–N18 de docs/INTEGRACION_NATIVA.md y conserva las protecciones F0–F7.

**0. Identifica el entorno y la evidencia**

- Indica commit exacto, rama, estado del checkout, plataforma, versión/pin de OpenCode, SDK y binario que efectivamente usa el lanzador, distinguiéndolo del binario global.
- Comprueba la ruta ordinaria de ejecución desde Enter en la TUI. Identifica sesión, agent loop, resolución del proveedor, herramientas, permisos, políticas CLI_OPEN y despacho.
- Distingue qué información se obtiene de inspección, pruebas existentes, ejecución sintética local, ejecución real y resultados de CI del SHA exacto.

**1. Verifica las funcionalidades originales**

- Catálogo completo de proveedores y modelos.
- Conexiones anteriores, incluido 9Router; OAuth y API sin exponer credenciales.
- TUI y comandos originales de OpenCode.
- Sesiones, historial y configuraciones.
- Pair Device.
- Agentes, plugins, Skills y conexiones MCP.
- Sistema de herramientas y permisos, confirmaciones y denegaciones originales.

**2. Comprueba nuestras mejoras obligatorias**

- Optimización de contexto y compactación nativa.
- Memoria selectiva y persistente con consentimiento y alcance.
- Razonamiento adaptativo conforme a capacidades del modelo.
- Delegación automática de tareas con subagentes nativos.
- Code Mode general: reutilizar el ejecutor nativo con límites.
- MCP Code Mode inspirado en Cloudflare: descubrimiento progresivo (search), ejecución compuesta (execute), esquemas bajo demanda, filtrado de resultados, preservación de conexiones y permisos. Comprueba que no se envían todos los esquemas al modelo por defecto cuando el modo está disponible y habilitado. Verifica el modo directo de compatibilidad.
- Autocorrección y verificación de resultados.
- Detección automática de Linux, Windows, macOS y WSL y control de recursos; marca plataformas no verificadas.
- Optimización del consumo de tokens: comparar misma tarea/modelo y distinguir bytes, estimaciones, tokens reportados, número de solicitudes y coste verificado. Los aproximadamente 1.000 tokens iniciales para más de 2.500 operaciones de Cloudflare son una referencia, no un resultado garantizado de CLI_OPEN.
- Mejoras de Pair Device.
- Presupuestos y control de consumo durables, incluyendo solicitudes principales, auxiliares, reintentos, compactación y subagentes.
- Configuración individual de extensiones desde la TUI, conectada a políticas efectivas.
- ChatGPT supervisado opcional, con protecciones preservadas.
- Compatibilidad con diferentes proveedores y modelos.

**3. Realiza pruebas funcionales**

No te limites a leer documentación, configuración, AGENTS.md, este prompt o declaraciones del modelo. Comprueba si cada mejora está conectada al flujo real del motor nativo desde la conversación ordinaria.

Identifica qué funciones se ejecutan automáticamente, cuáles requieren activación manual, cuáles son incompatibles con el modelo seleccionado y cuáles existen en el código, pero todavía no están integradas o activadas.

Prioriza pruebas locales deterministas, proveedores simulados y evidencias existentes del SHA exacto. Comprueba al menos dos adaptadores de proveedor simulados distintos y modelos con/sin herramientas o razonamiento cuando existan fixtures autorizados. Comprueba el cambio de proveedor y la conservación de políticas usando simulación o evidencia previa; no alteres la selección ni conexiones reales durante esta auditoría.

Verifica permisos permitidos/denegados, cancelación, presupuestos agotados, recuperación de estados inciertos, sesiones persistentes y ausencia de regresiones. Para MCP, verifica un catálogo sintético de 2.500 operaciones inocuas, búsqueda y ejecución selectiva, revocación, llamadas anidadas, límites y tamaño del contexto inicial y total. No declares real el ahorro de tokens basándote en una heurística o solo en el tamaño de un parche.

Comprueba CI y el artefacto realmente ejecutado. Si una prueba necesita crear archivos temporales, iniciar servicios, cambiar estado, realizar emparejamiento o consumir inferencias externas, no la ejecutes bajo esta autorización de solo lectura: describe el procedimiento, solicita permiso separado si es necesario o marca NO VERIFICADO. Las pruebas unitarias, el éxito sintético, la ejecución real con un proveedor y la facturación son evidencias distintas.

**4. Presenta los resultados en una tabla**

Incluye una fila por cada requisito N01–N18, desglosando sus subfunciones cuando tengan resultados distintos:

| ID / funcionalidad | Estado | Evidencia técnica | Archivo y línea/símbolo | Prueba realizada y resultado | Ruta normal o supervisada | Compatibilidad con otros proveedores | Problemas encontrados |
| --- | --- | --- | --- | --- | --- | --- | --- |

Estados:

- FUNCIONAL: comprobado mediante ejecución del flujo correspondiente, con el alcance exacto de la prueba declarado. Un fixture sintético puede demostrar una función en ese fixture, pero no cualifica un proveedor externo ni una plataforma no probada.
- PARCIAL: funciona con limitaciones o solo en una parte de la ruta prevista.
- SIN INTEGRAR: existe, pero no está conectado al motor general o el parche aún no está compilado/activado.
- NO IMPLEMENTADO: no existe.
- NO VERIFICADO: no fue posible comprobarlo.

**5. Restricciones absolutas**

- Solo lectura. No modificar archivos ni configuraciones, no generar informes en archivos, no instalar dependencias ni cambiar versiones.
- No realizar commits, crear ramas, push ni publicar cambios.
- No cambiar proveedores/modelos reales, eliminar conexiones, iniciar OAuth ni emparejar dispositivos.
- No exponer credenciales, tokens de autenticación, contenidos privados o rutas sensibles.
- No consumir inferencias externas adicionales, gratuitas o de pago.
- No ampliar permisos, ejecutar acciones destructivas ni desactivar protecciones.
- No presentar pruebas simuladas como ejecución real de proveedores externos.
- No declarar una funcionalidad operativa sin evidencia, ni equiparar documentación o controles visuales con integración.

**6. Conclusión obligatoria**

Determina si CLI_OPEN es realmente OpenCode completo con mejoras adicionales en una única ruta principal de ejecución o si sigue teniendo dos sistemas separados.

Entrega exclusivamente en el chat un informe con resultados, problemas pendientes priorizados, archivos y símbolos implicados, recomendaciones para corregirlos y criterio final GO/NO-GO para la integración completa. NO-GO si algún requisito obligatorio sigue pendiente, parcial o no verificado; distingue limitaciones legítimas de capacidades de un modelo de una falla de implementación. No modifiques el proyecto para resolver los problemas detectados.

---
