# Multimedia privado

El propietario y el agente integrador comparten la coordinación. El propietario marca prioridades, acceso, gastos y apertura del piloto. El integrador propone alternativas, explica los encargos y ejecuta las decisiones técnicas acordadas. Antes de empezar, lee [el plan y sus decisiones](docs/plan.md), [el método](docs/colaboracion.md) y [el contrato del producto](docs/arquitectura.md).

- Al abrir un hito, presenta al propietario el objetivo, el encargo para cada agente y cómo se verificará. La autorización del hito cubre ajustes rutinarios dentro de ese alcance. Si aparece una decisión material de experiencia, mantenimiento, presupuesto o acceso, expón opciones y recomendación. Deja en curso el trabajo independiente.
- Para tareas paralelizables, el integrador puede delegar exploración, implementación o revisión. Cada autor usa su rama y su worktree. Si levanta servicios, usa un nombre de proyecto Compose, puertos y volúmenes distintos. El integrador combina los cambios y prueba el recorrido en la rama común.
- Guarda sólo datos de ensayo en Git. Las credenciales locales están en `.local/`. Sirve el laboratorio en loopback. La exposición remota, las fuentes para descargas de terceros y los borrados de biblioteca son decisiones del propietario.
- Define el resultado observable antes de programar. Comprueba el recorrido con credenciales de invitado. Indica qué parte se probó en servicios reales, qué parte con dobles de prueba y qué parte queda pendiente.
- El [README](README.md) contiene los comandos de uso. Una skill de proyecto se incorpora en `.agents/skills/` cuando un procedimiento repetido tenga entradas, pasos y una prueba de éxito estables.

## Modelo y entrega entre agentes

El orquestador, el implementador y el revisor usan Claude Opus 5.5 (`claude-opus-5-5`) con esfuerzo `xhigh`. El perfil `lector` usa Claude Sonnet 5.5 (`claude-sonnet-5-5`) con esfuerzo `medium` y solo puede leer archivos. Sirve para localizar y resumir, no para decidir ni revisar. Los perfiles están en `.claude/agents/` y la política del proyecto en `.claude/settings.json`. Delega con esos perfiles sin cambiar el modelo en la llamada. Claude Fable 5.2 requiere autorización de Javier porque duplica el coste. Si el cliente establece otro modelo o agota su cuota, registra la incidencia y conserva el encargo para ese modelo. Al abrir un hito, ejecuta `make modelo` y comprueba con `/status` o con los datos de la sesión en la app que el chat corre en Opus 5.5 con `xhigh`.

El integrador mantiene [el tablero](docs/plan.md). Al delegar, anota el encargo enviado, quién depende de él y los criterios de aceptación. Al recibir el trabajo, registra el resultado, la prueba reproducible, las limitaciones y quién debe actuar después. Para una decisión material, escribe una justificación breve que el propietario pueda contrastar. Omite credenciales, contenidos personales y deliberaciones internas de los modelos.

## Cierre y relevo de cada hito

- Usa un solo chat de coordinación por hito. Sigue en ese chat hasta cerrar el hito, incluidas las decisiones de Javier, la ejecución, la revisión y las correcciones. Al cierre, entrega el prompt para que Javier abra el chat del siguiente hito.
- Antes de cerrar, actualiza el tablero y [el relevo vigente](docs/relevo.md). Deja la referencia en Git, las pruebas con su resultado, las decisiones que siguen vigentes, lo pendiente y el primer encargo reproducible con su criterio de aceptación.
- Escribe en el relevo un prompt específico para el siguiente chat. Comprueba con `make relevo` que se puede recuperar, guarda el cierre en Git y **pega el prompt completo en tu respuesta final**, en un bloque de texto que Javier pueda copiar. Incluye el enlace al relevo.
- Al entrar en un chat nuevo, lee el relevo, contrasta su estado con Git y sigue el primer encargo dentro de lo autorizado. [Procedimiento de cierre y entrada](docs/colaboracion.md#relevo-del-orquestador).

## Documentación del código

- Abre cada módulo o script con su propósito. Describe las entradas y salidas que importen para ejecutarlo o mantenerlo, incluidos archivos, variables de entorno y efectos sobre el estado.
- En Python, documenta cada función, método y clase según PEP 257. Una línea basta para contratos simples. Explica los argumentos, el retorno, los efectos y los errores que ayuden a utilizar correctamente un contrato menos evidente. En Shell, documenta el contrato de las funciones justo encima de su definición.
- Usa comentarios para explicar decisiones, invariantes o dependencias que el código no permita deducir con facilidad. Actualiza el README o la documentación de uso en el mismo cambio si varían los comandos o el comportamiento.
- El implementador y el revisor ejecutan `make comprobar-docs` al entregar cambios de código. El revisor contrasta los contratos escritos con el comportamiento. [Criterio y reparto](docs/colaboracion.md#documentación-en-cada-cambio).
