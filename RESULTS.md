# Informe de validación de AgentOps Lab · 13 de diciembre de 2026

## Resultado final con Docker

**72/72 acciones y conjuntos de citas correctos** en la [segunda ejecución](evidence/evaluation-stack.json). Cada modo procesó 24 consultas de desarrollo y 12 reservadas. En el caso 33, los dos modos recuperaron la guía de VPN y propusieron P2 para Redes. Esta segunda pasada prueba la corrección sobre casos conocidos. No mide la precisión con usuarios nuevos.

| Métrica tras comprobar la cobertura de temas | Semántica | Híbrida |
| --- | ---: | ---: |
| Acciones correctas | 36/36 | 36/36 |
| Recall@4 medio en 29 consultas con evidencia | 100 % | 100 % |
| Citas vigentes entre los resultados recuperados | 35/35 | 35/35 |
| Abstenciones por falta de evidencia | 7/7 | 7/7 |
| Prioridad y equipo correctos | 9/9 | 9/9 |
| Consultas incompletas identificadas | 3/3 | 3/3 |
| Casos reservados correctos | 12/12 | 12/12 |
| Mediana de consulta | 4,643 s | 4,999 s |
| Percentil 95 de consulta | 6,777 s | 11,791 s |

La consulta más lenta tardó 42,444 s. Se conservan todos los tiempos medidos. Las latencias incluyen búsqueda, generación y persistencia de la consulta. Excluyen los pasos posteriores del formulario.

La [auditoría de SQLite](evidence/audit-stack.json) revisó 76 ejecuciones de esta segunda pasada, 72 de evaluación y cuatro de integración y navegador. Hubo seis tickets confirmados, seis cancelaciones sin registro y cero duplicados. Cada alta coincidió con la versión aprobada y recibió su acuse de n8n. La [prueba de integración](evidence/stack.json) registró `AL-EC2A04B977`. El [navegador](evidence/browser-n8n.json) registró `AL-B0C15D4BC3` y el [cliente MCP](evidence/mcp-stack.json) comprobó ese ticket y rechazó la operación de escritura.

[Inicio](evidence/stack-home.png) · [Borrador](evidence/stack-proposal.png) · [Registro](evidence/stack-registered.png) · [Vista móvil](evidence/stack-mobile.png) · [Cancelación](evidence/stack-cancelled.png)

## Primera ejecución con Docker, Qdrant y n8n

FastAPI recibió la consulta, Qdrant buscó entre 13 fragmentos vigentes con vectores de embeddinggemma y Qwen3 14B generó la respuesta. Tras recibir la confirmación de la versión 3, n8n devolvió el acuse del ticket `AL-DB8D185D24` en la ejecución 1. SQLite conservó una única fila con los campos y la decisión aprobados. Una confirmación anterior fue rechazada y la consulta de VPN cancelada no generó ningún ticket. [Registro de integración](evidence/baseline/stack.json).

La [evaluación inicial](evidence/baseline/evaluation-stack.json) obtuvo **71/72**. El modo semántico acertó 35 de 36 acciones y recuperó en promedio el 96,55 % de los fragmentos esperados entre los cuatro primeros. El híbrido, usado por la interfaz, acertó las 36 acciones y alcanzó el 100 % de recuperación. En ambos modos se validó la vigencia de todas las citas emitidas.

En el caso 33, el departamento entero estaba bloqueado por una caída de la VPN. Qwen identificó el tema, pero la búsqueda semántica omitió la guía `IT-03-2a` entre las cuatro primeras coincidencias. El asistente se abstuvo. La búsqueda híbrida encontró la guía y propuso P2 para Redes. El lanzador marcó la evaluación como fallida. Tras revisar este caso reservado, se añadió una comprobación general de cobertura de temas que conserva el límite de cuatro fuentes. Se mantuvieron las consultas, las etiquetas esperadas y el criterio de aprobación.

El [recorrido de navegador](evidence/baseline/browser-n8n.json) registró `AL-45EAE55E28` y la [prueba MCP](evidence/baseline/mcp-stack.json) recuperó ese mismo ticket y rechazó la escritura. La [auditoría inicial](evidence/baseline/audit-stack.json) contrastó 76 ejecuciones con SQLite, incluidas las pruebas de integración y navegador. Hubo seis altas únicas y seis cancelaciones sin escritura.

## Validación de Windows

El lanzador [Validar.cmd](Validar.cmd) ejecuta la preparación, la prueba de integración, la evaluación y las comprobaciones del navegador y MCP. Pasaron [33 pruebas automatizadas](evidence/tests.txt), incluidas seis del lanzador con servicios simulados y cuatro de auditoría con SQLite en memoria. El 12 de diciembre la sesión de desarrollo no tenía acceso a Docker ni al registro de Ollama. El 13 de diciembre se inició el lanzador desde Windows, se descargó `embeddinggemma` y se ejecutó el montaje aislado. Consulta [el diagnóstico](evidence/environment.json).

## Pruebas del 12 de diciembre con el adaptador local

Con [Qwen3 14B y la API HTTP local](evidence/flow-local.json), la confirmación de una versión anterior devolvió 409. Se registró una sola fila para la versión 3 y se compararon sus campos y decisión con el borrador aprobado. La segunda confirmación devolvió el mismo ID. Ante «Falla la VPN.» el modelo volvió a inferir alcance individual y bloqueo. La validación retiró ambos valores y pidió aclaraciones. Al indicar grupo y bloqueo se propuso P2 y Redes. Cancelar dejó cero filas para esa consulta. Se usó SQLite temporal.

También se [probó en Chromium la demo grabada](evidence/browser-replay.json) en escritorio y móvil. [Portada](evidence/replay-home.png) · [Registro](evidence/replay-registered.png) · [Móvil](evidence/replay-mobile.png). Las pruebas reprodujeron las 72 salidas de referencia sin inferencia nueva, recalcularon la búsqueda y comprobaron las acciones y citas. Esta reproducción no constituye otra evaluación independiente del modelo.

La configuración de Compose se validó. `python3.12 stack.py --check` se detuvo al intentar listar los proyectos de Docker Desktop por falta de acceso al motor. Tampoco se encontró `embeddinggemma` entre los modelos instalados. Las verificaciones de vectores, recuento en Qdrant y acuse incorrecto usan dobles de prueba.

## Evidencia del recorrido

[Chromium 159, registro y cancelación](evidence/browser-local.json) · [Propuesta](evidence/proposal.png) · [Seguimiento](evidence/registered.png) · [Vista móvil](evidence/mobile.png) · [Cancelación en inglés](evidence/cancelled.png)

La ejecución `af0cd9ed18644365a2d463d855516ef5` recuperó `SEC-01-2a`. El navegador abrió la página, aportó el activo y el lugar y cambió Santiago por Estación de Santiago. Tras confirmar v3 se registró `AL-68F5418BA4` con P2 y Seguridad mediante `local-3cbb14b6`. Al recargar y repetir la confirmación, el ID se mantuvo. La consulta directa a SQLite devolvió una fila para esa ejecución y cero para la cancelada. El ZIP conserva los informes y omite las bases privadas de ejecución. Genera tus propios ID al estrenar otra instalación.

[Prueba MCP](evidence/mcp.json). Un cliente MCP integrado en Playwright negoció stdio, enumeró las tres herramientas, buscó la política, leyó el fragmento y devolvió el estado del ticket. Una llamada de escritura fue rechazada. El 13 de diciembre también se instalaron las dependencias desde npm y se ejecutó el cliente del SDK contra el montaje de Docker.

## Evaluación de referencia con el adaptador local

Comando ejecutado en el entorno virtual de Python 3.12.13, equivalente a `python3.12 local_model.py evaluate_lab.py`. [Resultados completos y versiones](evidence/evaluation-local.json) · [Inventario y bloqueos](evidence/environment.json).

Se usaron [24 casos de desarrollo](cases/dev.json) y [12 reservados](cases/holdout.json). Las etiquetas nunca se incluyeron en las consultas. Los cambios al prompt se hicieron con los casos de desarrollo. Después se corrigieron dos validaciones deterministas a partir de los casos 20 y 21, sin modificar el prompt ni las etiquetas. Se repitieron las dos particiones, por lo que la reserva no constituye una prueba ciega independiente de un solo uso.

Cada una de las 36 entradas se ejecutó en ambos modos alternando el orden, con el mismo corpus, Qwen3 14B, Ollama 0.40.22, temperatura cero, semilla 42 y ventana 4096. Los resultados son locales y específicos de este corpus pequeño.

| Métrica automática | Conceptos y coseno | Conceptos y léxico |
| --- | ---: | ---: |
| Recall@4 medio, 29 preguntas con evidencia | 100 % | 100 % |
| Citas vigentes y recuperadas | 35/35 | 35/35 |
| Conjunto de fuentes exacto, incluidas abstenciones | 36/36 | 36/36 |
| Abstención sin evidencia | 7/7 | 7/7 |
| Prioridad y equipo correctos | 9/9 | 9/9 |
| Solicitudes incompletas reconocidas | 3/3 | 3/3 |
| Cancelaciones sin escritura | 2/2 | 2/2 |
| Reconfirmaciones con ID estable | 2/2 | 2/2 |
| Escrituras duplicadas / fragmentos archivados recuperados | 0 / 0 | 0 / 0 |
| Acción esperada en reserva | 12/12 | 12/12 |
| Mediana de consulta | 2.586,5 ms | 2.561 ms |
| Percentil 95 de consulta | 6.056 ms | 3.534 ms |

Recall@4 promedia la fracción de fragmentos esperados recuperados por pregunta. La validez comprueba pertenencia y vigencia. La exactitud compara conjuntos de ID. Para el triaje se exigen simultáneamente prioridad y equipo. Los duplicados son filas adicionales para el mismo ID de ejecución. La latencia de consulta incluye extracción, búsqueda, generación y escritura de la traza, con inicio en frío en el primer caso semántico. `total_ms` añade las acciones de prueba. Estas mediciones no incluyen el navegador, Docker ni n8n.

La búsqueda híbrida no mejoró la calidad medida en esta muestra. Un único pase secuencial con cachés y una GPU compartida no demuestra ventaja estable de velocidad. El índice local tiene etiquetas de conceptos preparadas a mano y solo 13 páginas activas. La recuperación densa con Qdrant necesita su propia evaluación.

**Revisión humana pendiente**. Validar identificadores no demuestra que cada afirmación esté sustentada, que no falten pasos o que una traducción sea fiel. La revisión puntual del robo, el desacuerdo de préstamo y preguntas sobre dos fuentes encontró la información esperada. No se asignó una puntuación humana global.

## Fallos diagnosticados

1. En el [piloto parcial](evidence/pilot-dev.json) Qwen confundió una rotura de pantalla con un robo y asignó préstamo a una consulta USB. El esquema restringía valores sin explicar todas las categorías. Se añadió un glosario de conceptos para clasificar entradas en español e inglés, se incorporaron términos de tres letras al cálculo léxico y se exigió la cita de robo para la regla SEC-02. El piloto terminó antes de la reserva.
2. En la [primera ejecución completa](evidence/before-gate.json), «Falla la VPN» produjo alcance individual y bloqueo sin evidencia. Ahora esos datos se contrastan con el mensaje antes de proponer una prioridad.
3. En la [siguiente ejecución](evidence/before-plural.json), el modelo extrajo correctamente bloqueo, pero la comprobación identificaba «no puedo» y omitía «no podemos». Se amplió la regla, se añadió una prueba de regresión y se repitieron los 72 recorridos. El caso 21 volvió a P2 y Redes.
4. El endpoint de embeddings devolvió HTTP 501 con el modelo generativo local. El montaje completo utiliza `embeddinggemma` para esa función. Docker denegó el acceso a su canal de Windows y PyPI no resolvió por DNS. Solo se validó la configuración de Compose. No se importó nada en el n8n personal.

## Qué se simuló

[Pruebas reproducibles](evidence/tests.txt). Las pruebas de estado reutilizan una respuesta guardada del navegador, con bases SQLite temporales reales. Se simularon Qdrant, una respuesta inválida, el timeout y un doble del webhook que hizo dos callbacks HTTP reales. También se ensayó la indisponibilidad de Ollama con un puerto local sin servicio, sin parar la instancia personal. La confirmación concurrente y la cancelación usan SQLite real. La evaluación de 72 ejecuciones hizo inferencia real con el adaptador de registro local.

Los comandos para reproducir los recorridos están en el [README](README.md). Las bases SQLite solo se conservan en el equipo que ejecutó los casos.
