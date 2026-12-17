# AgentOps Lab

Asistente de TI en español e inglés para **Lume Systems**, una empresa ficticia. Consulta políticas, abre un borrador de incidencia y comprueba qué versión se confirmó. El laboratorio no bloquea equipos, envía mensajes ni registra incidencias fuera de la máquina.

![Borrador de incidencia con evidencia documental](evidence/proposal.png)

## Empezar en Windows 11

Descomprime el proyecto y abre **Demo.cmd** con Python 3.12 instalado. Se abre la [demo grabada](http://127.0.0.1:18765). Elige una consulta de la lista y pulsa la flecha. Para comprobar el triaje, selecciona «Falla la VPN.», abre la incidencia e indica **Grupo** y **Bloqueo**. Revisa la propuesta P2 para Redes y cancela o confirma.

La demo ofrece 36 preguntas en su idioma original. Cambia entre ES y EN para verlas todas. Reutiliza la extracción y la respuesta que generó Qwen durante la evaluación. La búsqueda, la validación de citas, el formulario, el cálculo de prioridad y el registro en `.local/replay.sqlite` se ejecutan en el momento. Funciona sin GPU, Ollama, Docker ni conexión a Internet. Para arrancarla por consola usa `python3.12 replay.py --open`.

Los tres modos comparten el puerto 18765. Antes de cambiar de modo, detén el servidor de Python con Ctrl+C o ejecuta `docker compose stop` desde la carpeta del laboratorio si estás usando Docker. La demo grabada tiene su propia base e historial. Las pruebas de Docker conservan los tickets ficticios en la base de Compose.

## Consultas libres con Qwen en Windows 11

Necesitas Python 3.12, Ollama y los pesos de `qwen3:14b` instalados en la cuenta de Windows. No hacen falta paquetes adicionales para este recorrido. En PowerShell ejecuta lo siguiente.

```powershell
$env:AGENTOPS_LAB_DIR = 'C:\ruta\al\proyecto\agentops-lab'
Set-Location $env:AGENTOPS_LAB_DIR
python3.12 start.py
```

Para que los commits públicos tampoco incluyan tu correo personal, usa el alias y la dirección `noreply` que GitHub muestra en **Settings → Emails**. Define las variables en la misma sesión de PowerShell antes de crear commits:

```powershell
$env:GIT_AUTHOR_NAME = 'Nombre público'
$env:GIT_AUTHOR_EMAIL = 'ID+usuario@users.noreply.github.com'
$env:GIT_COMMITTER_NAME = $env:GIT_AUTHOR_NAME
$env:GIT_COMMITTER_EMAIL = $env:GIT_AUTHOR_EMAIL
```

Estas variables no se guardan en el repositorio y dejan de aplicarse al cerrar PowerShell.

Abre [AgentOps Lab](http://127.0.0.1:18765) o ejecuta en otra consola `Start-Process 'http://127.0.0.1:18765'`. Si utilizas Python Launcher, sustituye `python3.12` por `py -3.12`. Si has descomprimido el ZIP en otra carpeta, sitúate en ella.

El programa arranca Ollama en loopback con la nube y la poda desactivadas, reutilizando los pesos. La primera consulta puede tardar más de un minuto. Evita cargar otros modelos grandes a la vez. Pulsa Ctrl+C para terminar. El pie **Registro local · sin n8n** identifica el modo verificado. Comparte las reglas y la persistencia con la API de FastAPI. Usa HTTP de la biblioteca estándar y vectores de conceptos en memoria. El montaje completo de Docker se explica abajo. Los dos modos comparten puerto y se ejecutan por separado.

## Guion para enseñar el proyecto

1. Pulsa **Ejemplo guiado**. El asistente recibe «Me han robado el portátil de trabajo. ¿Qué tengo que hacer?».
2. Abre la cita de Seguridad de equipos, versión 3.1, página 2. El visor destaca `SEC-01-2a` entre las páginas originales. El aviso urgente y el bloqueo remoto son instrucciones de la política ficticia.
3. Pulsa **Abrir incidencia** o escribe «Abrir incidencia». Completa la etiqueta con `LM-204` y el lugar con `Santiago`.
4. Pulsa **Revisar propuesta**. Comprueba P2, Seguridad y la regla SEC-02. Edita el lugar a «Estación de Santiago». Revisa la versión nueva.
5. Pulsa **Confirmar v3**. Copia el ID que comienza por `AL-`. Abre **Seguimiento**, consulta ese ID y recarga. Verás el mismo registro, la versión, las fuentes y la ejecución del flujo. Una confirmación pendiente permite reintentar sin editar la versión.
6. Inicia otra consulta en inglés y cancela el borrador. El cierre queda trazado y no genera una incidencia.

| Pregunta o acción | Resultado esperado |
| --- | --- |
| ¿Cómo conecto la VPN? | Consultar la página sin abrir incidencia |
| ¿Qué cubre el seguro dental? | Abstención por falta de una política aplicable |
| ¿Cuánto dura el préstamo de un portátil de sustitución? | Límites incompatibles de 5 y 10 días laborables |
| Falla la VPN. | Al abrir, solicitar alcance e impacto |
| Repetir la confirmación con el mismo identificador y versión | Recuperar el ID registrado |

El idioma de los controles y fragmentos puede cambiarse durante la revisión. El mensaje, la respuesta generada y los campos guardados conservan su idioma original. Cada consulta tiene su propio triaje. El navegador recuerda la última ejecución. Guarda el ID del ticket si quieres recuperarlo tras iniciar otra consulta.

## Recorrido del montaje completo

```mermaid
sequenceDiagram
    participant U as Interfaz
    participant A as API
    participant R as Ollama e índice
    participant D as SQLite
    participant N as n8n
    U->>A: Pregunta e ID de ejecución
    A->>R: Extraer datos y recuperar páginas
    R-->>A: Respuesta e identificadores
    A->>D: Validar citas y guardar traza
    A-->>U: Evidencias y respuesta
    U->>A: Solicitar apertura
    A-->>U: Pedir datos pendientes
    U->>A: Completar o editar
    A-->>U: Propuesta versionada y regla
    alt Cancelación
        U->>A: Cancelar versión
        A->>D: Cerrar borrador
    else Confirmación
        U->>A: Confirmar versión vista
        A->>D: Persistir consentimiento
        A->>N: Webhook con autorización firmada
        N->>A: Registrar versión autorizada
        A->>D: Insertar una vez por ejecución
        A-->>N: ID de incidencia
        N-->>A: Resultado del flujo
        A-->>U: Registro y traza
    end
```

El adaptador local llama directamente a la misma operación de registro. El modelo carece de herramientas de escritura. Solo se admite la confirmación mediante una acción versionada.

## FastAPI, Qdrant y n8n con Docker Desktop

En Windows, cierra las demos de este proyecto que usen el puerto 18765 y abre **Validar.cmd**. Necesitas Python 3.12, Docker Desktop con contenedores Linux, Ollama, Node.js y npm. El lanzador equivale a `python3.12 stack.py --prepare --evaluate --browser`. Si Docker Desktop u Ollama están detenidos intenta iniciarlos. Descarga los modelos ausentes, comprueba un vector y levanta los servicios del proyecto. Reutiliza Edge si está instalado. Para las pruebas de navegador y MCP instala las dependencias de desarrollo que falten en la carpeta del laboratorio.

El estado y el último error se guardan en `.local/validacion.json`. Si falla la evaluación, el lanzador intenta igualmente las pruebas de navegador y MCP. Un estado `passed` con `evaluation` y `browser` en `true` indica que se completaron todas las etapas. Los servicios siguen disponibles tras cerrar la consola. Usa `python3.12 retire.py --apply` para detener el montaje y conservar sus datos. Ollama y Docker Desktop se administran por separado.

| Evidencia | Qué se verifica |
| --- | --- |
| `evidence/stack.json` | Recuento de fragmentos en Qdrant, acuse de n8n, versión consentida y cancelación |
| `evidence/evaluation-stack.json` | 36 casos en dos modos. Mientras se ejecuta, consulta `evaluation-stack.partial.json` |
| `evidence/browser-n8n.json` | Alta y seguimiento desde el navegador, confirmación repetida y cancelación en inglés |
| `evidence/mcp-stack.json` | Lectura del ticket del navegador por MCP y rechazo de escritura |
| `evidence/audit-stack.json` | Comprobación adicional de las trazas, las aprobaciones y las filas escritas en SQLite |

Después de completar las cuatro etapas, ejecuta `python3.12 audit_stack.py` desde la carpeta del proyecto para regenerar el último informe. El programa abre la base de Compose en modo de solo lectura. Necesita los cuatro informes de la misma ejecución y su base original. La base queda fuera del ZIP. Para comprobar una instalación recién descomprimida, ejecuta primero **Validar.cmd**.

### Ejecución por etapas

El montaje se verificó con Docker Desktop en modo Linux, Compose y Ollama accesible desde Docker Desktop como `host.docker.internal:11434`. Detén el modo rápido. Abre Ollama en Windows. Las descargas de dependencias, imágenes y pesos requieren Internet. Las consultas se procesan en el equipo. Comprueba con `docker compose ls` que no haya otro proyecto llamado `agentops-lab`.

```powershell
$env:OLLAMA_HOST='127.0.0.1:11434'
ollama list
ollama pull embeddinggemma
python3.12 stack.py --check
python3.12 stack.py
Start-Process 'http://127.0.0.1:18765'
```

Ejecuta `ollama pull qwen3:14b` solo si falta. El montaje reutiliza Ollama del host. La API solo se publica en loopback. Qdrant y n8n permanecen en la red privada. `--check` comprueba la configuración de Compose, el acceso a Docker, el nombre del proyecto y la presencia de ambos modelos. Sin esa opción, el programa arranca los servicios y verifica un registro ficticio y una cancelación. Con `python3.12 stack.py --evaluate` ejecuta además la evaluación completa. El programa devuelve un error si falla la integración o algún caso de evaluación.

- La instancia aislada importa [el workflow](n8n/agentops-lab.json) y publica únicamente `AgentOpsLabReg01` al iniciar su volumen por primera vez. Las operaciones de [importación y publicación del CLI](https://docs.n8n.io/hosting/cli-commands/) preceden al arranque del servidor. El nombre DNS `api` pertenece al montaje. No importes el JSON sobre una instancia con ese mismo ID.
- El nodo HTTP usa la URL fija `http://api:8000/internal/register`. Transmite el ID, la versión, una prueba firmada y el ID de ejecución de n8n. Se desactiva el guardado de datos de ejecución. La clave aleatoria de proceso permanece en el backend. Mantén un único proceso de API.
- En Compose se exige el callback. Sin respuesta, el consentimiento queda pendiente y el usuario puede reintentar. Si se perdió la respuesta después de la escritura, el estado persistido prevalece. `stack_check.py` exige el acuse de n8n, la cita y una sola fila en SQLite antes de escribir `evidence/stack.json`.
- Para diagnosticar el arranque, usa `docker compose ps`, `docker compose logs --tail 60 api n8n qdrant` y `docker compose exec -T api python -c "import rag; print(rag.http(rag.OLLAMA+'/api/version'))"`. Si Docker no alcanza al host, usa el modo rápido sin exponer Ollama a Internet.
- Para repetir la ingestión ejecuta `docker compose exec -T api python -c "import rag; print(rag.ingest())"`. Tras modificar el corpus, reconstruye la imagen con `docker compose up -d --build`.

## Pruebas y evaluación

```powershell
python3.12 -m unittest -v
python3.12 local_model.py flow_check.py
python3.12 local_model.py evaluate_lab.py
```

La primera orden funciona sin Ollama. La segunda ejecuta dos consultas con Qwen real, comprueba los estados y revisa la instantánea consentida en una base temporal. La tercera mide los 36 casos en ambos modos y guarda `evidence/evaluation-local-latest.json`. Cada evaluación escribe primero un archivo parcial. La [evaluación de referencia](evidence/evaluation-local.json) alimenta la demo grabada y se conserva. Para medir el montaje completo ya iniciado usa `docker compose exec -T api python evaluate_lab.py`. Guarda `evidence/evaluation-stack.json` y crea incidencias ficticias en la base de Compose. La evaluación rápida tiene una base independiente.

Para automatizar el navegador y probar MCP, instala las dependencias de desarrollo de Node.js una sola vez. La prueba rápida inicia su propio servidor y requiere el puerto libre.

```powershell
npm.cmd install
npx.cmd playwright install chromium
python3.12 browser.py --replay
python3.12 local_model.py browser.py --mcp
```

Para recorrer **el montaje completo desde Chromium**, deja Compose activo y ejecuta lo siguiente.

```powershell
$env:EXPECT_N8N='1'
node demo.cjs
Remove-Item Env:EXPECT_N8N
```

Este escenario falla si el flujo es local o falta el acuse. Guarda capturas y `evidence/browser-n8n.json` cuando se completa. Las pruebas actualizan las capturas del último recorrido. Consulta [las métricas y los límites](RESULTS.md) y [las decisiones de diseño](DESIGN.md).

## MCP de lectura

Con la API en marcha, configura el cliente para ejecutar `python3.12 mcp_read.py` desde esta carpeta por stdio. El servidor ofrece `search_documents(query)`, `get_source_excerpt(source)` y `get_ticket_status(ticket)`. Devuelve candidatos vigentes y omite el texto del aviso en el estado de incidencia. Para verificarlo usa `node client.cjs AL-XXXXXXXXXX` sustituyendo el ID. No hay herramientas de alta, edición ni confirmación.

## Retirada segura

Cierra primero el servidor rápido con Ctrl+C. El programa de retirada muestra el plan y los recursos encontrados. Sin `--apply` no modifica nada.

```powershell
python3.12 retire.py
python3.12 retire.py --apply
```

El plan detiene y retira contenedores y redes de Compose. Conserva volúmenes, bases SQLite, documentos y evaluaciones. Si también deseas eliminar los dos volúmenes dedicados, revisa y ejecuta este otro plan.

```powershell
python3.12 retire.py --volumes
python3.12 retire.py --volumes --apply
```

Para borrar también los datos de prueba, añade `--tickets` a la vista previa y a su ejecución. Para limitar la retirada a los datos del modo rápido sin Docker usa `python3.12 retire.py --local --tickets` y, tras revisarlo, añade `--apply`. La opción borra SQLite y sus diarios, incluidas las trazas. Los JSON conservan ejemplos ficticios. El código, las evidencias, el corpus, la caché local, las imágenes y los pesos de Ollama se conservan siempre. No se usa limpieza global de Docker.

**Uso previsto** · Demo local de un usuario con datos ficticios. No hay autenticación multiusuario ni autorización por propietario. No publiques los puertos ni introduzcas datos de personas reales.

## Windows desktop

AgentOps Lab for Windows includes an offline demo and an optional full local AI
stack. The demo presents recorded answers in English and Spanish, with document
citations, incident triage and simulated approval and automation. Full mode
uses your local Docker and Ollama installations.

When a validated Windows release is available, download its installer or
portable ZIP from [GitHub Releases](https://github.com/CarlosCarballido/agentops-lab/releases)
and verify the SHA-256 checksum. Launch AgentOps Lab and select a mode. See the
[installation guide](installer/INSTALL.md) for requirements, troubleshooting and
data locations.
