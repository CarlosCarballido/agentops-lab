# Arquitectura y decisiones

## Límites del proyecto

La carpeta contenedora del portfolio no tenía repositorio Git. Se creó un repositorio local en `agentops-lab`, sin remoto ni cambios en el código de la web. No se modificaron los modelos, los volúmenes o los workflows previos del usuario.

Se encontraron `motor.mjs`, `evaluar.mjs` y `evaluacion.json` en la carpeta local de triaje de TI de Copilot Studio. Se portaron a Python la matriz, los equipos, la prioridad mínima de seguridad, la distinción entre extracción y decisión y el filtro de posibles secretos. Los casos 16 a 24 adaptan las nueve entradas anteriores con sus expectativas. Se conservó la configuración de inferencia determinista de Qwen, con un límite de generación de 360 tokens. Se reescribieron la persistencia y el flujo de consentimiento. No se importó el workflow original ni se contabilizaron sus resultados como pruebas nuevas.

No se encontró el Enterprise Knowledge Assistant entre los proyectos accesibles. Se construyó la recuperación desde cero. HRSupport y Contoso no están conectados a este laboratorio.

## Componentes

| Componente | Responsabilidad |
| --- | --- |
| `web/` | Cliente sin CDN ni compilación. Chat, formulario, visor de páginas y seguimiento en ES/EN |
| `server.py` y `main.py` | Adaptador común y aplicación FastAPI. Los manejadores síncronos se ejecutan fuera del bucle de eventos para permitir el callback del flujo |
| `rag.py` | Esquemas, consulta a Ollama, índice, recuperación y validación de citas |
| `lab.py` | Transiciones, reglas, consentimiento, firmas y transacciones SQLite |
| `n8n/agentops-lab.json` | Un webhook y una petición HTTP a una operación fija |
| `mcp_read.py` | Interfaz de lectura JSON-RPC por stdio sobre la misma API local |
| `evaluate_lab.py` | Medición por caso, método de búsqueda y partición |

## Documentos y recuperación

El [corpus](corpus/policies.json) tiene tres documentos vigentes con 13 fragmentos y un documento archivado con dos. Las páginas bilingües son el original del laboratorio. El visor usa la numeración declarada en JSON. No se extrae texto de PDF ni se usa OCR.

La ventana temporal incluye el inicio y excluye el final. El corte reproducible es el 12 de diciembre de 2026, configurable mediante `ASOF`. Cada ejecución conserva una huella SHA-256, el texto de las fuentes citadas y el orden de recuperación. Si se edita el corpus, los fragmentos guardados conservan su texto, pero el visor del documento completo lee la edición instalada. Conserva el corpus junto a las evaluaciones.

- **Rápida**. Qwen identifica conceptos de un vocabulario controlado. Se calcula la similitud coseno entre el conjunto binario de conceptos de la consulta y las etiquetas editoriales de cada página. Se conservan cuatro candidatos, incluidos posibles empates de puntuación cero. Esta referencia es específica del dominio.
- **Compose**. Ollama genera vectores densos con `embeddinggemma` y Qdrant busca por coseno. El nombre de la colección incorpora la huella de contenido y configuración. Los ID UUIDv5 de los puntos son estables. El upsert con espera evita duplicados. Un corpus cambiado genera otra colección y la antigua se conserva hasta retirar el volumen.

En Compose, tras ordenar los resultados en cada modo, se comprueba si los cuatro primeros cubren los temas detectados por Qwen. Si falta uno, se incorpora el primer fragmento vigente de ese tema que devolvió Qdrant y se retira el último candidato que no sea necesario para mantener la cobertura. Se preservan las dos políticas de préstamo en conflicto. La regla usa las etiquetas editoriales de las políticas y no consulta las respuestas de evaluación. Un tema mal inferido puede desplazar un fragmento útil. El ajuste surgió tras revisar el caso 33, por lo que su repetición sirve como prueba de regresión.
- **Híbrida**. A la puntuación semántica se añade la coincidencia léxica, ponderada por frecuencia inversa de documento con factor 0,18 y normalizada por la raíz del tamaño de la consulta. Es el modo de la interfaz. No se entrenaron pesos sobre los casos reservados.
- **Discrepancias**. Los dos límites de préstamo están anotados con el mismo grupo de conflicto. Si se identifica la intención, ambas fuentes pasan al conjunto candidato. Al citarse una para una consulta de préstamo se muestran las dos y se señala el desacuerdo. Es una regla editorial limitada a este conflicto conocido.

El generador recibe exclusivamente los cuatro fragmentos seleccionados para la pregunta y debe devolver JSON con respuesta e identificadores. Se comprueban tipos, longitudes, enumeraciones y pertenencia de las citas al conjunto vigente recuperado. Sin cita o sin texto se presenta una abstención. Ante identificadores inválidos, un esquema incorrecto o un servicio caído, el servidor devuelve un error controlado y no crea un borrador. Una cita estructuralmente válida todavía puede respaldar solo parte del texto. La revisión de fidelidad es humana.

## Triaje

Para el robo o pérdida se requiere el concepto correspondiente y la cita `SEC-01-2a`. La regla **SEC-02** solicita etiqueta de activo y lugar. Propone P2 y Seguridad. El resumen se puede corregir. En otros casos se piden resumen, alcance e impacto. El backend contrasta las dos dimensiones de impacto con indicios explícitos en el texto y pide los datos dudosos mediante el formulario. La extracción puede fallar en paráfrasis o negaciones. Las propuestas siempre requieren revisión humana.

**IT-01** cruza alcance e impacto.

| Alcance | Bloqueo | Servicio parcial | Menor |
| --- | --- | --- | --- |
| Organización | P1 | P2 | P3 |
| Grupo | P2 | P3 | P4 |
| Persona | P3 | P3 | P4 |

**SEC-01** eleva P3 y P4 de seguridad a P2. Mantiene una P1 existente. El equipo depende de la categoría. Redes recibe VPN, Identidad recibe cuentas, Soporte de equipos recibe hardware, Aplicaciones recibe software, Mensajería recibe correo y Seguridad recibe phishing. El resto va a Soporte TI. El modelo no elige prioridad, ID ni autorización.

## API y persistencia

| Operación | Contrato |
| --- | --- |
| POST `/api/ask` | ID UUID sin guiones, pregunta `q`, `lang`, `mode`. Reutilizar ID con otra carga da 409 |
| GET `/api/runs/{id}` | Datos, eventos, versión y estado |
| POST `/api/runs/{id}` | `op` entre open, edit, confirm y cancel, `version` entera y `fields` para editar |
| GET `/api/tickets/{id}` | Consulta del registro por ID de incidencia |
| POST `/internal/register` | ID, versión confirmada, firma HMAC y ejecución del workflow |
| POST `/api/search` | Consulta documental sin crear ejecución persistente |
| GET `/api/excerpt/{id}` | Fragmento vigente por ID |
| GET `/api/docs/{id}` | Páginas del documento para el visor |

SQLite es suficiente para el laboratorio de un usuario. `runs` guarda la proyección del estado y sus eventos. `tickets` conserva la instantánea consentida con índice único por ejecución. Se usan transacciones `BEGIN IMMEDIATE`. La API guarda primero el consentimiento y libera la transacción antes del webhook para que n8n pueda volver a entrar en el backend. La escritura y el cambio a registrado se hacen dentro de una misma transacción.

Cada edición incrementa la versión. Una versión antigua, una cancelada o una incompleta no pueden generar incidencias. Repetir la confirmación devuelve el ID original. Un reintento firmado del callback también lo devuelve. Si falla el webhook, la confirmación sigue pendiente. La clave de idempotencia es la ejecución, no la similitud de un texto. Pulsar Nueva consulta crea una ejecución independiente de forma deliberada.

El proceso genera una clave HMAC efímera. La firma autoriza solo el registro de esa ejecución y versión. No se guarda en las trazas ni en el export. Los avisos y resúmenes se conservan en SQLite, por lo que se requieren datos ficticios. El filtro de secretos es heurístico. Este diseño no cubre clientes no confiables o usuarios simultáneos con permisos diferentes.

## Texto para el portfolio

**ES** · Desarrollé AgentOps Lab, un asistente bilingüe de TI con Qwen, FastAPI y Qdrant. Comparé dos estrategias de búsqueda con 36 consultas y probé en el navegador cómo n8n registra la versión aprobada de cada incidencia. Verifiqué en SQLite que repetir la confirmación no genera duplicados y que las tres herramientas MCP solo permiten consultas.

**EN** · I built AgentOps Lab, a bilingual IT assistant using Qwen, FastAPI and Qdrant. I compared two retrieval strategies across 36 queries and ran browser tests to check that n8n registered the approved ticket version. I verified in SQLite that repeated confirmations created no duplicates and tested three read-only MCP tools.
