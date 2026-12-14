# Tablero del proyecto

**Propietario:** Javier. **Coordinación:** Javier y el agente integrador. **Entorno:** laboratorio local. El propietario puede reordenar un encargo en el chat principal. El integrador actualiza este archivo al abrir un hito, recibir una entrega o elevar una decisión.

| Hito | Responsable técnico | Estado | Evidencia y siguiente entrega |
| --- | --- | --- | --- |
| H0 · Organización | Integrador y auditoría | Verificado | Repositorio de confianza por decisión de Javier. Orquestador y delegados en Sol con esfuerzo muy alto. `make modelo` y revisión con traza. |
| H1 · Acceso y reproducción | Implementación y aceptación | Probado en el laboratorio | Dos invitados, carátula y sinopsis, audio y subtítulo, lectura de MP4, reanudación entre clientes y progreso individual. Firefox reprodujo el vídeo y el subtítulo en español. `make probar`. |
| H2 · Peticiones en Moonfin | Integración de solicitudes | Aceptado en Firefox y Seerr locales | Una petición nueva de película se autoaprueba desde Moonfin. El ensayo conserva las anteriores. Una petición nueva de serie se autoaprueba para la temporada elegida. `make peticion-web` y `make peticion-serie`. |
| H3 · Ventana de tres episodios | Solicitudes, coordinación, Sonarr e integrador | Aceptado en laboratorio | Seerr autoaprobó T1. Sonarr importó E1, E3 y E6, conservó E5 en cola y el reinicio reconcilió E3 sin duplicar la orden. `make probar-h3`. [Resultados y límites](precarga.md#aceptación-con-servicios-reales). |
| H4 · Adquisición e importación | Fuente, descargas, solicitudes e integrador | Aceptado en laboratorio | La petición nueva de Ana se autoaprobó y terminó disponible. qBittorrent transfirió 20.106.313 bytes. Radarr importó con enlace duro y Jellyfin sirvió el vídeo con las pistas seleccionables. [Prueba y evidencia](adquisicion.md#aceptación-de-la-autoaprobación). |
| H5 · Piloto remoto | Integrador y Javier, tras H1–H4 | Pendiente de decisión del propietario | Elegir dispositivos y vía de acceso. Antes de invitar, probar HTTPS, restauración de cuentas y datos y revocación de un invitado. |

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
