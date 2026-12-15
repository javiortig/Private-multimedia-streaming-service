# Multimedia privado

Desarrollado con multi-agents.

Laboratorio local para que un invitado busque, pida y reproduzca desde Moonfin. Jellyfin guarda la biblioteca y el progreso de cada cuenta. Seerr tramita las solicitudes a través de Moonbase.

**[Tablero de trabajo](docs/plan.md)** · [Relevo del orquestador](docs/relevo.md) · [Cómo dirigir los agentes](docs/colaboracion.md) · [Diseño del servidor](docs/arquitectura.md)

## Entrar al laboratorio

Abre [Moonfin](http://127.0.0.1:18096/Moonfin/Web/) en este servidor. Los usuarios de prueba son `ana` y `luis`. Las claves se generaron al inicializar y están en `.local/cuentas.json`, legible solo por su propietario. El mismo archivo contiene la clave administrativa. La biblioteca «Películas» contiene el vídeo sintético «Laboratorio». El servidor se anuncia en la dirección local de Jellyfin, `http://127.0.0.1:18096`. [Panel local de Seerr](http://127.0.0.1:15055).

## Ejecutar desde el repositorio

Se necesitan Docker con Compose, Git, Make y Python 3.11 o posterior. El ensayo de precarga usa uv y descarga un checkout fijado y Flask en la primera ejecución. El arranque inicial necesita red para las imágenes y el plugin. La prueba de peticiones consulta el catálogo de TMDB a través de Seerr. Conviene usar un perfil de navegador separado por invitado.

```sh
cd /home/javier/proyectos/multimedia-privado
make iniciar
make probar
make precarga
```

`make iniciar` admite repeticiones y aplica los permisos de petición a las cuentas de ensayo. `make probar` modifica el punto de reanudación de Ana y comprueba su petición de prueba. `make parar` detiene los servicios conservando las cuentas, los archivos y las peticiones. Cuando vuelve a arrancar Docker, recupera Jellyfin y Seerr si estaban en funcionamiento. En este equipo se usa Docker rootless como servicio del usuario, con inicio al entrar en su sesión. Una parada explícita con `make parar` se respeta hasta el siguiente `make iniciar`. Jellyfin y Seerr publican sus puertos en loopback. Las variables `JELLYFIN_PORT` y `SEERR_PORT` permiten utilizar otros puertos locales.

Los invitados pueden solicitar películas y temporadas directamente en Moonfin. Seerr aprueba las peticiones nuevas al enviarlas y usa los gestores y fuentes configurados. Para una instalación existente, vuelve a ejecutar `make iniciar` en la instancia básica o `make probar-h4` en H4. Las solicitudes anteriores conservan su historial y estado.

Para repetir el recorrido visual en Firefox, instala su binario de pruebas una vez y ejecuta la aceptación. La captura se guarda en `.local/aceptacion-moonfin.png`.

```sh
uv tool run --from playwright==1.66.0 playwright install firefox
make navegador
```

La aceptación de peticiones en Firefox se ejecuta con `make peticion-web` tras `make probar`. Usa a Luis para pedir el título de ensayo de 1917 desde Moonfin. Comprueba que Seerr lo aprueba con la identidad del invitado y retira la petición temporal. El ensayo usa el laboratorio básico, que funciona sin gestores de descarga conectados.

`make peticion-serie` comprueba en ese laboratorio la autoaprobación de una sola temporada por Moonbase. Conserva cualquier petición existente para la serie de ensayo.

La [precarga de series H3](docs/precarga.md) se prueba con `make probar-h3`. Recorre una solicitud de temporada en Moonfin, eventos de dos invitados en Jellyfin y las órdenes a Sonarr. `make coordinar-h3` ejecuta la consulta periódica en el laboratorio. `make simular` y `make probar-coordinador` comprueban las reglas y los casos límite sin arrancar servicios.

`make probar-h4` prueba una petición de invitado, una transferencia BitTorrent de contenido sintético y la importación a Jellyfin. Usa una instancia local separada. Consulta los [criterios, puertos y comandos de H4](docs/adquisicion.md).

## Ensayar el piloto H5

`make probar-h5 H5_ENSAYO=mi-ensayo` crea un origen H3 descartable y restaura la copia en un segundo proyecto, con puertos propios y sólo en loopback. Comprueba en Firefox la sesión y la reanudación, compara la petición y la base del coordinador, repite el evento y verifica la revocación a través de Caddy. La revisión deshabilita a Ana en el destino. Usa un nombre nuevo para cada copia. El informe y los archivos de respaldo que contienen credenciales quedan en `.local/h5/mi-ensayo/`. El origen conserva sus datos después de retirar los contenedores.

Para verificar la misma copia en otra instancia vacía, el puerto de Jellyfin debe estar libre, al igual que los puertos relativos de Seerr (menos 41), Sonarr (menos 7) y Caddy (más 1).

```sh
python3 -m h5.restauracion restaurar mi-ensayo --destino segunda-revision --puerto-destino 18896
python3 -m h5.restauracion verificar mi-ensayo --destino segunda-revision --puerto-destino 18896
```

`make probar-h5-pelicula` verifica la edición de *Sintel* de Blender Foundation en una instancia de Radarr independiente. `make probar-h5-serie` verifica *Pioneer One* y reúne la película y la serie en el mismo Moonfin de ensayo, en el puerto local 19196. Los originales se descargan por HTTPS, se cotejan con sus SHA-256 y se ofrecen a los gestores por el tracker interno. Ejecuta `uv run h5/navegador.py` para comprobar la reproducción de ambos títulos en un Firefox de escritorio y en una ventana estrecha. Los archivos y las contraseñas quedan fuera de Git. Consulta los [resultados y los permisos de las fuentes](docs/plan.md#fuentes-gratuitas-para-h5).

La vía remota requiere la autorización de Javier. `python3 -m h5.remoto autorizar` crea el nodo y muestra el enlace que el propietario usa para asociarlo a su cuenta. Con MagicDNS y certificados HTTPS habilitados en Tailscale, `python3 -m h5.remoto iniciar IP_ORDENADOR IP_MOVIL` publica el enlace privado de Moonfin sólo para las direcciones Tailscale que indique Javier. Usa la IP asignada a cada dispositivo. `python3 -m h5.remoto estado` consulta el nodo y `python3 -m h5.remoto parar` detiene la entrada.

En Moonfin para Android, añade un servidor con la dirección base HTTPS del nodo Tailscale. El enlace con `/Moonfin/Web/` abre el cliente web. Para repetir la reanudación con el cliente temporal del ordenador, deja guardada una posición en *Sintel* desde el móvil y ejecuta `uv run h5/navegador.py --remoto --reanudar-sintel SEGUNDOS` con el punto guardado. La prueba exige que el vídeo arranque desde esa posición y reproduzca fotogramas.

## Ensayar la adquisición H6

`H6_FUENTE=pioneer-one H6_INSTANCIA=ensayo-nuevo make probar-h6` verifica la petición y la reproducción en Firefox, la importación HTTPS de *Sintel* y la adquisición BitTorrent de *Pioneer One*. Usa una instancia nueva con gestores vacíos. `make iniciar-h6`, `make servir-h6` y `make estado-h6` gestionan el laboratorio y el portal de invitados. `make fuentes-h6` mide las colecciones y `make prowlarr-h6` prueba el índice privado. Consulta los [puertos, el procedimiento Android y los resultados](docs/h6.md).

## Dirigir el desarrollo

```sh
make estado
make modelo
make orquestar
make relevo
```

`make estado` muestra el tablero, Git y los servicios. `make modelo` comprueba que `.claude/settings.json` y los perfiles de `.claude/agents/` declaran los modelos acordados y qué modelo resuelve una sesión nueva de Claude Code. `make orquestar` abre Claude Code en el proyecto con Opus 5.5 y esfuerzo `xhigh`. Mantén un solo chat de coordinación por hito. Al cerrar el hito, el integrador actualiza el texto que imprime `make relevo` y Javier abre el chat del siguiente. [Procedimiento de relevo](docs/colaboracion.md#relevo-del-orquestador)

Al modificar código, ejecuta `make comprobar-docs` para detectar cabeceras o docstrings ausentes. `make probar` también ejecuta esta comprobación. El criterio de revisión y las responsabilidades están en la [guía de colaboración](docs/colaboracion.md#documentación-en-cada-cambio).
