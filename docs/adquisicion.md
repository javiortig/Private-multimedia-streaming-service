# H4 · Adquisición e importación local

H4 sigue una petición de invitado hasta que el archivo completo existe en la biblioteca y Jellyfin lo sirve. Usa una edición sintética propia generada con FFmpeg. La petición usa el ID de catálogo 174695 para ejercitar la búsqueda y la entrega al gestor. El vídeo de ensayo lleva su propia sinopsis y carátula local.

```mermaid
flowchart LR
    M[Moonfin y Moonbase] --> S[Seerr]
    S -->|Aprobación| R[Radarr]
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

El lanzador usa el proyecto Compose `multimedia-h4` y guarda su estado en `.local/h4/`. Además de los requisitos del laboratorio básico, requiere `curl` y `getent` en el equipo. Las primeras ejecuciones pueden descargar las imágenes, el plugin Moonbase y metadatos públicos de catálogo. Si el IPv4 habitual de Radarr falla, el lanzador comprueba si otra IP de Servarr responde para el nombre original con TLS válido y aplica ese destino solo a Radarr H4.

La política de espacio del laboratorio usa 1 GiB de reserva por defecto. Cámbiala para un ensayo con `H4_ESPACIO_MINIMO_MIB`. Los puertos locales de Moonfin, Seerr y Radarr son 18496, 18455 y 18478. Se pueden ajustar mediante `H4_JELLYFIN_PORT`, `H4_SEERR_PORT` y `H4_RADARR_PORT`. Los datos y las cuentas del laboratorio básico quedan en su propio proyecto Compose.

La prueba completa escribe `.local/h4/evidencia.json` cuando ha terminado. El informe lleva la fecha del último ensayo completado, por lo que un intento fallido conserva la evidencia anterior. `make parar-h4` detiene la instancia y conserva su estado. Las cuentas de prueba se generan en `.local/h4/cuentas.json`, con permisos de propietario. [Abrir Moonfin H4 en el equipo](http://127.0.0.1:18496/Moonfin/Web/)

## Criterios de aceptación

| Etapa | Evidencia |
| --- | --- |
| Solicitud de invitado | Moonbase usa la identidad de Ana. Seerr conserva la petición y registra la aprobación que envía a Radarr. |
| Adquisición | Radarr consulta la edición del índice de laboratorio y la asigna al cliente real. qBittorrent descarga del par semilla y verifica las piezas. |
| Importación | Radarr registra la entrada del archivo. Descarga y biblioteca tienen el mismo hash, dispositivo e inodo, con al menos dos enlaces. |
| Biblioteca | Ana ve carátula y sinopsis, y puede acceder al vídeo. La ficha expone las pistas de audio español e inglés y el subtítulo en español. |
| Espacio | Se comprueba la reserva antes de aceptar la descarga y se configura el mínimo de importación en Radarr. |

El hito se limita a este recorrido local de película. La puesta en producción de la ventana de tres episodios requiere integrar la aprobación de temporada y el coordinador de H3 con Sonarr. Los formatos, cuotas por petición, espacio de transcodificación y recuperación bibliotecaria se dimensionarán con las características del servidor definitivo.

[Servicios en Seerr](https://docs.seerr.dev/using-seerr/settings/services/) · [API de Radarr](https://radarr.video/docs/api/) · [Metadatos NFO de Jellyfin](https://jellyfin.org/docs/general/server/metadata/nfo/)
