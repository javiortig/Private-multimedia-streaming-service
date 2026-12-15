"""Comprueba la autoaprobación de H4 en Seerr y la lectura del MKV en Jellyfin.

El orquestador incorpora `scripts` a la ruta de importación y configura
`JELLYFIN_PORT` y `SEERR_PORT` antes de importar el módulo. Suministra las
cuentas del laboratorio aislado y la clave, carpeta y perfil de su Radarr.
El módulo configura Radarr en Seerr y valida la solicitud de Ana y su
entrega. Si ya existe, identifica una aprobación histórica del
administrador. Devuelve identificadores y datos de verificación sin
credenciales.
"""

from urllib.error import HTTPError

from reproductor import check, session, wait_for
from solicitudes import APPROVED, PENDING, PROXY, admin_seerr, connect_guest

from .fuente import ACTUAL


TMDB_ID, YEAR, TEST_TITLE = ACTUAL.tmdb, ACTUAL.anio, ACTUAL.titulo
RADARR_HOST = "radarr-h4"
RADARR_PORT = 7878
ADMIN_ID = 1
FAILED = 4
COMPLETED = 5
AVAILABLE = 5


def _configurar_radarr(seerr, config, *, prevent_search=False):
    """Prueba desde Seerr la conexión interna a Radarr y devuelve su ID.

    Configura como gestor por defecto el Radarr aislado con la carpeta y
    el perfil preparados en `config`. Reutiliza o actualiza la entrada de
    H4 y rechaza otros gestores para evitar redirigir una petición.
    prevent_search registra la película en Radarr sin lanzar una búsqueda.
    """
    path = "/settings/radarr"
    servers = seerr.json(path)
    check(len(servers) <= 1 and not seerr.json("/settings/sonarr") and all(
        server["hostname"] == RADARR_HOST and server["port"] == RADARR_PORT
        for server in servers
    ), "Seerr debe usar solo los gestores del ensayo H4.")
    settings = {
        "name": "Radarr H4", "hostname": RADARR_HOST, "port": RADARR_PORT,
        "apiKey": config.radarr_api_key, "useSsl": False, "baseUrl": "",
        "activeProfileId": config.quality_profile_id, "activeDirectory": config.root_folder,
        "minimumAvailability": "released", "isDefault": True, "is4k": False,
        "tags": [], "tagRequests": False, "overrideRule": [], "syncEnabled": False,
        "preventSearch": prevent_search,
    }
    tested = seerr.json(path + "/test", "POST", settings)
    profile = next((p for p in tested["profiles"] if p["id"] == config.quality_profile_id), None)
    check(profile and not tested.get("urlBase") and any(
        folder["path"] == config.root_folder for folder in tested["rootFolders"]
    ), "Seerr no encuentra el perfil o la carpeta de películas del Radarr H4.")
    settings["activeProfileName"] = profile["name"]
    if not servers:
        seerr.json(path, "POST", settings)
    elif any(servers[0].get(key) != value for key, value in settings.items()):
        seerr.json(f"{path}/{servers[0]['id']}", "PUT", settings)
    saved = seerr.json(path)
    check(len(saved) == 1 and all(saved[0].get(key) == value for key, value in settings.items()),
          "Seerr no conservó la configuración del Radarr H4.")
    return saved[0]["id"]


def _solicitudes_pelicula(client, prefix=""):
    """Devuelve las solicitudes vinculadas a la ficha exacta en Seerr o Moonbase."""
    movie = client.json(f"{prefix}/movie/{TMDB_ID}")
    check(movie["id"] == TMDB_ID and movie["title"] == TEST_TITLE
          and movie["releaseDate"][:4] == str(YEAR),
          "La ficha de Seerr no corresponde a la edición de ensayo.")
    requests = (movie.get("mediaInfo") or {}).get("requests", [])
    check(len(requests) <= 1, "Seerr contiene solicitudes duplicadas para la película de H4.")
    return requests


def _comprobar_titular(request, request_id, ana_id):
    """Exige que `request` corresponda a la película de H4 y pertenezca a Ana."""
    check(request["id"] == request_id and request["type"] == "movie"
          and request["media"]["tmdbId"] == TMDB_ID and not request["is4k"]
          and request["requestedBy"]["id"] == ana_id,
          "La solicitud guardada no corresponde a la película de H4 a nombre de Ana.")


def _esperar_entrega(seerr, request_id, ana_id, server_id, *, exigir_autoaprobacion):
    """Espera el vínculo con Radarr y devuelve si Seerr atribuye la aprobación a Ana.

    Comprueba la petición persistida con el cliente de administración de
    Seerr. Solo admite la aprobación histórica del propietario cuando
    `exigir_autoaprobacion` es falso. Lanza RuntimeError si encuentra un
    estado, aprobador o destino incompatible o se agota el plazo.
    """
    path = f"/request/{request_id}"

    def aceptada():
        """Devuelve la petición aprobada cuando tiene el vínculo con el Radarr aislado."""
        saved = seerr.json(path)
        _comprobar_titular(saved, request_id, ana_id)
        status = saved["status"]
        check(status != PENDING, f"La solicitud de Ana #{request_id} sigue pendiente en Seerr (PENDING).")
        check(status != FAILED,
              f"Seerr registró un fallo de entrega a Radarr para la solicitud de Ana #{request_id} (FAILED).")
        media = saved["media"]
        check(status == APPROVED or (status == COMPLETED and media["status"] == AVAILABLE),
              f"La solicitud de Ana #{request_id} tiene un estado incompatible con H4 "
              f"(solicitud {status}, medio {media['status']}).")
        actor_id = (saved.get("modifiedBy") or {}).get("id")
        if exigir_autoaprobacion:
            check(actor_id == ana_id,
                  f"La autoaprobación de la solicitud #{request_id} debe figurar a nombre de Ana "
                  f"(ID {ana_id}). Seerr devolvió modifiedBy.id={actor_id!r}.")
        else:
            check(actor_id in (ana_id, ADMIN_ID),
                  f"La solicitud existente #{request_id} tiene un aprobador inesperado "
                  f"(modifiedBy.id={actor_id!r}).")
        check(saved.get("serverId") in (None, server_id),
              f"La solicitud #{request_id} tiene seleccionado otro servidor Radarr.")
        if not media.get("externalServiceId"):
            return None
        check(media.get("serviceId") == server_id, "Seerr entregó la película a otro Radarr.")
        return saved

    # La respuesta al POST puede llegar antes del identificador de la película en Radarr.
    saved = wait_for(f"la entrega a Radarr de la solicitud #{request_id}", aceptada, timeout=60)
    return saved["modifiedBy"]["id"] == ana_id


def solicitar_y_verificar_entrega(creds, radarr_config):
    """Solicita la película como Ana y devuelve el ID de Seerr y si se autoaprobó.

    Usa `creds` para cotejar la identidad de Ana y del administrador en el
    laboratorio inicializado. Configura el Radarr aislado descrito por
    `radarr_config` y verifica la identidad, aprobación y entrega de la
    petición persistida. Si ya hay una petición aprobada, la reutiliza y
    devuelve False como segundo valor si la aprobó el propietario antes
    del ensayo. Lanza RuntimeError si las comprobaciones fallan.
    """
    with session("admin", creds["admin"], "h4-seerr-admin") as admin, \
         session("ana", creds["ana"], "h4-seerr-ana") as ana:
        seerr, public = admin_seerr(admin, creds["admin"])
        check(public["initialized"], "Seerr debe estar inicializado en el laboratorio H4.")
        server_id = _configurar_radarr(seerr, radarr_config)
        ana_id = connect_guest(ana, "ana", creds["ana"])
        existing = _solicitudes_pelicula(seerr)
        if existing:
            request_id = existing[0]["id"]
        else:
            _solicitudes_pelicula(ana, PROXY)
            try:
                created = ana.json(PROXY + "/request", "POST", {
                    "mediaType": "movie", "mediaId": TMDB_ID, "is4k": False,
                })
            except HTTPError as error:
                if error.code != 409:
                    raise
                concurrent = _solicitudes_pelicula(seerr)
                if not concurrent:
                    raise
                request_id = concurrent[0]["id"]
            else:
                request_id = created["id"]
                check(created["status"] == APPROVED,
                      f"Seerr devolvió estado {created['status']} al crear la solicitud #{request_id} "
                      f"de Ana. La autoaprobación requiere APPROVED ({APPROVED}).")
        # Una petición que aparece después de la consulta inicial también debe ser autoaprobada.
        autoapproved = _esperar_entrega(
            seerr, request_id, ana_id, server_id, exigir_autoaprobacion=not existing
        )
        guest_request = ana.json(f"{PROXY}/request/{request_id}")
        _comprobar_titular(guest_request, request_id, ana_id)
        check([request["id"] for request in _solicitudes_pelicula(seerr)] == [request_id],
              "No se conservó una única solicitud de Ana para la película de H4.")
        return request_id, autoapproved


def _pelicula_en_biblioteca(guest):
    """Busca por TMDB y devuelve la película con medios cuando Jellyfin la indexa."""
    results = guest.json("/Items", Recursive="true", IncludeItemTypes="Movie",
                         AnyProviderIdEquals=f"Tmdb.{TMDB_ID}",
                         Fields="ProviderIds,OriginalTitle,Overview,MediaSources")
    movies = [item for item in results["Items"] if any(
        provider.casefold() == "tmdb" and str(value) == str(TMDB_ID)
        for provider, value in (item.get("ProviderIds") or {}).items()
    )]
    check(len(movies) <= 1, "Jellyfin muestra películas duplicadas para el ID de H4.")
    if not movies or not movies[0].get("MediaSources"):
        return None
    film = movies[0]
    # El identificador del directorio puede aparecer antes que el título del NFO.
    identified = film.get("ProductionYear") == YEAR and TEST_TITLE in (film["Name"], film.get("OriginalTitle"))
    return film if identified else None


def _verificar_pistas(source):
    """Comprueba dimensiones, idiomas y códecs de la edición y devuelve sus índices."""
    streams = source["MediaStreams"]
    check(any(stream["Type"] == "Video" and stream["Codec"] == "h264"
              and (stream.get("Width"), stream.get("Height")) == (1920, ACTUAL.alto)
              for stream in streams), "Falta el vídeo H.264 con las dimensiones de la edición.")
    audio = [stream for stream in streams if stream["Type"] == "Audio"]
    spanish = {"es", "spa"}
    english = {"en", "eng"}
    audio_indices = {
        label: stream["Index"]
        for label, languages in (("es", spanish), ("en", english))
        for stream in audio
        if (stream.get("Language") or "").lower() in languages and stream["Codec"] == ACTUAL.codec
    }
    check(len(audio) == len(ACTUAL.audio) and audio_indices.keys() == set(ACTUAL.audio),
          "Jellyfin no ofrece las pistas de audio de la edición.")
    subtitle = next((stream for stream in streams if stream["Type"] == "Subtitle"
                     and (stream.get("Language") or "").lower() in spanish
                     and stream["Codec"] in ("srt", "subrip")), None)
    check(subtitle is not None, "Jellyfin no ofrece el subtítulo SRT en español.")
    return audio_indices, subtitle["Index"]


def _verificar_seleccion(guest, item, source_id, audio, subtitle):
    """Prueba las selecciones de audio de la edición y lee el SRT en español."""
    profile = {
        "Name": "Ensayo H4", "MaxStreamingBitrate": 150_000_000,
        "DirectPlayProfiles": [{"Type": "Video", "Container": "mkv", "VideoCodec": "h264", "AudioCodec": ACTUAL.codec}],
        "SubtitleProfiles": [{"Format": "srt", "Method": "External"}],
    }
    for language, index in audio.items():
        playback = guest.json(f"/Items/{item}/PlaybackInfo", "POST", {
            "MediaSourceId": source_id, "DeviceProfile": profile,
            "AudioStreamIndex": index, "SubtitleStreamIndex": subtitle,
            "EnableDirectPlay": True, "EnableDirectStream": False, "EnableTranscoding": False,
        })
        selected = next((source for source in playback.get("MediaSources", []) if source["Id"] == source_id), None)
        check(selected and selected.get("SupportsDirectPlay")
              and selected.get("DefaultAudioStreamIndex") == index
              and selected.get("DefaultSubtitleStreamIndex") == subtitle,
              f"Jellyfin no seleccionó el audio {language} y el subtítulo en español.")
    path = f"/Videos/{item}/{source_id}/Subtitles/{subtitle}/0/Stream.srt"
    with guest.request(path) as response:
        content = response.read(1024)
        check(response.status == 200 and b" --> " in content, "Ana no pudo leer el subtítulo SRT.")
    return len(content)


def verificar_biblioteca(creds):
    """Refresca Jellyfin y valida la película ya importada con la cuenta de Ana.

    Devuelve el ID de Jellyfin, título, año, pistas, presencia de sinopsis y
    carátula y los bytes leídos del MKV y del subtítulo. Jellyfin debe aceptar
    cada selección de audio y subtítulo sin transcodificar. Si existe carátula,
    comprueba que Ana pueda leerla. Lanza una excepción si la identificación,
    la selección o el acceso al archivo importado no coinciden con la muestra.
    """
    with session("admin", creds["admin"], "h4-biblioteca-admin") as admin:
        admin.json("/Library/Refresh", "POST")
    with session("ana", creds["ana"], "h4-biblioteca-ana") as ana:
        check(not ana.json("/Users/Me")["Policy"]["IsAdministrator"],
              "La verificación de Jellyfin requiere la cuenta invitada de Ana.")
        film = wait_for(f"«{TEST_TITLE}» ({YEAR}, TMDB {TMDB_ID}) en la biblioteca de Ana",
                        lambda: _pelicula_en_biblioteca(ana))
        item = film["Id"]
        sources = film["MediaSources"]
        check(len(sources) == 1, "La ficha de H4 debe tener un único archivo de vídeo.")
        source = sources[0]
        audio, subtitle = _verificar_pistas(source)
        subtitle_bytes = _verificar_seleccion(ana, item, source["Id"], audio, subtitle)
        poster = bool((film.get("ImageTags") or {}).get("Primary"))
        if poster:
            with ana.request(f"/Items/{item}/Images/Primary", query={"maxWidth": "80", "format": "Jpg"}) as image:
                check(image.read(2) == b"\xff\xd8", "La carátula de H4 no devolvió bytes JPEG.")
        with ana.request(f"/Videos/{item}/stream", query={"Static": "true", "MediaSourceId": source["Id"]},
                         headers={"Range": "bytes=0-63"}) as response:
            content = response.read(64)
            check(response.status == 206 and len(content) == 64 and content.startswith(b"\x1a\x45\xdf\xa3"),
                  "La reproducción de Ana no devolvió el rango de bytes inicial del MKV.")
        return {
            "jellyfin_id": item, "tmdb_id": TMDB_ID, "titulo": film["Name"], "anio": YEAR,
            "audio": audio, "subtitulo_es": subtitle, "caratula": poster,
            "sinopsis": bool((film.get("Overview") or "").strip()),
            "bytes_mkv": len(content), "bytes_srt": subtitle_bytes,
        }


def comprobar_disponibilidad(creds, request_id, jellyfin_id):
    """Pide a Seerr escanear Jellyfin y confirma la disponibilidad del mismo ítem.

    Devuelve False si el escáner termina sin vincular el ítem de H4 o si no
    termina dentro del plazo. La comprobación complementa la lectura del MKV
    en `verificar_biblioteca` y no cambia el estado de la petición por API.
    """
    with session("admin", creds["admin"], "h4-seerr-escaneo") as admin:
        seerr, _ = admin_seerr(admin, creds["admin"])
        path = "/settings/jellyfin/sync"
        status = seerr.json(path)
        if not status["running"]:
            seerr.json(path, "POST", {"start": True})
        try:
            wait_for("el escáner de Jellyfin en Seerr", lambda: not seerr.json(path)["running"], timeout=20)
        except RuntimeError:
            return False
        media = seerr.json(f"/request/{request_id}")["media"]
        linked_id = str(media.get("jellyfinMediaId") or "").replace("-", "").lower()
        return (media["tmdbId"] == TMDB_ID and media["status"] == AVAILABLE
                and linked_id == jellyfin_id.replace("-", "").lower())
