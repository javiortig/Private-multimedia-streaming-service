# H4 · Adquisición e importación local

H4 sigue una petición autoaprobada de invitado hasta que el archivo completo existe en la biblioteca y Jellyfin lo sirve. Usa una edición sintética propia generada con FFmpeg. La petición usa el ID de catálogo 174695 para ejercitar la búsqueda y la entrega al gestor. El vídeo de ensayo lleva su propia sinopsis y carátula local.

```mermaid
flowchart LR
    M[Moonfin y Moonbase] --> S[Seerr]
    S -->|Autoaprobación y entrega| R[Radarr]
    R -->|Búsqueda Torznab| F[Fuente local]
    R -->|Entrega| Q[qBittorrent de descarga]
    T[qBittorrent semilla] -->|Transferencia BitTorrent| Q
    Q --> D[/data/torrents]
    D -->|Importación de Radarr| B[/data/biblioteca/peliculas]
    B --> J[Jellyfin]
```

La fuente Torznab y el tracker de la prueba sirven una única edición generada dentro del laboratorio. El tracker y ambos pares se ejecutan en una red interna de Docker. Radarr participa también en la red del laboratorio para recibir pedidos de Seerr y resolver metadatos de catálogo. Los dos clientes usan volúmenes de datos distintos. Radarr y el cliente de descarga comparten el volumen de biblioteca y descargas para que la importación pueda conservar un enlace duro.

## Ejecutar y ver el resultado

```sh
make probar-h4
make estado-h4
```

El lanzador usa el proyecto Compose `multimedia-h4-aceptacion` y guarda su estado en `.local/h4/aceptacion/`. Para empezar con otros volúmenes, elige otro nombre en `H4_INSTANCIA` y puertos libres o detén antes la instancia actual. Usa el mismo nombre al consultar o detener una instancia. Además de los requisitos del laboratorio básico, requiere `curl` y `getent` en el equipo. Las primeras ejecuciones pueden descargar las imágenes, el plugin Moonbase y metadatos públicos de catálogo. Si el IPv4 habitual de Radarr falla, el lanzador prueba una ruta alternativa con TLS válido para el nombre original y la aplica solo a Radarr H4. Los IPv4 observados durante el ensayo pueden cambiar. `H4_RADARR_METADATA_IPV4` permite proponer otro destino, sujeto a la misma prueba TLS.

La política de espacio del laboratorio usa 1 GiB de reserva por defecto. Cámbiala para un ensayo con `H4_ESPACIO_MINIMO_MIB`. Los puertos locales de Moonfin, Seerr y Radarr son 18496, 18455 y 18478. Se pueden ajustar mediante `H4_JELLYFIN_PORT`, `H4_SEERR_PORT` y `H4_RADARR_PORT`. Los datos y las cuentas del laboratorio básico quedan en su propio proyecto Compose.

La prueba completa escribe `.local/h4/aceptacion/evidencia.json` cuando ha terminado. El informe lleva la fecha del último ensayo completado, por lo que un intento fallido conserva la evidencia anterior. `make parar-h4` detiene la instancia y conserva su estado. Las cuentas de prueba se generan en `.local/h4/aceptacion/cuentas.json`, con permisos de propietario. [Abrir Moonfin H4 en el equipo](http://127.0.0.1:18496/Moonfin/Web/)

## Criterios de aceptación

| Etapa | Evidencia |
| --- | --- |
| Solicitud de invitado | Moonbase usa la identidad de Ana. Seerr crea la petición nueva con estado aprobado y atribuye la aprobación a la misma cuenta invitada antes de entregar a Radarr. |
| Adquisición | Radarr consulta la edición del índice de laboratorio y la asigna al cliente real. qBittorrent descarga del par semilla y verifica las piezas. |
| Importación | Radarr registra la entrada del archivo. Descarga y biblioteca tienen el mismo hash, dispositivo e inodo, con al menos dos enlaces. |
| Biblioteca | Ana ve carátula y sinopsis, y puede acceder al vídeo. La ficha expone las pistas de audio español e inglés y el subtítulo en español. |
| Espacio | Se comprueba la reserva antes de aceptar la descarga y se configura el mínimo de importación en Radarr. |

## Política de peticiones

Seerr asigna a los invitados importados desde Jellyfin los permisos `Request` y `Auto-Approve`. La combinación permite pedir películas y temporadas en el perfil habitual y las aprueba al enviar cada petición. La disponibilidad depende de los gestores y las fuentes de la instancia. H4 usa Radarr y una edición de película sintética. La precarga de series a través de Sonarr sigue en H3. Para acreditar una autoaprobación nueva ejecuta `make probar-h4` en una instancia H4 con estado nuevo. Al reutilizar un registro de la primera aceptación con aprobación manual, el informe indica `aprobacion_automatica: false`. [Creación de peticiones en Seerr](https://github.com/seerr-team/seerr/blob/18a90b4ed962cc56abc9087e305da5c18a3c7275/server/entity/MediaRequest.ts#L334-L369)

## Primera aceptación de H4

El 13 de diciembre de 2026, `make probar-h4` completó el recorrido con Seerr 3.5.2, Radarr 7.0.3.10918, qBittorrent 5.3.1 y Jellyfin 12.4.0. Seerr registró la petición de Ana. El qBittorrent de descarga recibió **20.106.313 bytes** y el de semilla registró el mismo total enviado. El historial de Radarr confirmó la entrega al cliente y la importación. La biblioteca y la descarga compartieron dispositivo, inodo y SHA-256, con dos enlaces. Ana pudo elegir el audio en español o inglés y obtener el subtítulo en español. Jellyfin devolvió vídeo, carátula y sinopsis. Seerr marcó como disponible ese mismo ítem.

Al detener la instancia y repetir `make probar-h4` se conservaron la petición 1, los registros de Radarr 1 y 2 y el SHA-256 `2b7c6f73a9d371fab35d8e8052768c7aba60f87361650b03ac13cb4817b4f30b`. La prueba de una reserva artificial superior a la capacidad del volumen se rechazó antes de ordenar descargas. Como comprobación adicional, una sesión de Ana en Firefox abrió la ficha importada, seleccionó el subtítulo en español y reprodujo fotogramas del vídeo. El reproductor ofreció ambas pistas de audio. Este resumen conserva en Git la evidencia del ensayo. El informe detallado se guarda en el equipo con la fecha de ejecución.

El hito se limita a este recorrido local de película. La puesta en producción de la ventana de tres episodios requiere integrar la aprobación de temporada y el coordinador de H3 con Sonarr. Los formatos, cuotas por petición, espacio de transcodificación y recuperación bibliotecaria se dimensionarán con las características del servidor definitivo.

El primer vídeo de ocho segundos llegó a qBittorrent y Radarr lo clasificó como muestra. La edición de aceptación dura treinta segundos para respetar el mínimo que Radarr aplica a esta ficha de catálogo, que indica una duración de tres minutos. La primera instancia se conservó detenida para poder consultar sus datos de diagnóstico. [Detección de muestras en Radarr 7.0.3](https://github.com/Radarr/Radarr/blob/v7.0.3.10918/src/NzbDrone.Core/MediaFiles/MovieImport/DetectSample.cs)

## Aceptación de la autoaprobación

En una instancia H4 nueva, Ana envió una petición por Moonbase. La primera respuesta de Seerr ya figuraba como aprobada. El registro persistido atribuyó tanto la petición como la aprobación a Ana. Radarr y qBittorrent procesaron la edición local de **20.106.313 bytes**. Jellyfin la sirvió y Seerr marcó el mismo archivo como disponible. El informe local `.local/h4/autoaprobacion/evidencia.json` registra `aprobacion_automatica: true`. El ensayo también conservó el resultado y la autoría histórica de la instancia H4 anterior.

Para repetir con una petición nueva, elige un nombre de instancia que aún no tenga estado. Este ejemplo usa puertos distintos de los del laboratorio habitual.

```sh
H4_INSTANCIA=peticion-nueva H4_JELLYFIN_PORT=18497 H4_SEERR_PORT=18456 H4_RADARR_PORT=18479 make probar-h4
```

En el laboratorio básico, `make peticion-web` confirma la autoaprobación al pulsar «Enviar solicitud» en Firefox. `make peticion-serie` confirma por API que se aprueba únicamente la temporada pedida. Ambos ensayos identifican y retiran su petición temporal.

[Servicios en Seerr](https://docs.seerr.dev/using-seerr/settings/services/) · [API de Radarr](https://radarr.video/docs/api/) · [Metadatos NFO de Jellyfin](https://jellyfin.org/docs/general/server/metadata/nfo/)
