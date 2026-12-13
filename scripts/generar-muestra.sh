#!/bin/sh
# Prepara la biblioteca sintética del laboratorio a partir de las fuentes de FFmpeg.
# Usa el volumen /data y el FFmpeg incluido en Jellyfin. Deja un MP4, una
# carátula, la sinopsis NFO y subtítulos SRT bajo /data/biblioteca/peliculas.

set -eu
mkdir -p /data/biblioteca/peliculas /data/biblioteca/series /data/torrents
folder='/data/biblioteca/peliculas/Laboratorio (2026)'
mkdir -p "$folder"
# Publica los binarios por renombrado para que Jellyfin solo indexe archivos completos.
if [ ! -s "$folder/Laboratorio (2026).mp4" ]; then
    /usr/lib/jellyfin-ffmpeg/ffmpeg -nostdin -loglevel error -y \
        -f lavfi -i 'testsrc2=size=160x90:rate=2' \
        -f lavfi -i 'sine=frequency=440:sample_rate=16000' \
        -t 365 -c:v libx264 -preset ultrafast -crf 30 -pix_fmt yuv420p \
        -c:a aac -b:a 20k -metadata:s:a:0 language=spa -movflags +faststart \
        -f mp4 "$folder/.muestra.tmp"
    mv "$folder/.muestra.tmp" "$folder/Laboratorio (2026).mp4"
fi
if [ ! -s "$folder/poster.jpg" ]; then
    /usr/lib/jellyfin-ffmpeg/ffmpeg -nostdin -loglevel error -y \
        -i "$folder/Laboratorio (2026).mp4" -frames:v 1 \
        -vf 'scale=-2:450,crop=300:450' -f image2 -c:v mjpeg "$folder/.poster.tmp"
    mv "$folder/.poster.tmp" "$folder/poster.jpg"
fi
cat > "$folder/movie.nfo" <<'NFO'
<movie><title>Laboratorio</title><year>2026</year><plot>Vídeo sintético con patrón de color, tono de audio y subtítulos de ensayo.</plot></movie>
NFO
cat > "$folder/Laboratorio (2026).es.srt" <<'SRT'
1
00:00:00,000 --> 00:00:06,000
Prueba de subtítulos en español.

2
00:02:00,000 --> 00:02:10,000
Prueba de reanudación.
SRT
