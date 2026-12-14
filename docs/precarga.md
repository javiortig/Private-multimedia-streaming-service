# Precarga por episodios

**Contrato.** Al alcanzar el 10 % del episodio que está viendo un invitado, se consideran las tres posiciones siguientes en orden de temporada y número. Se excluyen los episodios de temporadas sin aprobar, los que ya estén en la biblioteca, los que estén en cola y los que aún no se hayan emitido. Las ventanas de dos invitados se reúnen por identificador de episodio. Un duplicado, un reinicio o un cambio de dispositivo deben conservar ese resultado.

## Qué observamos

Ejecutamos `make precarga` contra el webhook y el código de selección de Episeerr v4.1.2. Con archivos en E2 y E4 y E5 en la cola, Ana en E2 produjo una búsqueda de E3 y E5. Luis en E4 produjo otra de E5, E6 y E7. Esa ruta hizo cero lecturas de la cola. Al reproducir E8, último episodio de la temporada aprobada, buscó los tres primeros de T2. El Sonarr del experimento es simulado. Los resultados son comandos de búsqueda que habría recibido el gestor. [Selección de episodios en Episeerr](https://github.com/Vansmak/episeerr/blob/c3dee3ad985331adbf4ef559591d753a24b722ee/media_processor.py#L866-L892) · [Filtrado antes de buscar](https://github.com/Vansmak/episeerr/blob/c3dee3ad985331adbf4ef559591d753a24b722ee/media_processor.py#L709-L759).

| Alternativa | Qué aprovechamos | Qué tendríamos que mantener |
| --- | --- | --- |
| Adaptar Episeerr | Entrada Jellyfin, umbral configurable y selección de un número de episodios | Cambios en selección de temporada, unión de ventanas, consulta de cola y validación de la edición elegida antes de iniciar la descarga. Cada actualización de Episeerr requiere revalidar esos cambios. |
| Coordinador local pequeño | API de Jellyfin, identidad y catálogos existentes y búsqueda de ediciones de Sonarr | Un servicio propio, su almacenamiento de estado, reintentos y pruebas de compatibilidad. Permite poner las condiciones del propietario en un solo lugar. |

Javier eligió validar primero el coordinador en simulación. La versión integrada conserva la política de SQLite y añade la reserva durable anterior al envío a Sonarr. H3 usa una sola serie y una fuente sintética privada.

## Frontera con Seerr y Sonarr

Seerr registra la petición autoaprobada y las temporadas seleccionadas. El coordinador cruza ese registro con el catálogo de Sonarr por TVDB y lee las sesiones de invitado en Jellyfin. Peticiones y temporadas completadas conservan su autorización. Seerr carece de un Sonarr conectado en H3. El coordinador es quien envía las órdenes. [Autoaprobación de temporadas en Seerr](https://github.com/seerr-team/seerr/blob/18a90b4ed962cc56abc9087e305da5c18a3c7275/server/entity/MediaRequest.ts#L449-L508) · [Entrega a Sonarr](https://github.com/seerr-team/seerr/blob/18a90b4ed962cc56abc9087e305da5c18a3c7275/server/subscriber/MediaRequestSubscriber.ts#L507-L528).

El adaptador consulta las ediciones por episodio y usa la cobertura completa que devuelve Sonarr. El coordinador reserva los IDs y el hash de una edición elegible antes del envío. El adaptador repite la búsqueda para validar la misma edición antes de pedir el GUID al indexador. RSS, búsqueda automática y reintentos de Sonarr están desactivados en el laboratorio. [Selección de ediciones en Sonarr](https://github.com/Sonarr/Sonarr/blob/cab419ade8ac7fcab5bf80394ee492abd35d5f5a/src/NzbDrone.Core/DecisionEngine/Specifications/Search/SingleEpisodeSearchMatchSpecification.cs#L45-L65) · [Información de los episodios que cubre una edición](https://github.com/Sonarr/Sonarr/blob/cab419ade8ac7fcab5bf80394ee492abd35d5f5a/src/Sonarr.Api.V3/Indexers/ReleaseResource.cs#L123-L147).

## Criterios de aceptación

| Situación | Resultado esperado |
| --- | --- |
| Ana en T1E2 al 9 % y luego al 10 %, con E4 disponible y E5 en cola | El primer evento no pide episodios. El segundo solo permite E3. |
| Luis pasa el umbral en T1E4 mientras la petición de Ana sigue pendiente | Al trabajo de Ana solo se añaden E6 y E7 si ya se emitieron. |
| Un episodio no se ha emitido o pertenece a T2 sin aprobar | Queda fuera, aunque haya capacidad libre en la ventana. |
| Se repite el evento, se cambia de dispositivo o se reinicia el proceso | Se reconcilian las intenciones guardadas con la biblioteca y la cola antes de volver a actuar. |
| La fuente solo ofrece un paquete con un episodio fuera de la ventana | El paquete permanece sin solicitar. Una edición con cobertura desconocida también queda pendiente. |
| Sonarr recibe una orden y se pierde la respuesta antes de confirmarla | Se verifica el estado de archivos, cola e historial. Un resultado ambiguo queda retenido para revisión. |

## Aceptación con servicios reales

El 14 de diciembre de 2026 pasó `make probar-h3` desde una instancia nueva, con Jellyfin 12.4.0, Seerr 3.5.2, Sonarr 4.0.20.3014 y qBittorrent 5.3.1. La revisión de código fue `b640955`. El informe privado quedó en `.local/h3/validacion/evidencia.json`. En otra ejecución, `aceptacion` reutilizó el estado y conservó las mismas capturas.

| Fase | Resultado observado |
| --- | --- |
| Petición de Ana desde Firefox | Seerr autoaprobó T1 de *The Office* y dejó fuera T2. |
| Arranque con E2 y E4 presentes | El coordinador pidió E1. E5 se había encolado al preparar el escenario y quedó esperando semilla. |
| Ana en E2 al 9 % y al 10 % | Cero órdenes al 9 %. Al 10 %, el coordinador pidió solo E3. |
| Respuesta de E3 omitida tras el POST | SQLite conservó la reserva. Otro proceso la reconcilió con Sonarr e informó de cero órdenes nuevas. |
| Luis en E4 y Ana desde un segundo dispositivo | El coordinador añadió solo E6. E5 estaba en cola y T2E1 carecía de aprobación. |
| Comprobación final | Sonarr registró una sola captura de E1, E3, E5 y E6. Importó E1, E3 y E6. Al repetir el paso se emitieron cero órdenes. |

Firefox ejercita la petición. Las pruebas envían eventos autenticados de progreso a Jellyfin y comprueban que los invitados reciben bytes de los MKV. La fecha futura, la cobertura desconocida y un resultado ambiguo que sigue sin evidencia se verifican con pruebas automatizadas independientes de los servicios. El flujo real dejó fuera el paquete de E3 y E4. Sonarr lo rechaza con el perfil de ensayo porque E4 ya existe. [Pruebas del coordinador integrado](../tests/test_coordinador_integrado.py)

Al arrancar después de una parada, Sonarr puede recuperar su historial antes que la cola de qBittorrent. La aceptación espera la cola de E5 si la captura ya consta y evita repetirla. En una instancia nueva, el ensayo refresca Jellyfin después de generar los episodios para que su índice esté listo antes de enviar progreso.

## Ejecutar y operar H3

Instala el Firefox de pruebas con `uv tool run --from playwright==1.66.0 playwright install firefox` si falta en el equipo. Ejecuta los comandos desde el repositorio.

```sh
make probar-h3
make estado-h3
```

La instancia habitual usa Moonfin en 18596, Seerr en 18555 y Sonarr en 18589. El coordinador lee `.local/h3/aceptacion/cuentas.json`, guarda reservas en `coordinador.sqlite` y escribe `evidencia.json` al completar el ensayo. `make coordinar-h3` mantiene el coordinador en primer plano y consulta el progreso cada cuatro segundos. `make parar-h3` detiene los servicios conservando el estado.

Elige un nombre de instancia que aún no exista para repetir el ensayo de primeras órdenes desde cero. Por ejemplo:

```sh
H3_INSTANCIA=otra-validacion H3_JELLYFIN_PORT=18599 H3_SEERR_PORT=18558 H3_SONARR_PORT=18592 make probar-h3
```

La fuente y ambos qBittorrent usan la red interna de Docker. La ficha de serie usa metadatos de catálogo. Los archivos proceden de una generación propia de FFmpeg. La preparación de la instancia fija los límites del índice y perfil de este ensayo. El catálogo de varias series, las fuentes del piloto y la supervisión permanente del coordinador pertenecen al despliegue siguiente.

## Repetir la simulación

`make simular` lee [el escenario de Ana y Luis](../tests/fixtures/precarga.json) y lo procesa dos veces en procesos distintos con la misma base SQLite temporal. En el primer pase selecciona E3, E6 y E7. El segundo emite cero órdenes nuevas. Para conservar una base entre ensayos manuales, usa `python3 coordinator/simulacion.py tests/fixtures/precarga.json --db .local/coordinador.sqlite`. `make probar-coordinador` ejecuta la aceptación con bases temporales nuevas, independientes del estado de esa demostración.

En la salida JSON, `orders` son las órdenes que emitiría esa ejecución, `pending` son episodios elegibles sin una edición segura y `uncertain` son episodios cuya petición simulada perdió la confirmación. Se procesan las ediciones en el orden de preferencia del escenario. La simulación recibe del escenario los episodios emitidos, el catálogo, las aprobaciones y la cola. Las reservas simuladas siguen vigentes si un episodio desaparece posteriormente de la cola. La recuperación de descargas fallidas y el arranque del primer episodio tras aprobar una serie se probarán en la futura integración con servicios reales.
