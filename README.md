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

`make iniciar` admite repeticiones. `make probar` usa las cuentas de ensayo, modifica el punto de reanudación de Ana y crea o reutiliza una petición pendiente. `make parar` detiene los servicios conservando las cuentas, los archivos y las peticiones. Cuando vuelve a arrancar Docker, recupera Jellyfin y Seerr si estaban en funcionamiento. En este equipo se usa Docker rootless como servicio del usuario, con inicio al entrar en su sesión. Una parada explícita con `make parar` se respeta hasta el siguiente `make iniciar`. Jellyfin y Seerr publican sus puertos en loopback. Las variables `JELLYFIN_PORT` y `SEERR_PORT` permiten utilizar otros puertos locales.

Para repetir el recorrido visual en Firefox, instala su binario de pruebas una vez y ejecuta la aceptación. La captura se guarda en `.local/aceptacion-moonfin.png`.

```sh
uv tool run --from playwright==1.66.0 playwright install firefox
make navegador
```

La aceptación de peticiones en Firefox se ejecuta con `make peticion-web` tras `make probar`. Usa a Luis para pedir el título de ensayo de 1917 desde Moonfin. Comprueba el resultado en Seerr y retira la petición temporal. El ensayo requiere un laboratorio sin servicios de descarga conectados.

El [prototipo de precarga](docs/precarga.md) se puede ejecutar sin servicios de red. `make simular` procesa dos espectadores y la ventana de tres episodios con estado local en SQLite. `make probar-coordinador` comprueba solapamientos, umbral, temporada, edición, reintentos y concurrencia.

`make probar-h4` prueba una petición de invitado, una transferencia BitTorrent de contenido sintético y la importación a Jellyfin. Usa una instancia local separada. Consulta los [criterios, puertos y comandos de H4](docs/adquisicion.md).

## Dirigir el desarrollo

```sh
make estado
make modelo
make orquestar
```

El primer comando muestra el tablero, los últimos cambios en Git y el estado de los servicios. El segundo comprueba una sesión efímera real de Codex y la configuración efectiva de delegación. El tercero abre el chat interactivo del proyecto. En la aplicación de escritorio puedes abrir directamente esta carpeta y desplegar los agentes desde la actividad del chat. [Guía de subagentes de Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents).

Al modificar código, ejecuta `make comprobar-docs` para detectar cabeceras o docstrings ausentes. `make probar` también ejecuta esta comprobación. El criterio de revisión y las responsabilidades están en la [guía de colaboración](docs/colaboracion.md#documentación-en-cada-cambio).
