# Prototipo de precarga por episodios

**Contrato.** Al alcanzar el 10 % del episodio que está viendo un invitado, se consideran las tres posiciones siguientes en orden de temporada y número. Se excluyen los episodios de temporadas sin aprobar, los que ya estén en la biblioteca, los que estén en cola y los que aún no se hayan emitido. Las ventanas de dos invitados se reúnen por identificador de episodio. Un duplicado, un reinicio o un cambio de dispositivo deben conservar ese resultado.

## Qué observamos

Ejecutamos `make precarga` contra el webhook y el código de selección de Episeerr v4.1.2. Con archivos en E2 y E4 y E5 en la cola, Ana en E2 produjo una búsqueda de E3 y E5. Luis en E4 produjo otra de E5, E6 y E7. Esa ruta hizo cero lecturas de la cola. Al reproducir E8, último episodio de la temporada aprobada, buscó los tres primeros de T2. El Sonarr del experimento es simulado. Los resultados son comandos de búsqueda que habría recibido el gestor. [Selección de episodios en Episeerr](https://github.com/Vansmak/episeerr/blob/c3dee3ad985331adbf4ef559591d753a24b722ee/media_processor.py#L866-L892) · [Filtrado antes de buscar](https://github.com/Vansmak/episeerr/blob/c3dee3ad985331adbf4ef559591d753a24b722ee/media_processor.py#L709-L759).

| Alternativa | Qué aprovechamos | Qué tendríamos que mantener |
| --- | --- | --- |
| Adaptar Episeerr | Entrada Jellyfin, umbral configurable y selección de un número de episodios | Cambios en selección de temporada, unión de ventanas, consulta de cola y validación de la edición elegida antes de iniciar la descarga. Cada actualización de Episeerr requiere revalidar esos cambios. |
| Coordinador local pequeño | API de Jellyfin, identidad y catálogos existentes y búsqueda de ediciones de Sonarr | Un servicio propio, su almacenamiento de estado, reintentos y pruebas de compatibilidad. Permite poner las condiciones del propietario en un solo lugar. |

Javier eligió validar el coordinador local en simulación el 13 de diciembre de 2026. El prototipo usa SQLite y registra qué edición habría pedido. La aprobación recibida cubre el ensayo local. El paso a descargas reales exige demostrar que las búsquedas automáticas de otros componentes respetan la misma decisión.

## Frontera con Seerr y Sonarr

Seerr registra la petición autoaprobada y las temporadas seleccionadas. El coordinador traducirá ese registro a episodios elegibles. Seerr 3.5.2 crea con estado aprobado las temporadas pedidas por un invitado con permiso de autoaprobación. La entrega a Sonarr se omite si Seerr carece de un servidor configurado. El ensayo de una temporada verifica la autoría y el alcance de la petición. La integración pendiente debe consumir ese registro y validar la ventana antes de pedir a Sonarr. [Autoaprobación de temporadas en Seerr](https://github.com/seerr-team/seerr/blob/18a90b4ed962cc56abc9087e305da5c18a3c7275/server/entity/MediaRequest.ts#L449-L508) · [Entrega a Sonarr](https://github.com/seerr-team/seerr/blob/18a90b4ed962cc56abc9087e305da5c18a3c7275/server/subscriber/MediaRequestSubscriber.ts#L507-L528).

Una búsqueda por episodio puede devolver una edición que incluya varios capítulos. El ensayo deberá leer la cobertura de cada edición antes de autorizar su descarga y comprobar que las demás vías de adquisición de Sonarr, incluidos RSS y los reintentos de descargas fallidas, no inicien descargas fuera de la ventana. [Selección de ediciones en Sonarr](https://github.com/Sonarr/Sonarr/blob/cab419ade8ac7fcab5bf80394ee492abd35d5f5a/src/NzbDrone.Core/DecisionEngine/Specifications/Search/SingleEpisodeSearchMatchSpecification.cs#L45-L65) · [Información de los episodios que cubre una edición](https://github.com/Sonarr/Sonarr/blob/cab419ade8ac7fcab5bf80394ee492abd35d5f5a/src/Sonarr.Api.V3/Indexers/ReleaseResource.cs#L123-L147).

## Prueba de aceptación del siguiente hito

| Situación | Resultado esperado |
| --- | --- |
| Ana en T1E2 al 9 % y luego al 10 %, con E4 disponible y E5 en cola | El primer evento no pide episodios. El segundo solo permite E3. |
| Luis pasa el umbral en T1E4 mientras la petición de Ana sigue pendiente | Al trabajo de Ana solo se añaden E6 y E7 si ya se emitieron. |
| Un episodio no se ha emitido o pertenece a T2 sin aprobar | Queda fuera, aunque haya capacidad libre en la ventana. |
| Se repite el evento, se cambia de dispositivo o se reinicia el proceso | Se reconcilian las intenciones guardadas con la biblioteca y la cola antes de volver a actuar. |
| La fuente solo ofrece un paquete con un episodio fuera de la ventana | El paquete permanece sin solicitar. Una edición con cobertura desconocida también queda pendiente. |
| Sonarr recibe una orden y se pierde la respuesta antes de confirmarla | Se verifica el estado de archivos, cola e historial. Un resultado ambiguo queda retenido para revisión. |

El H3 debe demostrar qué episodios se autorizan y qué orden llega a Sonarr. El H4 seguirá un archivo de prueba autorizado desde su entrada en la cola hasta su aparición en la biblioteca.

## Repetir la simulación

`make simular` lee [el escenario de Ana y Luis](../tests/fixtures/precarga.json) y lo procesa dos veces en procesos distintos con la misma base SQLite temporal. En el primer pase selecciona E3, E6 y E7. El segundo emite cero órdenes nuevas. Para conservar una base entre ensayos manuales, usa `python3 coordinator/simulacion.py tests/fixtures/precarga.json --db .local/coordinador.sqlite`. `make probar-coordinador` ejecuta la aceptación con bases temporales nuevas, independientes del estado de esa demostración.

En la salida JSON, `orders` son las órdenes que emitiría esa ejecución, `pending` son episodios elegibles sin una edición segura y `uncertain` son episodios cuya petición simulada perdió la confirmación. Se procesan las ediciones en el orden de preferencia del escenario. La simulación recibe del escenario los episodios emitidos, el catálogo, las aprobaciones y la cola. Las reservas simuladas siguen vigentes si un episodio desaparece posteriormente de la cola. La recuperación de descargas fallidas y el arranque del primer episodio tras aprobar una serie se probarán en la futura integración con servicios reales.
