#!/bin/sh
# Genera los episodios sintéticos de H3 y prepara las rutas para Sonarr.
# Recibe los volúmenes /data y /fixture en la imagen de Jellyfin con FFmpeg.
# Deja E2 y E4 en la biblioteca salvo con H3_SIN_EPISODIOS_PREVIOS=1.

set -eu
umask 022
series='/data/biblioteca/series/The Office (2005) [tvdbid-73244]'
season="$series/Season 01"
mkdir -p "$season" /data/torrents /fixture
chown 1000:1000 /data/biblioteca/series "$series" "$season" /data/torrents
video=/fixture/.patron-h3.mkv
fps=1
if [ "${H3_SIN_EPISODIOS_PREVIOS:-0}" = 1 ]; then
    # El normalizador HLS de Jellyfin necesita una cadencia de vídeo habitual.
    video=/fixture/.patron-h6-24fps.mkv
    fps=24
fi
if [ ! -s "$video" ]; then
    temp="$(mktemp /fixture/.patron.XXXXXX)"
    trap 'rm -f -- "$temp"' EXIT
    # La duración supera el filtro de muestras de Sonarr. El patrón fijo
    # mantiene pequeño el archivo de ensayo.
    /usr/lib/jellyfin-ffmpeg/ffmpeg -nostdin -loglevel error -y \
        -f lavfi -i "color=c=0x143965:s=1920x1080:r=$fps" \
        -f lavfi -i 'sine=frequency=440:sample_rate=48000' \
        -t 365 -threads:v 2 -c:v libx264 -preset ultrafast -pix_fmt yuv420p \
        -c:a aac -ac 2 -b:a 64k -metadata:s:a:0 language=spa -f matroska "$temp"
    chmod 644 "$temp"
    mv "$temp" "$video"
fi

ediciones='S01E01 S01E03 S01E03E04 S01E05 S01E06 S02E01'
if [ "${H3_SIN_EPISODIOS_PREVIOS:-0}" = 1 ]; then
    ediciones="$ediciones S01E02 S01E04"
fi
for episode in $ediciones; do
    target="/fixture/The.Office.US.$episode.1080p.WEB-DL.AAC2.0.H264-H3.mkv"
    if [ ! -s "$target" ]; then
        ln "$video" "$target"
    fi
done

cat > "$series/tvshow.nfo" <<'NFO'
<tvshow><title>The Office</title><year>2005</year><tvdbid>73244</tvdbid><tmdbid>2316</tmdbid><plot>Serie de ensayo sintética del laboratorio H3.</plot></tvshow>
NFO
if [ "${H3_SIN_EPISODIOS_PREVIOS:-0}" = 1 ]; then exit 0; fi
for number in 2 4; do
    name="$season/The Office (2005) - S01E0$number"
    if [ ! -s "$name.mkv" ]; then
        cp "$video" "$name.mkv.tmp"
        mv "$name.mkv.tmp" "$name.mkv"
    fi
    printf '<episodedetails><title>Episodio sintético %s</title><season>1</season><episode>%s</episode></episodedetails>\n' \
        "$number" "$number" > "$name.nfo"
done
