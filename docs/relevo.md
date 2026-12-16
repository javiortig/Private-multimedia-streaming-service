# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Claude Code o ejecuta `make orquestar` desde ella. Usa Claude Opus 5.5 con esfuerzo `xhigh` para el orquestador, el implementador y el revisor, y el perfil `lector` en Sonnet 5.5 para lecturas ligeras. `make modelo` comprueba la política, los perfiles y el modelo que resuelve el proyecto. Contrasta también el modelo y el esfuerzo del chat con `/status` o con los datos de la sesión. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

## Estado al cierre

**H6 aceptado el 16 de diciembre de 2026.** Firefox completó la adquisición multifuente desde gestores vacíos con dos invitados. Jellyfin reprodujo *Sintel* y *Pioneer One*. Sonarr recuperó la captura de E1 tras reiniciar, conservó la ventana de T1 y terminó los seis episodios. La ficha de *Sintel* pasó de espera de edición a disponible conservando la solicitud. El 15 de diciembre, Moonfin nativo en el Android de Javier reprodujo *Sintel* y *Pioneer One* y pidió una obra con ficha, que Seerr autoaprobó y quedó esperando edición. Desde el navegador del móvil, un título sin ficha quedó en espera de identificación, visible solo para su invitada. Una revisión independiente lo contrastó con el servidor y recomendó aceptar. El código verificado está en `c276e62` y `93c2d63`, y la coordinación pasó a Claude Code en `174f747`. El cierre documental está en el commit siguiente. `main` va por delante de `origin/main` y no se ha publicado. Las evidencias están en `.local/h6/revision/evidencia.json` para la aceptación real, `.local/h6/revision/android.md` para Android, `.local/h6/sintetica-final/evidencia.json` para la repetición sintética, `.local/h6/revision/prowlarr.json` para Torznab y `.local/h6/auditoria-fuentes.json` para las tres colecciones. Queda como mejora menor que el portal conserve los valores tras un error y avise de duplicados. [Resultado y comandos](h6.md).

**Servicios activos al cierre.** La instancia `multimedia-h6-revision` sigue activa, con el portal en la unidad de usuario `multimedia-h6-revision-portal.service`. El servicio privado de H5 mantiene activos Jellyfin y Seerr en `multimedia-h3-h5-pioneer` y `multimedia-h4-h5-sintel`, y Tailscale y Caddy en `multimedia-h5-remoto`. Sonarr, Radarr, las descargas y el coordinador de H5 están detenidos. Siguen encendidas más de diez instancias de laboratorio de H3, H4 y H6. Javier decide cuáles se detienen. Quedaban 784 GB libres.

**H5 cerrado el 15 de diciembre de 2026 con el ensayo privado validado por decisión de Javier.** Se restauraron una invitada, su petición de T1, 65 segundos de progreso y las reservas SQLite. El coordinador emitió cero órdenes nuevas tras reiniciar. *Sintel* y los cuatro primeros episodios de *Pioneer One* se adquirieron e importaron en la misma instancia. Por HTTPS en Tailscale, Moonfin para Android guardó *Sintel* en 87,743 segundos y Firefox en el ordenador reanudó en 87,74. La retirada del permiso de red impidió el acceso del ordenador y la revocación de Ana invalidó su token previo. La referencia de las pruebas remotas es `d6d7125`. La instalación y el coordinador quedan activos con acceso privado para los dos dispositivos de Javier. [Pruebas y cierre de H5](plan.md#ejecución-de-h5).

**H3 y H4 siguen aceptados en el laboratorio con fuentes sintéticas.** H3 quedó acreditado en `b640955` desde una instancia nueva. E1 arrancó después de la autoaprobación de T1. Ana activó E3 al 10 % y un proceso nuevo confirmó la captura sin duplicarla. La ventana conjunta con Luis añadió E6 y dejó fuera T2. H4 acreditó petición autoaprobada, descarga e importación de película. Consulta el [resultado de H3](precarga.md#aceptación-con-servicios-reales) y el [resultado de H4](adquisicion.md#aceptación-de-la-autoaprobación).

La evidencia privada de primera ejecución de H3 está en `.local/h3/validacion/evidencia.json`. La prueba de autoaprobación de H4 está en `.local/h4/autoaprobacion/evidencia.json`. Los informes de `aceptacion` conservan la repetición de H3 y la petición previa de H4 que se aprobó manualmente. En otra máquina, usa los resúmenes versionados y repite la aceptación en instancias de ensayo nuevas.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Objetivo de H7, punto de partida y decisiones pendientes | [Propuesta de H7](plan.md#h7--adquisición-en-el-servicio-privado), [pruebas de H5](plan.md#ejecución-de-h5), `h5/remoto.py`, `h5/Caddyfile` y `h5/restauracion.py` |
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
- Javier eligió H7, adquisición en su servicio privado, el 15 de diciembre de 2026. El 16 de diciembre decidió que una fuente configurada queda aprobada automáticamente sin necesidad de revisarse, puesto que se revisa previamente a mano, sin verificación de licencia por archivo ni aprobación por edición, y pidió una VPN para las descargas y protección contra malware. Esta VPN además debe quedar bien configurada con Torrent. Javier aporta las fuentes La lista de fuentes, con una VPN gratuita pero eficaz para proteger la identidad del servidor, la ruta de acceso al portal y la sustitución del servicio vivo son decisiones suyas.
- La vía sin ficha es el portal en el navegador. Moonfin nativo sigue usando Seerr para las fichas y Jellyfin para la reproducción, sin versión propia. Quedó acreditado en Android.
- Ningún agente debe llegar a compactar su contexto. Cada encargo pide detenerse y entregar un relevo si el contexto se llena, y el chat de coordinación cierra con relevo antes de que ocurra.
- Usa un solo chat de coordinación por hito. Javier abre el chat del siguiente hito con el prompt que entrega el integrador al cierre.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.

## Primer encargo técnico pendiente

Al abrir H7, presenta a Javier el objetivo, el reparto y la prueba, y pídele las decisiones de la [propuesta del tablero](plan.md#h7--adquisición-en-el-servicio-privado). Este encargo puede empezar en cuanto Javier autorice el hito, con fuentes de laboratorio y sin credenciales del proveedor de VPN. Sus fuentes y su proveedor se incorporan cuando los facilite.

**Para el implementador.** Objetivo: una instalación unificada del servicio privado, montada en una instancia de ensayo restaurada desde H5, con su propio proyecto Compose, puertos de loopback y volúmenes. No se tocan `multimedia-h3-h5-pioneer`, `multimedia-h4-h5-sintel` ni `multimedia-h5-remoto`. Alcance editable: `h6/`, `h5/`, los archivos Compose, `scripts/`, `Makefile`, README y la documentación de H6 o un documento nuevo de H7. La instancia reúne Jellyfin, Seerr, Radarr, Sonarr, Prowlarr, el cliente de descargas, un único coordinador y el portal.

- **Búsqueda en todas las fuentes.** Prowlarr sincroniza sus indexadores con Radarr y Sonarr, y las fuentes de descarga directa por HTTPS se consultan mediante un adaptador. Una petición con ficha se busca en todas las fuentes y se descarga la mejor coincidencia según un perfil configurable de calidad, idioma y tamaño máximo. Las series siguen pasando por el coordinador. Una fuente configurada no requiere aprobación por edición. Para el ensayo bastan la fuente de laboratorio y las ediciones verificadas en H6.
- **VPN.** El cliente de descargas solo tiene red a través de un contenedor WireGuard, con corte automático y DNS por el túnel. Mientras no haya proveedor, se prueba con un servidor WireGuard de laboratorio.
- **Cuarentena.** Exclusión de extensiones peligrosas en el cliente de descargas, comprobación del tipo real de cada archivo con `ffprobe` o equivalente, análisis con ClamAV y rechazo registrado antes de importar.
- **Servicio.** El portal y el coordinador de H6 funcionan con esa instancia y con un host configurable sin salir de loopback. La restauración incluye Radarr. La ruta del portal se prepara en una configuración de Caddy de ensayo limitada a los mismos clientes que Jellyfin. El arranque tras un reinicio, el estado y la parada quedan documentados.

Entrega: rama propia, comandos reproducibles, `make comprobar-docs` y qué parte se probó con servicios reales.

**Aceptación para el revisor.** En la instancia de ensayo:

1. Siguen Ana y Luis, la petición de T1 de Ana, el progreso de *Sintel* y las reservas del coordinador.
2. Una petición nueva de película presente en una fuente configurada se autoaprueba, se busca en todas las fuentes, se descarga, pasa la cuarentena, se importa y se reproduce en Moonfin sin intervención. Otra que no está en ninguna fuente queda en «Espera una edición» y avanza sola cuando una fuente la ofrece.
3. Un título sin ficha queda en «Espera identificación», visible solo para su invitado.
4. Un reinicio con una adquisición en curso conserva una sola adquisición y un solo coordinador activo.
5. El cliente de descargas solo sale por el túnel. Con el túnel caído no hay conexiones ni consultas DNS por la red del equipo, y los pares ven la dirección de salida del túnel.
6. Un archivo de prueba EICAR, un ejecutable renombrado como vídeo y un comprimido con contraseña se rechazan con su motivo y no llegan a la biblioteca.
7. El portal solo responde a los clientes autorizados, el resto recibe 403, y `/web` y `/swagger` siguen en 404.

Se registra qué fue real y qué se simuló. Sustituir el servicio vivo, contratar la VPN y tocar Tailscale quedan para después, con autorización de Javier.

## Prompt para el siguiente chat

```text
Abre H7, Adquisición en el servicio privado, en /home/javier/proyectos/multimedia-privado. Javier es el propietario y eligió este hito al cerrar H6 el 16 de diciembre de 2026. Usa Claude Opus 5.5 con esfuerzo xhigh, comprueba con /status o con los datos de la sesión que tu chat corre así y ejecuta make modelo. Lee AGENTS.md, docs/relevo.md, docs/colaboracion.md, el apartado H7 y el cierre de H6 en docs/plan.md, docs/h6.md y docs/arquitectura.md, y contrasta su estado con Git.

H6 está aceptado. Firefox y Moonfin nativo en Android acreditaron, con dos invitados, la petición, la adquisición por HTTPS y por BitTorrent, la importación, la reproducción, la espera de edición y la espera de identificación. La evidencia privada está en .local/h6/revision/. El objetivo de H7 es que, desde los dos dispositivos autorizados y por HTTPS en Tailscale, cada petición de un invitado se busque en todas las fuentes configuradas y, si alguna la tiene, se descargue, se importe y se pueda ver en Moonfin sin intervención de Javier. Los títulos sin ficha se registran en el portal, donde los invitados consultan el motivo de espera. Hay que conservar las cuentas, las peticiones y los progresos de H5.

Javier decidió el 16 de diciembre que una fuente configurada queda aprobada, sin verificación de licencia por archivo, y pidió una VPN para las descargas y protección contra malware. Él aporta la lista de fuentes que no requieren verificación puesto que ya han sido previamente verificadas manualmente

Presenta a Javier el objetivo, el reparto y la prueba del hito, y pídele las decisiones del tablero: la lista de fuentes, el proveedor de VPN compatible con WireGuard, sus preferencias de calidad e idioma, el tamaño máximo por descarga, cómo se llega al portal (la recomendación es una ruta del mismo Caddy limitada a sus dos dispositivos) y qué instancias de laboratorio antiguas se detienen. Con su autorización, delega al implementador el primer encargo de docs/relevo.md: búsqueda automática en todas las fuentes, VPN con corte automático y cuarentena con análisis antivirus, en una instancia de ensayo restaurada desde H5 y sin tocar multimedia-h3-h5-pioneer, multimedia-h4-h5-sintel ni multimedia-h5-remoto. Después encarga la revisión con los criterios del relevo y anota en el tablero los encargos y sus resultados.

Delega las lecturas amplias al perfil lector, y la implementación y la revisión a sus perfiles. Ningún agente debe llegar a compactar su contexto: cada encargo indica que el agente se detenga y entregue un relevo si su contexto se llena, y este chat cierra con relevo antes de que ocurra. Mantén las credenciales, los identificadores privados y las trazas en .local/. Sustituir el servicio vivo, contratar la VPN, tocar Tailscale, abrir el acceso o borrar biblioteca requiere la autorización de Javier. Publica en GitHub solo si Javier lo encarga. Al cerrar H7, actualiza docs/plan.md y docs/relevo.md, ejecuta make relevo, guarda el cierre en Git local y entrega el prompt completo del siguiente hito.
```
