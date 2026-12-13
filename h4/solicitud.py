"""Ensaya la aprobación de H4 en Seerr y la lectura del MKV en Jellyfin.

El orquestador incorpora `scripts` a la ruta de importación y configura
`JELLYFIN_PORT` y `SEERR_PORT` antes de importar el módulo. Suministra las
cuentas del laboratorio aislado y la clave, carpeta y perfil de su Radarr.
El módulo deja configurado Radarr en Seerr, conserva la solicitud aprobada
de Ana y devuelve identificadores y datos de verificación sin credenciales.
"""

from urllib.error import HTTPError

from reproductor import check, session, wait_for
from solicitudes import PENDING, PROXY, TEST_TITLE, admin_seerr, connect_guest


TMDB_ID = 174695
YEAR = 1917
RADARR_HOST = "radarr-h4"
RADARR_PORT = 7878
APPROVED = 2
FAILED = 4
COMPLETED = 5
AVAILABLE = 5


def _configurar_radarr(seerr, config):
    """Prueba desde Seerr la conexión interna a Radarr y devuelve su ID.

    Configura como gestor por defecto el Radarr aislado con la carpeta y
    el perfil preparados en `config`. Reutiliza o actualiza la entrada de
    H4 y rechaza otros gestores para evitar redirigir una petición.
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
        "preventSearch": False,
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
          "La ficha de Seerr no corresponde a la película de 1917.")
    requests = (movie.get("mediaInfo") or {}).get("requests", [])
    check(len(requests) <= 1, "Seerr contiene solicitudes duplicadas para la película de H4.")
    return requests


def _comprobar_titular(request, request_id, ana_id):
    """Exige que `request` corresponda a la película de H4 y pertenezca a Ana."""
    check(request["id"] == request_id and request["type"] == "movie"
          and request["media"]["tmdbId"] == TMDB_ID and not request["is4k"]
          and request["requestedBy"]["id"] == ana_id,
          "La solicitud guardada no corresponde a la película de H4 a nombre de Ana.")


def _aprobar(seerr, request_id, ana_id, server_id):
    """Aprueba la solicitud pendiente y espera que Seerr registre el ID de Radarr.

    Acepta una aprobación anterior del administrador y permite reintentar
    con la API de Seerr una entrega fallida al Radarr H4. Rechaza cualquier
    otro estado, solicitante o destino. No crea registros en Radarr.
    """
    path = f"/request/{request_id}"
    request = seerr.json(path)
    _comprobar_titular(request, request_id, ana_id)
    check(request.get("serverId") in (None, server_id),
          "La solicitud tiene seleccionado otro servidor Radarr.")
    check(request["status"] in (PENDING, APPROVED, FAILED, COMPLETED),
          "La solicitud de Ana tiene un estado incompatible con la aprobación de H4.")
    if request["status"] in (PENDING, FAILED):
        action = "approve" if request["status"] == PENDING else "retry"
        try:
            seerr.json(f"{path}/{action}", "POST")
        except HTTPError as error:
            if error.code != 409:
                raise

    def aceptada():
        """Confirma la aprobación persistente y la vinculación al Radarr aislado."""
        saved = seerr.json(path)
        _comprobar_titular(saved, request_id, ana_id)
        media = saved["media"]
        approved = saved["status"] == APPROVED
        completed = saved["status"] == COMPLETED and media["status"] == AVAILABLE
        check((approved or completed) and (saved.get("modifiedBy") or {}).get("id") == 1,
              "Seerr no conservó la aprobación del administrador o falló la entrega a Radarr.")
        if not media.get("externalServiceId"):
            return False
        check(media.get("serviceId") == server_id, "Seerr entregó la película a otro Radarr.")
        return True

    # La aprobación responde antes de que Radarr devuelva el identificador de la película.
    wait_for("la entrega de Seerr a Radarr", aceptada, timeout=60)


def pedir_y_aprobar(creds, radarr_config):
    """Solicita la película como Ana mediante Moonbase y devuelve su ID de Seerr.

    Usa `creds` para cotejar la identidad de Ana y del administrador en el
    laboratorio inicializado. Conecta Seerr con el Radarr aislado descrito
    por `radarr_config`, verifica la autoría de la petición persistida y
    confirma su aprobación y entrega. Si se repite, conserva la petición.
    Lanza una excepción si las identidades, el título o los estados difieren.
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
                request_id = created["id"]
                check(created["status"] == PENDING,
                      "La solicitud nueva de Ana debía quedar pendiente.")
            except HTTPError as error:
                if error.code != 409:
                    raise
                existing = _solicitudes_pelicula(seerr)
                if not existing:
                    raise
                request_id = existing[0]["id"]
        guest_request = ana.json(f"{PROXY}/request/{request_id}")
        _comprobar_titular(guest_request, request_id, ana_id)
        _aprobar(seerr, request_id, ana_id, server_id)
        check([request["id"] for request in _solicitudes_pelicula(seerr)] == [request_id],
              "No se conservó una única solicitud de Ana para la película de H4.")
        return request_id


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
    """Comprueba H.264 1080p y AAC bilingüe y devuelve índices de audio y subtítulo."""
    streams = source["MediaStreams"]
    check(any(stream["Type"] == "Video" and stream["Codec"] == "h264"
              and (stream.get("Width"), stream.get("Height")) == (1920, 1080)
              for stream in streams), "Falta el vídeo H.264 de 1920 × 1080.")
    audio = [stream for stream in streams if stream["Type"] == "Audio"]
    spanish = {"es", "spa"}
    english = {"en", "eng"}
    audio_indices = {
        label: stream["Index"]
        for label, languages in (("es", spanish), ("en", english))
        for stream in audio
        if (stream.get("Language") or "").lower() in languages and stream["Codec"] == "aac"
    }
    check(len(audio) == 2 and audio_indices.keys() == {"es", "en"},
          "Jellyfin no ofrece dos pistas AAC, una en español y otra en inglés.")
    subtitle = next((stream for stream in streams if stream["Type"] == "Subtitle"
                     and (stream.get("Language") or "").lower() in spanish
                     and stream["Codec"] in ("srt", "subrip")), None)
    check(subtitle is not None, "Jellyfin no ofrece el subtítulo SRT en español.")
    return audio_indices, subtitle["Index"]


def _verificar_seleccion(guest, item, source_id, audio, subtitle):
    """Pide las dos selecciones AAC en reproducción directa y lee el SRT."""
    profile = {
        "Name": "Ensayo H4", "MaxStreamingBitrate": 150_000_000,
        "DirectPlayProfiles": [{"Type": "Video", "Container": "mkv", "VideoCodec": "h264", "AudioCodec": "aac"}],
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
