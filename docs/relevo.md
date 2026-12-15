# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Claude Code o ejecuta `make orquestar` desde ella. Usa Claude Opus 5.5 con esfuerzo `xhigh` para el orquestador, el implementador y el revisor, y el perfil `lector` en Sonnet 5.5 para lecturas ligeras. `make modelo` comprueba la política, los perfiles y el modelo que resuelve el proyecto. Contrasta también el modelo y el esfuerzo del chat con `/status` o con los datos de la sesión. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

## Estado al cierre

**H6 en aceptación.** Firefox completó la adquisición multifuente desde gestores vacíos con dos invitados. Jellyfin reprodujo *Sintel* y *Pioneer One*. Sonarr recuperó la captura de E1 tras reiniciar, conservó la ventana de T1 y terminó los seis episodios. La ficha de *Sintel* pasó de espera de edición a disponible conservando la solicitud. El portal dejó la obra sin ficha en espera de identificación, visible solo para su invitada. La prueba nativa de Android sigue pendiente. Los cambios verificados están en los commits `c276e62` y `93c2d63`. Las evidencias están en `.local/h6/revision/evidencia.json` para la aceptación real, `.local/h6/sintetica-final/evidencia.json` para la repetición sintética, `.local/h6/revision/prowlarr.json` para Torznab y `.local/h6/auditoria-fuentes.json` para las tres colecciones. [Resultado y comandos](h6.md).

**H5 cerrado el 15 de diciembre de 2026 con el ensayo privado validado por decisión de Javier.** Se restauraron una invitada, su petición de T1, 65 segundos de progreso y las reservas SQLite. El coordinador emitió cero órdenes nuevas tras reiniciar. *Sintel* y los cuatro primeros episodios de *Pioneer One* se adquirieron e importaron en la misma instancia. Por HTTPS en Tailscale, Moonfin para Android guardó *Sintel* en 87,743 segundos y Firefox en el ordenador reanudó en 87,74. La retirada del permiso de red impidió el acceso del ordenador y la revocación de Ana invalidó su token previo. La referencia de las pruebas remotas es `d6d7125`. La instalación y el coordinador quedan activos con acceso privado para los dos dispositivos de Javier. [Pruebas y cierre de H5](plan.md#ejecución-de-h5).

**H3 y H4 siguen aceptados en el laboratorio con fuentes sintéticas.** H3 quedó acreditado en `b640955` desde una instancia nueva. E1 arrancó después de la autoaprobación de T1. Ana activó E3 al 10 % y un proceso nuevo confirmó la captura sin duplicarla. La ventana conjunta con Luis añadió E6 y dejó fuera T2. H4 acreditó petición autoaprobada, descarga e importación de película. Consulta el [resultado de H3](precarga.md#aceptación-con-servicios-reales) y el [resultado de H4](adquisicion.md#aceptación-de-la-autoaprobación).

La evidencia privada de primera ejecución de H3 está en `.local/h3/validacion/evidencia.json`. La prueba de autoaprobación de H4 está en `.local/h4/autoaprobacion/evidencia.json`. Los informes de `aceptacion` conservan la repetición de H3 y la petición previa de H4 que se aprobó manualmente. En otra máquina, usa los resúmenes versionados y repite la aceptación en instancias de ensayo nuevas.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Diseño de H6, criterios, fuentes y resultados | [Adquisición de contenido](plan.md#h6--adquisición-de-contenido) y [laboratorio H6](h6.md) |
| Trabajo del implementador, del revisor y del integrador | [Guía de colaboración](colaboracion.md) y el historial de Git |
| Regla de tres episodios, evidencia y límites de Sonarr | [Precarga](precarga.md), `make probar-h3` y `make probar-coordinador` |
| Prueba de adquisición y autoaprobación de película | [Adquisición](adquisicion.md) y `.local/h4/autoaprobacion/evidencia.json` |
| Cierre del piloto privado y evidencia de restauración y acceso | [Pruebas de H5](plan.md#ejecución-de-h5) |
| Comprobaciones de documentación | `make comprobar-docs` y [criterio de revisión](colaboracion.md#documentación-en-cada-cambio) |

El laboratorio básico usa Moonfin en 18096 y Seerr en 15055. La instancia H3 habitual usa Moonfin en 18596, Seerr en 18555 y Sonarr en 18589. H4 usa Moonfin en 18496, Seerr en 18455 y Radarr en 18478. Consulta su estado con `make estado`, `make estado-h3` y `make estado-h4`. Cada instancia guarda sus credenciales por separado dentro de `.local/`. El remoto de GitHub es público. Publica cuando Javier lo encargue y mantén fuera de Git las credenciales y trazas locales.

## Decisiones que conserva el siguiente chat

- Los invitados buscan, piden y reproducen en Moonfin. Seerr aprueba automáticamente las nuevas solicitudes de películas y temporadas para las cuentas privadas. Jellyfin sirve la biblioteca.
- Para series, el coordinador autorizado tiene una ventana de tres posiciones, umbral inclusivo del 10 %, unión de espectadores y exclusión de episodios disponibles, en cola, sin emitir o de temporadas sin aprobar. La simulación y el ensayo de adquisición de película son recorridos distintos.
- En H3 el coordinador es la única vía automática de captura. Seerr conserva la autoaprobación y Sonarr mantiene la cola y la importación. La prueba usa una serie y una fuente sintética. Para el piloto hay que ampliar el catálogo, configurar la fuente que elija Javier y decidir cómo supervisar el proceso.
- Javier eligió ordenador y móvil, pidió una sola arquitectura de acceso para piloto y versión final y cerró H5 con el ensayo privado de Tailscale y Caddy para HTTPS validado. La apertura a otros invitados requiere su autorización.
- Javier autorizó estudiar y ensayar fuentes gratuitas y pidió priorizar las de catálogo amplio. El ensayo acreditó *Sintel* de Blender Foundation y E1–E4 de *Pioneer One* desde Internet Archive. Las condiciones y las demás candidatas están en el [tablero](plan.md#fuentes-gratuitas-para-h5).
- Usa un solo chat de coordinación por hito. Javier abre el chat del siguiente hito con el prompt que entrega el integrador al cierre.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.

## Primer encargo técnico pendiente

Javier ha pedido que otro agente retome la coordinación. El encargo pendiente es acreditar el recorrido de Moonfin nativo en su Android. La instancia de revisión está en 19996 para Moonfin y 19980 para el portal. Ambos escuchan en loopback. El [procedimiento](h6.md#moonfin-para-android) explica cómo redirigirlos por USB, qué debe probar Javier y cómo guardar la evidencia. Al preparar el relevo, los dos servicios respondían y ADB todavía no detectaba el móvil. Si los servicios se detienen, usa las [instrucciones de recuperación](h6.md#recuperar-la-instancia-de-revisión-de-javier).

## Prompt para el siguiente chat

```text
Retoma la coordinación de H6, Adquisición de contenido, en /home/javier/proyectos/multimedia-privado. Javier es el propietario. Usa Claude Opus 5.5 con esfuerzo xhigh, comprueba con /status o con los datos de la sesión que tu chat corre así y ejecuta make modelo. Lee AGENTS.md, docs/relevo.md, el apartado H6 de docs/plan.md, docs/h6.md y docs/arquitectura.md.

Contrasta Git y la evidencia de .local/h6/revision/evidencia.json. La aceptación en Firefox ya pasó desde gestores vacíos y con dos invitados. Sintel se importó por HTTPS con Radarr, y los seis episodios de T1 de Pioneer One por BitTorrent con Sonarr. Seerr autoaprobó las peticiones. El reinicio recuperó una sola adquisición, los seis episodios conservaron enlaces duros y se comprobó la ventana de tres al 10 %. El portal conservó una petición sin ficha y la solicitud inicial de Sintel avanzó cuando se añadió su edición. La repetición sintética y Prowlarr también tienen evidencia local. Usa esas pruebas como punto de partida y repite únicamente lo que haga falta para resolver una incidencia.

El siguiente paso es la prueba de Android con Javier. En este equipo consulta la instancia real con sh .local/h6/ensayo-real.sh estado-h6. Moonfin escucha en 127.0.0.1:19996 y el portal en 127.0.0.1:19980. Si el portal no responde, sigue la recuperación de docs/h6.md. Javier hará el recorrido en su móvil. Cuando lo conecte y autorice la depuración por USB, usa ADB para redirigir los dos puertos. Acredita con una cuenta de ensayo una petición nueva con ficha y su estado en Moonfin nativo, y la reproducción de Sintel y Pioneer One. Con la misma cuenta, consulta el estado de adquisición en el portal y registra en el navegador del móvil un título sin ficha que quede en «Espera identificación». Confirma la petición de Android en Seerr, guarda la evidencia privada en .local/h6/revision/android.md y retira las redirecciones USB al terminar.

Conserva el acceso H5 limitado a los dos dispositivos autorizados. La recomendación entregada a Javier es incorporar primero ediciones verificadas de Feature Films vía HTTPS y reservar Prowlarr para fuentes Torznab compatibles. Javier decide qué fuentes habilitar en su servicio. Mantén las credenciales, los identificadores privados y las trazas en .local/. Cuando la prueba de Android esté acreditada, actualiza docs/plan.md y docs/relevo.md, guarda el cierre en Git local, ejecuta make relevo y entrega a Javier el prompt completo del siguiente hito acordado. Si falta el móvil o la evidencia, registra qué queda pendiente y conserva H6 en aceptación. Publica en GitHub solo si Javier lo encarga.
```
