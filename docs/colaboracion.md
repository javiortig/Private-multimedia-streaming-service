# Cómo coordinamos el proyecto

El propietario puede reorientar los encargos en el chat. El integrador se ocupa de todas las tareas técnicas y explica qué se quiere demostrar, qué se delega y qué decisión se desprende de la evidencia. Esta versión en Git incorpora la coordinación compartida y sustituye para ese punto a la propuesta inicial en Word.

## Cadencia

| Momento | Conversación | Trabajo de los agentes |
| --- | --- | --- |
| Inicio de un hito | El integrador presenta propósito, reparto, texto del encargo y prueba prevista. El propietario puede ajustar prioridades. | Comenzar el trabajo que ya esté dentro del alcance autorizado. |
| Ejecución | Dar noticias cuando se obtiene evidencia relevante o cambia un supuesto. | Investigar, configurar, probar, corregir y dejar pasos reproducibles en la rama. |
| Bifurcación | Si las alternativas implican un cambio material para el propietario, explicar opción recomendada, alternativa y consecuencias. Esperar su elección para esa parte. | Completar las tareas independientes y preparar evidencia comparable. |
| Cierre | Mostrar el resultado, las pruebas y el prompt completo para el chat siguiente. | Revisar el cambio, repetir las pruebas tras integrar y dejar actualizado el relevo. |

Un encargo contiene **objetivo, alcance editable, resultado esperado y entrega**. El revisor recibe el requisito original, la versión y los pasos de ensayo. El integrador conserva la responsabilidad sobre el Compose común. Una propuesta puede revisarse directamente con un comentario sobre su texto antes del siguiente hito.

## Relevo del orquestador

Javier y el integrador usan un solo chat de coordinación por hito. El integrador mantiene ahí las decisiones, la ejecución, la revisión y las correcciones, aunque haya que esperar una autorización o una dependencia. Javier abre el chat del siguiente hito después del cierre. El relevo recoge la evidencia que justifica el estado alcanzado, las condiciones que afectan al siguiente hito y su primer encargo.

1. Actualiza [el tablero](plan.md) y [el relevo vigente](relevo.md). Registra el último commit de trabajo verificable, qué se probó y cómo, el estado de los servicios que se dejan activos y cualquier limitación o decisión del propietario que afecte al siguiente encargo. Incluye en Git un resumen de la evidencia que se guarda localmente.
2. Escribe el primer encargo con un resultado observable, el alcance autorizado y una prueba de aceptación. Incluye qué necesita decidir Javier y dónde están las instrucciones para reproducir el recorrido.
3. Sustituye el bloque «Prompt para el siguiente chat» por el texto exacto que Javier deberá pegar. Incluye el proyecto, el hito que se retoma, los archivos de entrada y el resultado que se debe conseguir. Ejecuta `make relevo` para comprobar el formato. El revisor puede usar únicamente ese prompt y el repositorio para comprobar que entiende el estado y el primer encargo.
4. Guarda el cierre en Git y entrega a Javier ese mismo prompt completo en el mensaje final. Git conserva los relevos anteriores. El nuevo orquestador verifica la rama y el modelo, lee los archivos pertinentes y presenta el reparto y la prueba del siguiente encargo.

## Documentación en cada cambio

El implementador actualiza los contratos del código y las instrucciones de uso afectadas en su propia entrega. El revisor comprueba que las entradas, salidas y efectos descritos coinciden con la implementación. El integrador actualiza el tablero y registra las decisiones que afectan a varios componentes. Una guía de instalación o restauración completa puede tener su propio encargo.

En Python se sigue PEP 257. Las funciones sencillas llevan un resumen de una línea. Las funciones con más condiciones describen también los argumentos, los retornos y las excepciones o efectos que el llamador debe conocer. Los scripts de Shell abren con propósito, dependencias, entradas y salidas relevantes. Los comentarios explican decisiones como adquirir un bloqueo antes de calcular una reserva o publicar un archivo solo cuando está completo. [PEP 257](https://peps.python.org/pep-0257/) · [Guía de comentarios para Shell](https://google.github.io/styleguide/shellguide.html#s4-comments)

`make comprobar-docs` busca docstrings en archivos Python y una cabecera en Shell, el Makefile y el Compose. Incluye los ejecutables sin extensión en `scripts/` y los archivos nuevos visibles para Git. Funciona con Python y Git, sin arrancar el laboratorio. El revisor valida los contratos de las funciones de Shell y comprueba la exactitud y utilidad de las descripciones.

## Prácticas que hemos adaptado

- El equipo de ingeniería de OpenAI describe cómo orienta a los agentes mediante un archivo breve de entrada y documentación versionada. Aquí `AGENTS.md` enlaza al contrato y al plan, y las decisiones dejan una razón y una prueba. [Experiencia de OpenAI](https://openai.com/index/harness-engineering/) y [ExecPlans](https://developers.openai.com/cookbook/articles/codex_exec_plans).
- Anthropic describe un coordinador con trabajadores, evidencia del entorno y puntos de consulta humana. Aquí el paralelo se utiliza para recorridos independientes. La decisión que modifica el servicio vuelve al propietario con resultados observados. [Building effective agents](https://www.anthropic.com/research/building-effective-agents).
- En sus ensayos con agentes de larga duración, Anthropic documenta el valor de probar el recorrido de usuario y dejar resultados para el siguiente agente. En este proyecto se registra por separado una prueba de API, una prueba de navegador y una simulación. [Experimentos de Anthropic](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents).

## Dónde intervenir y cómo reconstruir un cambio

Abre esta carpeta de proyecto en Claude Code, desde la app de escritorio o la terminal, o ejecuta `make orquestar`. Escribe al integrador en el chat principal para cambiar la prioridad, pedir que detenga un encargo o devolver un hallazgo al autor. La llamada a cada subagente y su respuesta aparecen en la conversación del integrador. `/agents` lista los perfiles del proyecto. El agente de revisión entrega sus resultados al integrador, que decide si se puede cerrar el hito según la prueba acordada. [Subagentes de Claude Code](https://code.claude.com/docs/en/sub-agents).

| Lo que quieres revisar | Dónde mirarlo |
| --- | --- |
| Objetivo, encargo, dependencia, estado y decisión pendiente | [Tablero en Git](plan.md) y `make estado` |
| Qué recibió y qué respondió un agente durante la sesión | La llamada al subagente y su respuesta en la conversación del integrador. `/agents` muestra los perfiles disponibles. |
| Modelo y esfuerzo del chat que estás usando | Selector de modelo de la app o `/model`. `/status` muestra el modelo, el esfuerzo y los archivos de ajustes cargados. `make modelo` comprueba la política, los perfiles y el modelo que resuelve una sesión nueva desde la carpeta. |
| Por qué se adoptó una decisión | Justificación escrita en el tablero, alternativas evaluadas, observaciones y comandos que las reproducen. |
| Cambios exactos y pruebas | `git log --oneline`, `git show <commit>` y los objetivos de prueba del README. |
| Cronología de una revisión por terminal | `./scripts/revisar 'Encargo de revisión acordado'` y el archivo privado de eventos que indica al comenzar. |

El registro durable contiene decisiones explicadas para el equipo. El razonamiento interno del modelo es privado. Para revisar una decisión, pide al agente sus supuestos, alternativas, evidencia y la prueba que podría invalidarla. Una nueva revisión por terminal ejecuta el perfil `revisor` con `claude -p` y consume cuota. La sesión solo puede leer archivos y ejecutar las órdenes de consulta que enumera el script. Cualquier otra herramienta se deniega sin preguntar. El script filtra la salida `stream-json` y guarda horas UTC, herramientas usadas, resultados con error, modelos y cierre en `.local/trazas/`. La CLI necesita una sesión iniciada con `claude` y `/login`. La conclusión pública se muestra en la terminal. Incorpora al tablero la conclusión que deba sobrevivir a esa sesión. Las trazas son complementarias al historial de la app y solo cubren ejecuciones de ese script. [Modo no interactivo de Claude Code](https://code.claude.com/docs/en/headless).

Durante el piloto mantenemos Claude Code y Git para evitar otra cuenta o servicio de seguimiento. Si participan más responsables o necesitamos consultar trabajos entre varios servidores, se podrá trasladar el tablero a un gestor de incidencias conservando los mismos encargos y criterios.

## Ejemplo de encargo revisable

Antes de delegar, el integrador puede proponerte este texto en el chat. El tablero conserva la versión acordada y el destino del resultado.

> **Para el revisor de precarga.** Usa la regla de tres episodios con dos espectadores. Ana está viendo el episodio 2. El 4 ya está disponible y el 5 está en cola. Muestra qué orden recibiría Sonarr. Repite el evento y avanza hasta el final de la temporada aprobada. Entrega los identificadores pedidos, la diferencia respecto al resultado esperado y un comando reproducible. Si la prueba usa un simulador, explica qué paso necesitará una verificación real.

Ante una incidencia, el integrador devuelve al autor el criterio que falló, la evidencia y el alcance de la corrección. Javier interviene cuando la solución cambia la experiencia, el coste, la visibilidad entre usuarios o el mantenimiento que asume el propietario.
