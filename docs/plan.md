# Tablero del proyecto

**Propietario:** Javier. **Coordinación:** Javier y el agente integrador. **Entorno:** laboratorio local. El propietario puede reordenar un encargo en el chat principal. El integrador actualiza este archivo al abrir un hito, recibir una entrega o elevar una decisión.

| Hito | Responsable técnico | Estado | Evidencia y siguiente entrega |
| --- | --- | --- | --- |
| H0 · Organización | Integrador y auditoría | Verificado | Repositorio de confianza por decisión de Javier. Orquestador y delegados en Sol con esfuerzo muy alto. `make modelo` y revisión con traza. |
| H1 · Acceso y reproducción | Implementación y aceptación | Probado en el laboratorio | Dos invitados, carátula y sinopsis, audio y subtítulo, lectura de MP4, reanudación entre clientes y progreso individual. Firefox reprodujo el vídeo y el subtítulo en español. `make probar`. |
| H2 · Peticiones en Moonfin | Integración de solicitudes | Aceptado en Firefox y Seerr locales | Una petición nueva de película se autoaprueba desde Moonfin. El ensayo conserva las anteriores. Una petición nueva de serie se autoaprueba para la temporada elegida. `make peticion-web` y `make peticion-serie`. |
| H3 · Ventana de tres episodios | Solicitudes, coordinación, Sonarr e integrador | Aceptado en laboratorio | Seerr autoaprobó T1. Sonarr importó E1, E3 y E6, conservó E5 en cola y el reinicio reconcilió E3 sin duplicar la orden. `make probar-h3`. [Resultados y límites](precarga.md#aceptación-con-servicios-reales). |
| H4 · Adquisición e importación | Fuente, descargas, solicitudes e integrador | Aceptado en laboratorio | La petición nueva de Ana se autoaprobó y terminó disponible. qBittorrent transfirió 20.106.313 bytes. Radarr importó con enlace duro y Jellyfin sirvió el vídeo con las pistas seleccionables. [Prueba y evidencia](adquisicion.md#aceptación-de-la-autoaprobación). |
| H5 · Piloto remoto | Integrador y Javier, tras H1–H4 | En preparación. Piloto pendiente | Decisiones elevadas a Javier. Se propone restaurar una instancia sintética y verificarla de forma independiente. [Preparación de H5](#preparación-de-h5--14-de-diciembre-de-2026). |

## Preparación de H5 · 14 de diciembre de 2026

El objetivo es que un invitado pueda buscar, pedir, reproducir y reanudar en Moonfin desde los dispositivos elegidos. El ensayo de restauración usa el laboratorio sintético de H3 y puede avanzar mientras Javier decide el alcance del piloto.

### Decisiones de Javier

| Decisión pendiente | Recomendación | Alternativa y consecuencia |
| --- | --- | --- |
| Dispositivos | Moonfin web en ordenador y móvil. Probar inicio de sesión, petición, pistas y reanudación entre ambos. | Incorporar una TV si es imprescindible. Javier indica modelo y sistema para comprobar que el cliente permite pedir y reproducir y que admite la vía remota elegida. |
| Vía de acceso | VPN privada con HTTPS para las identidades invitadas, por ejemplo Tailscale Serve. Evita publicar el servicio en Internet y requiere que los clientes elegidos puedan entrar en la red privada. | Mantener el ensayo local o evaluar una URL pública con Caddy y HTTPS. La URL pública evita instalar VPN en el cliente y exige confirmar DNS, conectividad entrante y el alcance de las rutas expuestas. [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) · [HTTPS de Caddy](https://caddyserver.com/docs/automatic-https). |
| Primera fuente | Catálogo pequeño bajo control de Javier, con una película y una serie propias o con permiso de distribución documentado. Javier identifica la fuente, los títulos o el alcance y quién puede acceder. | Usar otra fuente con permiso documentado para el catálogo seleccionado, o mantener los medios sintéticos. El permiso de la fuente y el visto bueno para habilitarla se registran antes de configurarla. |

La elección de la vía remota orienta la preparación. Javier autoriza la apertura tras las pruebas. También decide si los invitados pueden ver quién pidió un título cuando el catálogo compartido muestra la autoría.

### Encargos propuestos

**Implementador.** Entrega un procedimiento ejecutable de copia y restauración en su rama y worktree, con comandos de uso y evidencia privada en `.local/h5/`. Usa dos proyectos Compose nuevos, origen y destino, con volúmenes, carpetas de estado y puertos de loopback distintos de los tres laboratorios activos. Prepara el origen con la fuente sintética de H3 y mide una cuenta de invitado, una petición de temporada autoaprobada, una posición de reproducción persistida y una reserva del coordinador vinculada a Sonarr. Obtén una copia coherente con los escritores detenidos en el origen de ensayo. Incluye la configuración y las bases de Jellyfin y Seerr, el medio de prueba, el estado SQLite del coordinador y la configuración, historial y estado de cola del gestor y del cliente que correspondan a la reserva. Conserva rutas internas e identidades. Valida el inventario y los checksums y arranca el destino con sus propios montajes y dependencias locales. El destino debe arrancar desde volúmenes vacíos a partir de la copia. Guarda archivos de estado y credenciales fuera de Git. Ejecuta `make comprobar-docs` y entrega comandos, referencia Git, duración y resultado.

**Revisor.** Usa la revisión entregada y un destino vacío propio. Desde una sesión nueva de Moonfin, inicia sesión con la cuenta recuperada y comprueba su identidad y permisos de invitado. Compara en Seerr el ID, autor, temporada y estado de la petición con los valores anteriores a la copia. Comprueba en Jellyfin el mismo medio y la posición persistida antes de iniciar la reproducción, y reanuda en Moonfin. Ejecuta `PRAGMA integrity_check` sobre el SQLite restaurado y compara las filas de progreso y de reserva, con sus episodios y estado. Arranca un proceso nuevo del coordinador, repite el evento de reproducción y comprueba que las órdenes nuevas son cero y que Sonarr conserva una sola captura por episodio probado. Verifica los proyectos, puertos y montajes para acreditar el aislamiento y revisa que una copia incompleta se rechaza antes de arrancar. Entrega comandos, valores antes y después, resultado de cada criterio y limitaciones. El integrador repetirá el recorrido en la rama común tras la revisión.

### Comprobaciones y condiciones de apertura

| Comprobación realizada | Resultado |
| --- | --- |
| Git y `make estado` | `main` partió de `7909bf0`, limpia y tres commits por delante de `origin/main`. Jellyfin y Seerr del laboratorio básico estaban saludables en loopback. |
| `make estado-h3` | Jellyfin y Seerr saludables, Sonarr y los dos clientes qBittorrent activos y fuente sintética saludable. Informe de aceptación en una instancia nueva en la revisión `b640955`. [Resultados de H3](precarga.md#aceptación-con-servicios-reales). |
| `make estado-h4` | Jellyfin y Seerr saludables. En la instancia habitual estaban detenidos Radarr, ambos qBittorrent y la fuente sintética, que figuraba con salida 255. La evidencia de autoaprobación proviene de la instancia `autoaprobacion`. [Resultados de H4](adquisicion.md#aceptación-de-la-autoaprobación). |
| Salud de los servicios | HTTP 200 para Jellyfin y Seerr en cada uno de los tres laboratorios. |
| `make modelo` y metadatos de la sesión | GPT-6.2 Sol, `xhigh`, en el chat y en la configuración efectiva del proyecto, el lanzador y los agentes delegados. |
| `make comprobar-docs` y `make probar-coordinador` | Documentación básica válida en 36 archivos. Los 10 casos automatizados del coordinador pasaron con bases temporales y entradas de ensayo. |
| `make relevo` | Recuperó el prompt completo para continuar H5. |

Para abrir el piloto falta acreditar la restauración y revocación. En el ensayo de revocación, una cuenta deshabilitada y sus sesiones previas deben perder acceso a reproducción y peticiones. Otro invitado debe seguir funcionando, y se verifica también la retirada del permiso de red si se usa VPN. Tras la autorización de la fuente, falta probar desde Moonfin una película y una serie, con autoaprobación, cola, disponibilidad, pistas y reserva de disco. Falta verificar HTTPS y el recorrido de invitado desde una red externa con los dispositivos elegidos, y comprobar que las interfaces de administración quedan restringidas. Hay que acordar quién supervisa el coordinador y qué se hace si falla. La prueba externa requiere autorización para habilitar la vía de ensayo. Javier decide la apertura a invitados con esos resultados.

## Encargos y entregas del 12 de diciembre de 2026

| De → a | Encargo y criterio de aceptación | Devolución al integrador |
| --- | --- | --- |
| Javier → integrador | Mantener un orquestador híbrido y usar GPT 6.2 Sol con razonamiento muy alto. Confiar exclusivamente en la carpeta de este proyecto. | Configuración nativa verificada en esta carpeta y valores declarados en los dos roles. Se conservó la configuración general del modelo de Javier. |
| Integrador → auditoría | Revisar modelo efectivo del chat, los subagentes, la herencia y las capas de confianza. | El chat de preparación se inició en Astra/xhigh. Auditoría, integración de solicitudes y aceptación local ejecutaron turnos de Sol/xhigh. El proyecto nuevo abre Sol/xhigh. |
| Integrador → integración de solicitudes | Vincular identidades en Moonbase y Seerr. Pedir una película de ensayo dos veces y verificar permisos y persistencia. | Seerr guardó una solicitud pendiente de Ana para «A Trip to the Moon» y la reutilizó. La ficha de catálogo puede incluir quién solicitó un título. |
| Integrador → aceptación local | Comprobar el acceso por navegador y reproducir la prueba de Episeerr desde un contexto independiente. | Se confirmó que la prueba separa las llamadas a Sonarr de una descarga real. Se corrigió el catálogo de ensayo para que el episodio que Ana ya estaba viendo tuviera archivo. |
| Integrador → orquestador del proyecto | Revisar el reparto de autoridad y proponer un encargo para el revisor de precarga. | La revisión de solo lectura confirmó el control del propietario sobre acceso, experiencia y presupuesto. El encargo de revisión exige identificar qué episodios se seleccionan, cuándo y con qué evidencia. La primera traza registró 17 eventos y cinco ejecuciones de comandos terminadas, con código final 0. Se conserva en `.local/trazas/`. |

## Encargos del 13 de diciembre de 2026

| De → a | Encargo | Prueba acordada |
| --- | --- | --- |
| Integrador → agente de peticiones | Terminar el recorrido de Luis en Firefox con el título homónimo de 1917. | Enviar desde Moonfin, comprobar autor y estado en Seerr y retirar solo la solicitud temporal. La petición previa de Ana debe conservarse. |
| Integrador → revisor de precarga | Comparar el coste de adaptar Episeerr con el de mantener un coordinador local. | Contrastar cola compartida, temporada aprobada, reinicios y paquetes multiepisodio con el código de las versiones examinadas. |
| Javier → orquestador → autor del coordinador | Validar un coordinador local en simulación con estado SQLite. | [Contrato de la simulación](precarga.md). Dos espectadores, reinicio, exclusión de paquetes y órdenes ambiguas; el revisor comprueba el resultado desde la CLI. |
| Integrador → orquestador técnico Sol | Coordinar las entregas y revisar la aceptación antes de cerrar. | Revisar el ensayo del navegador y distinguir los resultados reales de los simulados. Elevar la decisión sobre mantenimiento a Javier. |

**Entregas verificadas.** En el navegador, Luis pidió la película de 1917 y Seerr devolvió HTTP 201. El ensayo leyó el registro por su ID y verificó al finalizar que el inventario coincidía con el inicial. La prueba mantiene el tamaño de ventana fijo porque la lupa de esta versión de Moonfin carece de nombre accesible. En el simulador, el autor entregó el módulo en los commits `60d7a62` y `afa9161`. El orquestador comprobó el paquete compartido y la reconciliación parcial de una orden ambigua. El integrador repitió los ocho casos en la rama común.

**Recuperación tras el arranque del equipo.** El 13 de diciembre los servicios locales seguían detenidos tras reiniciar el equipo. Docker Compose aplica ahora `unless-stopped` a Jellyfin y Seerr. El generador de medios solo se ejecuta al preparar el laboratorio. Tras recrear los contenedores, ambos quedaron saludables con sus puertos en loopback. El vídeo se reprodujo en Firefox y la nueva petición temporal se retiró conservando las dos peticiones que ya había en Seerr.

## Cierre de H4 y relevo

- **Fuente.** El implementador generó un MKV propio y un torrent privado. El tracker y ambos qBittorrent se ejecutan sin puertos publicados y dentro de la red interna. El integrador amplió el vídeo a 30 segundos tras comprobar el filtro de muestras de Radarr.
- **Adquisición.** El implementador configuró Radarr y reunió evidencia de transferencia, importación, reserva de disco y enlace duro. La prueba integrada obtuvo 20.106.313 bytes en ambos extremos y dos enlaces al mismo inodo.
- **Solicitud y biblioteca.** El implementador conectó la petición de Ana por Moonbase, verificó la aprobación de Seerr y comprobó el resultado con una identidad de invitado. La prueba obtuvo la carátula, la sinopsis, la selección de los dos audios, el subtítulo en español y la disponibilidad en Seerr.
- **Orquestación.** El [relevo del orquestador](relevo.md) conserva el estado operativo. El piloto remoto sigue siendo una decisión de Javier.

## Cierre de H3

- **Solicitud.** La prueba de Firefox creó una única petición de T1 autoaprobada para Ana. La repetición conservó el registro.
- **Coordinación.** El integrador comprobó el umbral del 10 %, dos invitados, el segundo dispositivo de Ana y el arranque en E1. Tras perder de forma controlada una respuesta, otro proceso encontró E3 en Sonarr y evitó repetir el POST.
- **Gestor.** Sonarr y qBittorrent reales conservaron E5 en cola e importaron E1, E3 y E6 desde la fuente sintética. El [informe de precarga](precarga.md#aceptación-con-servicios-reales) indica las pruebas de servicios y las automatizadas.

**Cambio de política pedido por Javier.** Los invitados dados de alta pueden pedir películas y series con autoaprobación. El implementador actualizó los permisos y la aceptación en Firefox. La segunda implementación retiró la aprobación manual del flujo H4. El integrador verificó una petición nueva de película en Firefox, una sola temporada por API y la entrega completa al gestor en una instancia H4 nueva. Las solicitudes anteriores conservaron su estado.

## Incidencias del laboratorio

En una prueba de accesibilidad, el formulario de Moonfin mostró la clave de ensayo de Luis en la salida de depuración. Se rotó la clave, se revocaron las sesiones afectadas y se verificó que el token y la clave anteriores devolvían HTTP 401. El nuevo inicio de sesión y la vinculación a Seerr funcionaron con la misma identidad. Las comprobaciones de navegador leen controles concretos y evitan volcar formularios de acceso.

## Decisiones reproducibles

**Documentación en cada entrega.** Javier pidió documentar módulos, scripts y funciones. El integrador dividió el inventario entre servicios, pruebas y herramientas. El implementador actualiza la documentación al cambiar el código. El revisor ejecuta `make comprobar-docs` y verifica la exactitud de los contratos. El criterio queda en la [guía de colaboración](colaboracion.md#documentación-en-cada-cambio).

**Pedir desde la misma aplicación.** Moonbase comunica Moonfin con Seerr. Los invitados tienen permisos de petición y autoaprobación. El administrador controla el alta. El acceso directo de un invitado a la petición de otro devuelve HTTP 403. El objeto de catálogo compartido puede identificar al solicitante. Antes de abrir el piloto, Javier podrá decidir si la visibilidad compartida es aceptable.

**Tres episodios por delante.** Para el episodio 2, la ventana es 3–5. Si el 4 ya está y el 5 está en cola, solo falta pedir el 3. En el ensayo, la regla de Episeerr buscó el 5 desde dos sesiones y, al acabar la temporada 1, buscó los tres primeros capítulos de la temporada 2. La prueba usa el webhook y la lógica de selección originales de Episeerr v4.1.2 con cola y catálogo de Sonarr simulados. Acredita los comandos que se emitirían. El rango 50–55 % de la prueba sirve para observar el disparo. El valor de producto propuesto es 10 %. [Código de Episeerr ensayado](https://github.com/Vansmak/episeerr/tree/c3dee3ad985331adbf4ef559591d753a24b722ee).

**Decisión del propietario.** Javier eligió el prototipo local en simulación. El [informe de precarga](precarga.md) recoge por qué se descartó activar la regla de Episeerr, el contrato de prueba y qué haría falta para conectar Jellyfin y Sonarr. La apertura a descargas reales es una decisión posterior.
