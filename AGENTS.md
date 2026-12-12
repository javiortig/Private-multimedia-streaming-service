# Multimedia privado

El propietario y el agente integrador comparten la coordinación. El propietario marca prioridades, acceso, gastos y apertura del piloto. El integrador propone alternativas, explica los encargos y ejecuta las decisiones técnicas acordadas. Antes de empezar, lee [el plan y sus decisiones](docs/plan.md), [el método](docs/colaboracion.md) y [el contrato del producto](docs/arquitectura.md).

- Al abrir un hito, presenta al propietario el objetivo, el encargo para cada agente y cómo se verificará. La autorización del hito cubre ajustes rutinarios dentro de ese alcance. Si aparece una decisión material de experiencia, mantenimiento, presupuesto o acceso, expón opciones y recomendación. Deja en curso el trabajo independiente.
- Para tareas paralelizables, el integrador puede delegar exploración, implementación o revisión. Cada autor usa su rama y su worktree. Si levanta servicios, usa un nombre de proyecto Compose, puertos y volúmenes distintos. El integrador combina los cambios y prueba el recorrido en la rama común.
- Guarda sólo datos de ensayo en Git. Las credenciales locales están en `.local/`. Sirve el laboratorio en loopback. La exposición remota, las fuentes para descargas de terceros y los borrados de biblioteca son decisiones del propietario.
- Define el resultado observable antes de programar. Comprueba el recorrido con credenciales de invitado. Indica qué parte se probó en servicios reales, qué parte con dobles de prueba y qué parte queda pendiente.
- El [README](README.md) contiene los comandos de uso. Una skill de proyecto se incorpora en `.agents/skills/` cuando un procedimiento repetido tenga entradas, pasos y una prueba de éxito estables.

## Modelo y entrega entre agentes

El orquestador y todos los delegados usan `gpt-6.2-sol` con `xhigh`. Aplica ambos valores cuando delegues con un selector explícito. Los perfiles de implementación y revisión están en `.codex/agents/`. Si el cliente establece otro modelo o agota su cuota, registra la incidencia y conserva el encargo para ese modelo. Comprueba los ajustes al abrir un hito mediante `make modelo` y el selector de la sesión.

El integrador mantiene [el tablero](docs/plan.md). Al delegar, anota el encargo enviado, quién depende de él y los criterios de aceptación. Al recibir el trabajo, registra el resultado, la prueba reproducible, las limitaciones y quién debe actuar después. Para una decisión material, escribe una justificación breve que el propietario pueda contrastar. Omite credenciales, contenidos personales y deliberaciones internas de los modelos.
