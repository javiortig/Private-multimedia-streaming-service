# Tablero del proyecto

**Propietario:** Javier. **Coordinación:** Javier y el agente integrador. **Entorno:** laboratorio local. El propietario puede reordenar un encargo en el chat principal. El integrador actualiza este archivo al abrir un hito, recibir una entrega o elevar una decisión.

| Hito | Responsable técnico | Estado | Evidencia y siguiente entrega |
| --- | --- | --- | --- |
| H0 · Organización | Integrador y auditoría | Verificado | Repositorio de confianza por decisión de Javier. Desde el 15 de diciembre de 2026, orquestador, implementador y revisor en Claude Opus 5.5 con `xhigh` y lector en Sonnet 5.5. `make modelo` y revisión con traza. |
| H1 · Acceso y reproducción | Implementación y aceptación | Probado en el laboratorio | Dos invitados, carátula y sinopsis, audio y subtítulo, lectura de MP4, reanudación entre clientes y progreso individual. Firefox reprodujo el vídeo y el subtítulo en español. `make probar`. |
| H2 · Peticiones en Moonfin | Integración de solicitudes | Aceptado en Firefox y Seerr locales | Una petición nueva de película se autoaprueba desde Moonfin. El ensayo conserva las anteriores. Una petición nueva de serie se autoaprueba para la temporada elegida. `make peticion-web` y `make peticion-serie`. |
| H3 · Ventana de tres episodios | Solicitudes, coordinación, Sonarr e integrador | Aceptado en laboratorio | Seerr autoaprobó T1. Sonarr importó E1, E3 y E6, conservó E5 en cola y el reinicio reconcilió E3 sin duplicar la orden. `make probar-h3`. [Resultados y límites](precarga.md#aceptación-con-servicios-reales). |
| H4 · Adquisición e importación | Fuente, descargas, solicitudes e integrador | Aceptado en laboratorio | La petición nueva de Ana se autoaprobó y terminó disponible. qBittorrent transfirió 20.106.313 bytes. Radarr importó con enlace duro y Jellyfin sirvió el vídeo con las pistas seleccionables. [Prueba y evidencia](adquisicion.md#aceptación-de-la-autoaprobación). |
| H5 · Piloto remoto | Integrador y Javier, tras H1–H4 | Cerrado el 15 de diciembre de 2026 con el ensayo privado validado | Restauración, adquisición, reanudación entre móvil y ordenador y revocación por Tailscale verificadas. Javier mantiene el ensayo limitado a sus dos dispositivos. [Pruebas de H5](#ejecución-de-h5). |
| H6 · Adquisición de contenido | Integrador, implementación y revisión | Aceptado el 16 de diciembre de 2026 | Firefox verificó el flujo de dos invitados, *Sintel* por HTTPS y T1 de *Pioneer One* por BitTorrent. Moonfin nativo en Android reprodujo ambas obras y pidió una con ficha, y el navegador del móvil registró otra sin ficha. [Informe](h6.md). |
| H7 · Adquisición en el servicio privado | Integrador, implementación y revisión | Elegido por Javier el 15 de diciembre de 2026, pendiente de abrir | Llevar al servicio privado de H5 la adquisición automática desde todas las fuentes configuradas, con VPN para las descargas y cuarentena antimalware. [Propuesta](#h7--adquisición-en-el-servicio-privado). |

## H7 · Adquisición en el servicio privado

Javier eligió este hito el 15 de diciembre de 2026, al cerrar H6. **Objetivo.** Desde los dos dispositivos autorizados, por HTTPS en Tailscale, Ana y Luis piden obras con ficha en Moonfin, registran títulos sin ficha en el portal y consultan el motivo de espera. Cada petición se busca en todas las fuentes configuradas. Si alguna tiene una coincidencia, se descarga, se importa y se reproduce en Moonfin sin intervención de Javier. Las series conservan la regla de H3. El servicio conserva las cuentas, peticiones y progresos de H5.

**Decisión de Javier del 16 de diciembre.** Una fuente configurada queda aprobada. Desaparecen la verificación de licencia por archivo y la aprobación de cada edición que usó H6. Javier aporta la lista de fuentes. Los agentes solo integran fuentes que distribuyen con permiso de los titulares, como catálogos libres o de dominio público, servicios o índices con licencia y archivos propios de Javier, y le indican qué fuentes de su lista no integran. Javier pidió además proteger la identidad de las descargas con una VPN y comprobar que los archivos no traen malware.

**Punto de partida.** El servicio de H5 no es una única instalación. La serie vive en `multimedia-h3-h5-pioneer`, la película en `multimedia-h4-h5-sintel` y la entrada remota en `multimedia-h5-remoto`, cuyo Caddy solo publica Jellyfin para los dos pares de Tailscale. El 16 de diciembre solo Jellyfin y Seerr seguían activos en las dos primeras, y el coordinador de H5 se lanza a mano con `make coordinar-h5`. El portal y el coordinador de H6 forman un solo proceso, `python3 -m h6.servicio servir`, que hoy exige una instancia `multimedia-h6-*` y solo acepta hosts de loopback. La adquisición de H6 parte de un inventario de ediciones verificadas y Radarr recibe las películas con la búsqueda desactivada. Prowlarr solo se evaluó, sin sincronizarse con los gestores. La restauración de H5 copia el estado de series y de Jellyfin, pero no el de Radarr, Tailscale ni Caddy.

**Seguridad prevista.**

- **VPN.** El tráfico del cliente de descargas sale solo por un túnel WireGuard, con corte automático si el túnel cae y con las consultas DNS dentro del túnel. Jellyfin, Seerr y Tailscale no pasan por la VPN.
- **Malware.** El cliente de descargas excluye ejecutables, accesos directos, scripts y comprimidos con contraseña. Cada descarga pasa por una cuarentena donde se comprueba que el contenido real es vídeo o subtítulo y se analiza con ClamAV. Lo sospechoso se rechaza y se registra su motivo. Nada descargado se ejecuta, y la biblioteca solo recibe vídeo y subtítulos.

**Decisiones de Javier al abrir el hito.** La lista de fuentes. El proveedor de VPN compatible con WireGuard, que supone un gasto. Las preferencias de calidad e idioma y el tamaño máximo por descarga. Cómo se llega al portal, con la recomendación de una ruta del mismo Caddy limitada a los dos dispositivos. Cuándo se sustituye el servicio vivo y qué instancias de laboratorio antiguas se detienen.

**Primer encargo.** Montar la adquisición automática con VPN y cuarentena en una instancia de ensayo restaurada desde H5, sin tocar el servicio vivo. [Encargo, aceptación y prompt](relevo.md#primer-encargo-técnico-pendiente).

## H6 · Adquisición de contenido

Cualquier cuenta invitada habilitada puede pedir una película o las temporadas de una serie aunque todavía falte una edición adquirible. El envío confirma la petición automáticamente. La adquisición comienza cuando existe una edición compatible procedente de una fuente autorizada por Javier. La disponibilidad se confirma cuando Jellyfin puede reproducir el archivo. Una obra ya disponible se abre desde la biblioteca y varias peticiones de la misma obra o temporada comparten el trabajo de adquisición.

### Comparación con la guía

| Propuesta de la guía | Estado del proyecto | Trabajo de H6 |
| --- | --- | --- |
| Ombi u Overseerr reciben peticiones. Jellyfin o Plex sirven la biblioteca. | Moonfin y Moonbase ya envían a Seerr peticiones autoaprobadas desde cuentas de Jellyfin. La búsqueda depende del catálogo de Seerr. | Conservar el flujo existente y dar una vía de petición para títulos sin ficha. Mostrar si la petición espera identificación o una edición, está en cola o ya se puede reproducir. |
| Jackett centraliza índices Torznab. El autor menciona Prowlarr como alternativa. | H3–H5 usan índices Torznab privados con ediciones fijadas en los scripts. Prowlarr figura en la arquitectura, pendiente de integrar. H5 descargó archivos verificados y los sembró dentro del laboratorio. | Catalogar ediciones de colecciones amplias por identidad y procedencia. Ensayar Prowlarr si las fuentes ofrecen un índice compatible. Para colecciones con descarga directa, probar un adaptador de catálogo e importación con el mismo criterio de disponibilidad. |
| Radarr y Sonarr entregan a qBittorrent y usan rutas comunes para importar por enlace duro. | Radarr completó el recorrido de película. Para series el puente solo considera los TVDB ya dados de alta en Sonarr y el coordinador decide qué episodios pedir. H5 acreditó enlaces duros en ambos recorridos. | Dar de alta una serie nueva a partir de su petición, sin activar búsquedas paralelas ni RSS en Sonarr. Conservar la ventana de H3 y comprobar la reserva de espacio y los enlaces duros en el recorrido BitTorrent. |
| Bazarr completa subtítulos. La guía incluye también música, libros, DNS y un panel. | Jellyfin ya reproduce pistas seleccionables. Bazarr está previsto en el contrato. | H6 se centra en películas y series. La selección de ediciones tendrá en cuenta calidad, idiomas y pistas según el perfil del proyecto. |

[Guía de referencia](https://www.reddit.com/r/Piracy/comments/pqsomd/the_complete_guide_to_building_your_personal_self/) · [Sincronización de índices y perfiles de Prowlarr](https://wiki.servarr.com/prowlarr/settings#applications) · [Adquisición de H4](adquisicion.md) · [Precarga de H3](precarga.md).

### Orden de implementación

1. **Fuentes y correspondencias.** Comparar muestras de `Feature Films`, `Classic TV` y la National Screening Room del [inventario de H5](#fuentes-gratuitas-para-h5). Medir títulos únicos con descarga funcional, permiso verificable y correspondencia en los gestores. Guardar identificadores, temporada y episodio si aplican, archivo, procedencia, licencia, atribución, tamaño y pistas por edición. Recomendar qué colección incorporar primero por su cobertura útil. La decisión de habilitar una fuente en el servicio de Javier sigue siendo suya.
2. **Adquisición desde la petición.** Conservar Seerr para obras con ficha, Radarr para películas y el coordinador con Sonarr para series. Asociar por identificadores y tratar homónimos o temporadas ambiguas como pendientes de identificación. Persistir la espera cuando falte una edición y reintentar al aparecer una compatible. Registrar qué edición se eligió y reutilizar el trabajo en curso tras solicitudes repetidas o reinicios.
3. **Títulos sin ficha.** Moonfin documenta la petición desde el detalle de un resultado. Probar si se puede ofrecer «Solicitar por título» desde el flujo habitual en ordenador y móvil. La entrada propuesta acepta título, año si se conoce, tipo y temporada cuando corresponda. Se guarda con la identidad del invitado y queda a la espera de identificación. Si la app requiere cambios propios, comparar integrarla en Moonfin con un formulario autenticado del proyecto antes de elegir la interfaz. [Guía de Moonfin](https://github.com/Moonfin-Client/Moonfin-Core/wiki/User-Guide#requesting-movies-and-shows-you-dont-have-seerr) · [Caso observado en H5 con SideWays](#fuentes-gratuitas-para-h5).

### Encargos y aceptación

**Implementación.** Prepara un laboratorio H6 con proyecto Compose, puertos de loopback y estado propios. Reutiliza el flujo de petición y las comprobaciones H3–H5. Entrega la comparación de fuentes, el inventario de ediciones y un recorrido reproducible desde Moonfin. Documenta cómo habilitar, actualizar y retirar una fuente y cómo consultar el motivo de espera de una petición. Guarda credenciales e informes privados fuera de Git.

**Revisión.** Empieza con gestores sin los títulos de prueba y usa dos cuentas invitadas. Pide una película y una temporada de una serie con ediciones de dos fuentes. Comprueba la autoaprobación, la edición elegida, la importación y la reproducción en Jellyfin desde Moonfin. Repite una petición con el segundo invitado y reinicia con una descarga en curso. Comprueba que se conserva una sola adquisición. Pide también un título con ficha pero sin edición, y otro sin ficha usando la vía elegida. Ambos deben quedar registrados y el invitado debe poder consultar el motivo de espera. Aporta luego una edición compatible para el primero y comprueba que avanza sin volver a pedirlo. Para la serie, verifica que se importa el primer episodio emitido, que al 10 % se activa la ventana de tres y que otras temporadas quedan fuera. Comprueba con servicios reales la transferencia, la indexación y la reserva de espacio. Registra los casos simulados como tales.

### Ejecución de H6 · 15 de diciembre de 2026

El laboratorio de revisión empezó con Radarr y Sonarr vacíos. Ana pidió *Sintel* y T1 de *Pioneer One* desde Moonfin Web. Luis pidió *A Trip to the Moon* desde Moonbase, repitió la temporada de Ana y siguió su estado en el portal. Seerr conservó una única solicitud de T1. La petición sin ficha de Ana quedó en espera de identificación y Luis no la pudo ver. *Sintel* pasó de espera de edición a disponible con la misma solicitud al incorporar la edición oficial al inventario. Firefox reprodujo fotogramas de las dos obras.

El reinicio de Sonarr y del qBittorrent de descarga conservó E1 y sus primeros 131.068 bytes observados. Un proceso nuevo del coordinador emitió cero órdenes para E1. Al 9 % no hubo nuevas capturas y al 10 % se pidieron E2–E4. Después se completaron E5 y E6. Los seis archivos importados compartían dispositivo, inodo y SHA-256 con los torrents y tenían dos enlaces. Se comprobó el rechazo de una edición que consumiría todo el espacio libre. El avance al 9 % y al 10 % se inyectó en la API de Jellyfin para observar el umbral exacto. Los servicios, transferencias e importaciones fueron reales. La reproducción en Firefox se comprobó aparte.

La recomendación es incorporar por HTTPS ediciones verificadas de Feature Films. La muestra produjo 1 título útil de 4. Classic TV produjo 0 de 3 y la National Screening Room quedó sin cobertura verificada tras HTTP 403 para las tres fichas. Prowlarr recuperó S01E01 a través del índice Torznab privado. La habilitación de fuentes en el servicio de Javier sigue pendiente de su decisión. Los resultados, las fuentes y el comando reproducible están en el [informe de H6](h6.md).

### Prueba en Android y cierre · 15 y 16 de diciembre de 2026

El 15 de diciembre Javier completó en su móvil la prueba de Moonfin nativo con la cuenta de Ana. Reprodujo *Sintel* y *Pioneer One*, pidió una obra con ficha que Seerr autoaprobó y que quedó esperando edición, consultó el portal y registró un título sin ficha que quedó en espera de identificación. Las comprobaciones se hicieron sobre Jellyfin, Seerr y la base del portal. El estado «Solicitado» en Moonfin consta por confirmación de Javier. [Resultado](h6.md#prueba-nativa-en-android). El chat de coordinación que dirigió la prueba se borró antes del cierre. Un chat nuevo retomó H6 con su relevo, contrastó Git y la evidencia y cerró el hito el 16 de diciembre.

| De → a | Encargo y criterio de aceptación | Devolución al integrador |
| --- | --- | --- |
| Integrador → revisor | Contrastar en solo lectura la evidencia de Android con los criterios de H6 y del relevo, valorar las incidencias y recomendar el cierre o qué repetir. | Criterios cumplidos con observaciones del servidor, salvo «Solicitado» en Moonfin, confirmado por Javier, y la retirada de las redirecciones, observada por el integrador. El registro sin ficha que no se guardó se atribuye a la temporada rellena con el tipo Película. Propone mejorar los avisos del portal sin bloquear el cierre. Recomendó aceptar H6. `make comprobar-docs` pasó. |
| Integrador → lector | Resumir el despliegue del servicio H5 y las piezas de H6 que H7 debe trasladar, con sus límites. | El servicio H5 son tres proyectos Compose lanzados a mano, Caddy solo publica Jellyfin y el proceso de H6 exige su propia instancia y hosts de loopback. Sirvió de base para el [primer encargo de H7](relevo.md#primer-encargo-técnico-pendiente). |

**Decisión de Javier.** Eligió la opción recomendada para el siguiente hito: llevar la adquisición a su servicio privado, antes que subtítulos y disco o abrir el piloto a más invitados. Convierte H6 en algo utilizable en el piloto, y la decisión sobre las fuentes ya estaba pendiente.

## Preparación de H5 · 14 de diciembre de 2026

El objetivo es que un invitado pueda buscar, pedir, reproducir y reanudar en Moonfin desde los dispositivos elegidos. El ensayo de restauración usa el laboratorio sintético de H3 y puede avanzar mientras Javier decide el alcance del piloto.

### Decisiones de Javier

| Decisión | Estado | Efecto para el piloto |
| --- | --- | --- |
| Dispositivos | Javier eligió ordenador y móvil. | Probar Moonfin en el móvil y en el navegador del ordenador, con reanudación entre ambos. |
| Vía de acceso | Javier pidió la misma arquitectura para piloto y versión final y autorizó el ensayo privado con Tailscale y Caddy para HTTPS. | Limitar el ensayo al ordenador y móvil de Javier y a una cuenta invitada de prueba. Verificar que Moonfin solo responde a los dispositivos habilitados y comprobar reproducción, peticiones, reanudación y revocación. [Caddy en Tailscale](https://tailscale.com/docs/integrations/web-servers/caddy/caddy-certificates). |
| Fuentes | Javier autorizó las fuentes gratuitas y pidió priorizar las que tengan un catálogo amplio. | Priorizar colecciones de películas y series con archivos descargables. El ensayo acreditó ediciones de Blender Foundation e Internet Archive. Incorporar por edición con permiso verificado y correspondencia en los catálogos de Moonfin. [Fuentes candidatas](#fuentes-gratuitas-para-h5). |
| Cierre | Javier eligió cerrar H5 con el ensayo privado validado. | Se conserva el acceso de ensayo en sus dos dispositivos. Cualquier invitación nueva queda para una decisión posterior de Javier. |

Tailscale cifra el tráfico entre los dispositivos y el servidor y evita publicar Moonfin en Internet. El proveedor declara que recoge determinados metadatos de conexión. El certificado público del nombre `.ts.net` deja ese nombre en el registro público de certificados, por lo que se propone un nombre neutro. El túnel entre invitados y servidor no cambia cómo contacta el servidor con las fuentes externas. El plan Personal admite hasta seis usuarios según la tarifa consultada. Si Javier prefiere prescindir de un proveedor de coordinación, queda como alternativa WireGuard gestionado por el proyecto, sujeto a comprobar conectividad entrante y gestionar las claves. [Privacidad de Tailscale](https://tailscale.com/legal/privacy-policy) · [Certificados HTTPS](https://tailscale.com/docs/how-to/set-up-https-certificates) · [Planes](https://tailscale.com/pricing) · [WireGuard](https://www.wireguard.com/quickstart/).

Javier autorizó la búsqueda, el ensayo de fuentes gratuitas y la vía remota de prueba. Mantiene el ensayo privado después del cierre. La apertura a invitados y la visibilidad de la autoría en el catálogo compartido siguen bajo su control.

### Fuentes gratuitas para H5

Javier pidió fondo suficiente para una biblioteca de uso continuado. Priorizar `Feature Films` y `Classic TV` para largometrajes y series, la National Screening Room para cine de archivo y Europeana y Open Beelden para colecciones institucionales. Usar Prelinger, Wikimedia Commons, NASA y ESA para ampliar con archivo, cortos y documental.

| Colección de Internet Archive | Registros audiovisuales | Con campo de licencia |
| --- | ---: | ---: |
| [Feature Films](https://archive.org/details/feature_films) | 30.718 | 9.199 |
| [Classic TV](https://archive.org/details/classic_tv) | 11.019 | 2.520 |
| [Prelinger Archives](https://archive.org/details/prelinger) | 10.577 | Por comprobar por ficha |

Recuentos de la API Advanced Search el 14 de diciembre de 2026 con `collection` y `mediatype:movies`. El campo `licenseurl` es un dato de descubrimiento. Una ficha puede representar un extra, una edición repetida o una declaración del usuario que la publicó. Para cada alta, guardar el título, autor, URL original, licencia, atribución, resolución, pistas y el identificador de catálogo. Comprobar el alcance territorial de las declaraciones de dominio público y los derechos de audio y subtítulos de terceros cuando corresponda.

| Fuente | Qué ofrece y comprobación pendiente |
| --- | --- |
| Blender Foundation | Primera candidata para película. *Sintel* tiene una edición de 1080p y subtítulos en español publicados por el proyecto. El archivo oficial respondió a HEAD con HTTP 200 y 1.172.428.172 bytes. La ficha de la película indica CC BY 3.0. [Archivos de Blender](https://download.blender.org/demo/movies/) · [Subtítulos](https://durian.blender.org/download/) · [Licencia](https://commons.wikimedia.org/wiki/File:Sintel_movie_-_Blender_Fondation.ogv?uselang=es). |
| SideWays | Webserie documental en CC BY-SA 3.0. Los enlaces oficiales de E4–E9 devolvieron HTTP 200 como vídeo a una petición HEAD. Hay subtítulos en español en parte del catálogo. El ensayo consultó el catálogo de Seerr y el de Sonarr y no encontró una ficha coincidente, por lo que se eligió Pioneer One para el recorrido de petición. [Episodios y condiciones](https://side-ways.net/en/webseries/). |
| Morevna Project | *Pepper & Carrot* ofrece cuatro episodios publicados, del 3 al 6, y sus materiales. La ficha de E6 especifica CC BY-SA 4.0. Revisar cada episodio y su descarga porque la portada general presenta otra variante de CC. [Serie](https://morevnaproject.org/pepper-and-carrot/) · [E6](https://morevnaproject.org/pepper-and-carrot/episode-6/). |
| Wikimedia Commons | Archivos con autoría, licencia y descarga por ficha. Tiene los tres cortos de *Caminandes*. Son útiles para un catálogo pequeño. El caso de tres episodios por delante necesita al menos cuatro episodios disponibles en la fuente. [Caminandes](https://commons.wikimedia.org/wiki/Category:Caminandes) · [Reutilización](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia). |
| mariposaHD | Serie independiente en 1080i con material preservado. Las condiciones del proyecto permiten compartir copias sin modificar y para uso no comercial. Revisar el archivo, la edición y la disponibilidad antes de proponerla para adquisición. [Proyecto y licencia](https://mariposahd.tv/). |
| La Educación Prohibida | Largometraje documental en español. Los autores publican CC BY-NC-SA 3.0 y una página de descargas. El enlace oficial al torrent 1080p entró en un bucle de redirección durante la comprobación. Queda por localizar una descarga que funcione. [Licencia de la película](https://educacionprohibida.com/?l=es&p=legales) · [Descargas](https://educacionprohibida.com/?l=es&p=descargas). |
| Riot Cinema Collective | El proyecto español de *El Cosmonauta* declara reutilización y distribución con atribución y licencia compartida. Confirmar una descarga del montaje final y sus condiciones antes de elegirlo como largometraje. [Proyecto](https://www.thecosmonaut.org/proyecto/) · [Permisos](https://thecosmonaut.org/creative-commons/). |
| Internet Archive y Prelinger Archives | Cine, cortos y archivos históricos. Comprobar la procedencia y el permiso con el titular o el distribuidor, porque la ficha de Internet Archive puede reflejar únicamente la declaración de quien subió la copia. [Prelinger](https://archive.org/details/prelinger) · [Política de derechos](https://archivesupport.zendesk.com/hc/en-us/articles/360014759692-Rights). |
| Library of Congress | La National Screening Room ofrece cine histórico con descargas en parte del catálogo. Revisar el aviso de derechos de la obra y la edición exacta. [Colección](https://www.loc.gov/collections/national-screening-room/about-this-collection/) · [Derechos y acceso](https://www.loc.gov/collections/national-screening-room/about-this-collection/rights-and-access/). |
| Europeana | Buscador de colecciones europeas. Filtrar vídeo y reutilización, y seguir el enlace a la ficha de la institución que conserva el archivo. [Declaraciones de derechos](https://pro.europeana.eu/page/available-rights-statements). |
| Open Beelden | Archivo audiovisual con fichas descargables y licencias abiertas por pieza, orientado a noticiarios y material histórico. [Archivo y condiciones](https://www.openbeelden.nl/about.en). |
| NASA Image and Video Library | Vídeos y archivo espacial con descarga. La guía de NASA distingue el material propio del que incorpora derechos ajenos. [Biblioteca](https://images.nasa.gov/) · [Condiciones](https://www.nasa.gov/nasa-brand-center/images-and-media/). |
| ESA Multimedia | Documentación espacial y clips. Algunas fichas identifican expresamente licencia CC BY-SA 3.0 IGO. Usar solo los archivos con condiciones verificadas. [Catálogo](https://www.esa.int/news-media/multimedia) · [Condiciones](https://www.esa.int/cs/terms-and-conditions/terms-and-conditions-for-images-and-videos). |
| PeerTube | Localizar publicaciones del autor, comprobar la licencia de cada vídeo y usar la descarga que habilite esa instancia. [Descarga desde PeerTube](https://docs.joinpeertube.org/use/watch-video). |
| Vimeo | Localizar publicaciones del autor con licencia Creative Commons y opción de descarga habilitada por el titular. [Licencias](https://help.vimeo.com/hc/en-us/articles/12427604972305-I-want-to-use-a-Creative-Commons-video-I-saw-on-Vimeo-Do-I-need-permission) · [Descarga](https://help.vimeo.com/hc/en-us/articles/12426502581265-How-to-download-a-video-on-Vimeo). |
| MIT OpenCourseWare | Series de clases para ampliar el catálogo educativo. Revisar las condiciones no comerciales y las excepciones de terceros de cada curso. [Condiciones](https://ocw.mit.edu/pages/privacy-and-terms-of-use/). |

*Pioneer One* tiene seis episodios. El catálogo de Seerr devolvió TMDB `33050` y Sonarr devolvió TVDB `170551`. La página histórica del distribuidor VODO identifica la serie como CC BY-NC-SA 3.0 y enlaza las ediciones de los primeros episodios. El ensayo privado sin fines comerciales conserva los cuatro archivos descargados sin editar, sus SHA-256 y el crédito al titular y distribuidor. Las etiquetas de licencia dispares de algunas copias archivadas se contrastaron con esa declaración del distribuidor. [Ficha de la serie](https://thetvdb.com/series/pioneer-one) · [Licencia en VODO](https://web.archive.org/web/20110522111119/http://vodo.net/pioneerone) · [Publicación del distribuidor](https://www.bittorrent.com/blog/2011/12/13/pioneer-one-finale-is-here/).

Las comprobaciones de catálogo y cabeceras HTTP acreditan enlaces y metadatos. La prueba de adquisición debe acreditar la petición desde Moonfin, cómo ingresa el archivo en el flujo del gestor y cuándo se vuelve reproducible. Si la serie carece de correspondencia en los catálogos usados por Seerr y Sonarr, resolver esa correspondencia en el catálogo privado o elegir otra edición antes de dar por aceptado el recorrido.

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

El criterio de apertura incluye restauración y revocación, una película y una serie con autoaprobación y reserva de disco, un certificado válido y un recorrido real desde una red externa en ordenador y móvil. La cuenta deshabilitada y sus sesiones deben perder acceso a reproducción y peticiones. Otro invitado debe seguir funcionando. El ensayo remoto debe acreditar además la retirada del permiso de red y que las interfaces de administración siguen restringidas. Javier decide la apertura a invitados con esos resultados.

### Ejecución de H5

| Prueba | Resultado |
| --- | --- |
| Copia y restauración en proyectos independientes | Se rechazó una copia sin el archivo de medios antes de crear el destino. Un destino nuevo restauró la cuenta invitada, la petición T1 aprobada y el progreso de 65 segundos. Firefox reanudó a 65,48 s. SQLite superó la prueba de integridad, recuperó dos registros de progreso y tres reservas y emitió cero órdenes nuevas después de reiniciar. Sonarr conservó cuatro capturas y E5 en cola. `.local/h5/integracion/evidencia-final.json`. |
| Revocación a través de Caddy | La cuenta deshabilitada recibió HTTP 403 al iniciar sesión y los intentos con su token previo recibieron HTTP 401 en la sesión, la reproducción y las peticiones. Luis conservó HTTP 200. Caddy verifica la vigencia del token para servir los archivos de medios. |
| Primera película con licencia | La petición #2 de *Sintel* en la instancia común solicitó la edición de Blender. qBittorrent transfirió 1.172.428.172 bytes y Radarr importó por enlace duro con el mismo SHA-256. Seerr marcó la película disponible. Jellyfin ofreció audio original en inglés, subtítulo en español y carátula. La reserva de disco fue de 1.024 MiB. `.local/h3/h5-pioneer/evidencia.json`. |
| Primera serie con licencia | La petición #1 autoaprobó T1 de *Pioneer One*. Sonarr importó primero E1. Al 10 %, el coordinador pidió E2–E4 y tras reiniciar emitió cero órdenes nuevas. Los cuatro archivos coinciden con sus originales y conservan enlaces duros. `.local/h3/h5-pioneer/evidencia-h5-serie.json`. |
| Navegador y recuperación tras reinicio | El 15 de diciembre, `make probar-h5-serie` recuperó los gestores y conservó ambas peticiones y sus archivos. `uv run h5/navegador.py` reprodujo *Sintel* y *Pioneer One* con una cuenta invitada en Firefox a 1.365 y 430 píxeles de ancho. `.local/h5/navegador-2026-12-15.txt`. |
| HTTPS local | Caddy entregó Moonfin con HTTP 200 al validar la CA de ensayo, devolvió HTTP 403 al excluir el cliente y HTTP 404 en el panel Jellyfin web y la documentación de la API. `.local/h5/tls/evidencia-2026-12-15.json`. |
| HTTPS de Tailscale | El 15 de diciembre, el nodo asociado a Javier obtuvo un certificado válido. Desde la red del propio nodo, Caddy entregó Moonfin y la sesión invitada con HTTP 200, sirvió rangos de *Sintel* y *Pioneer One* con HTTP 206, recuperó las dos peticiones y devolvió HTTP 404 para el panel Jellyfin web. `.local/h5/tls/evidencia-tailscale.json`. |
| Reanudación entre dispositivos | Javier inició sesión como Ana en Moonfin para Android y dejó *Sintel* en 87,743 segundos. Firefox, desde el cliente Tailscale del ordenador, inició una sesión nueva y reprodujo fotogramas desde 87,74 segundos. `.local/h5/tls/reanudacion-ordenador.txt`. |
| Navegación del ordenador por Tailscale | Firefox reprodujo *Sintel* y *Pioneer One* en ventanas de escritorio y estrecha. La identidad invitada encontró ambos títulos y pudo consultar sus peticiones desde Moonbase. `.local/h5/tls/navegador-ordenador-remoto.txt` y `.local/h5/tls/busqueda-peticiones-ordenador.json`. |
| Revocación de dispositivo | La entrada HTTPS respondió HTTP 200 desde el ordenador admitido, HTTP 403 al retirarlo de Caddy y HTTP 200 tras volver a admitirlo. El móvil conservó su autorización durante ese cambio. `.local/h5/tls/revocacion-dispositivo.json`. |
| Revocación de invitada por HTTPS | Antes de deshabilitar a Ana, la reproducción devolvía HTTP 206 y su petición HTTP 200. Caddy y Jellyfin devolvieron HTTP 401 a la sesión, la reproducción y el envío de peticiones con el token anterior, y HTTP 403 al inicio de sesión con la cuenta deshabilitada. Al rehabilitarla, un inicio nuevo devolvió HTTP 200 y el token anterior siguió devolviendo HTTP 401. `.local/h5/tls/revocacion-invitada-remota.json`. |

### Cierre de H5

El 15 de diciembre de 2026 Javier eligió cerrar H5 con el ensayo privado validado. Las pruebas remotas quedaron registradas en `d6d7125`. Al cerrar, Jellyfin, Seerr, Sonarr, Radarr, las fuentes privadas y qBittorrent estaban activos. Tailscale y Caddy sirvieron el endpoint HTTPS desde el ordenador autorizado. El coordinador estaba activo con `make coordinar-h5`. Si deja de consultar, el integrador revisa Jellyfin, Seerr y la cola de Sonarr antes de reiniciarlo con la misma base SQLite.

El siguiente encargo propuesto es preparar una ampliación del catálogo priorizando colecciones amplias de películas y series. La primera entrega verificará permisos por edición y correspondencia con los gestores desde una instancia de ensayo. Javier conserva el control de las invitaciones, las fuentes y el alcance del piloto. [Relevo](relevo.md).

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

**Coordinación con Claude Code.** El 15 de diciembre de 2026 Javier trasladó el proyecto de Codex a Claude Code y aprobó los equivalentes propuestos. Orquestador, implementador y revisor pasan de GPT‑6.2 Sol a Claude Opus 5.5 con `xhigh`, el modelo de referencia de Anthropic para trabajo agéntico largo. Un perfil `lector` en Sonnet 5.5 con esfuerzo `medium` y sin herramientas de escritura cubre las búsquedas y los resúmenes por la mitad de coste. Fable 5.2 es más capaz, pero duplica el coste de Opus y Anthropic recomienda usarlo en `high`. Queda reservado a una autorización expresa. `.claude/settings.json` y `.claude/agents/` sustituyen a `.codex/`. `make modelo` comprueba la política, los perfiles, las variables que podrían imponer otro modelo y el modelo que resuelve una sesión nueva. El esfuerzo del chat se comprueba con `/status` o con los datos de la sesión.

**Documentación en cada entrega.** Javier pidió documentar módulos, scripts y funciones. El integrador dividió el inventario entre servicios, pruebas y herramientas. El implementador actualiza la documentación al cambiar el código. El revisor ejecuta `make comprobar-docs` y verifica la exactitud de los contratos. El criterio queda en la [guía de colaboración](colaboracion.md#documentación-en-cada-cambio).

**Pedir desde la misma aplicación.** Moonbase comunica Moonfin con Seerr. Los invitados tienen permisos de petición y autoaprobación. El administrador controla el alta. El acceso directo de un invitado a la petición de otro devuelve HTTP 403. El objeto de catálogo compartido puede identificar al solicitante. Antes de abrir el piloto, Javier podrá decidir si la visibilidad compartida es aceptable.

**Tres episodios por delante.** Para el episodio 2, la ventana es 3–5. Si el 4 ya está y el 5 está en cola, solo falta pedir el 3. En el ensayo, la regla de Episeerr buscó el 5 desde dos sesiones y, al acabar la temporada 1, buscó los tres primeros capítulos de la temporada 2. La prueba usa el webhook y la lógica de selección originales de Episeerr v4.1.2 con cola y catálogo de Sonarr simulados. Acredita los comandos que se emitirían. El rango 50–55 % de la prueba sirve para observar el disparo. El valor de producto propuesto es 10 %. [Código de Episeerr ensayado](https://github.com/Vansmak/episeerr/tree/c3dee3ad985331adbf4ef559591d753a24b722ee).

**Decisión del propietario.** Javier eligió el prototipo local en simulación. El [informe de precarga](precarga.md) recoge por qué se descartó activar la regla de Episeerr, el contrato de prueba y qué haría falta para conectar Jellyfin y Sonarr. La apertura a descargas reales es una decisión posterior.
