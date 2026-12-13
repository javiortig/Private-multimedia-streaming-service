#!/bin/sh
# Genera la película sintética de H4 con el FFmpeg incluido en Jellyfin.
# Publica en /fixture un MKV de 1917 (TMDB 174695) con vídeo H.264 1080p,
# dos tonos AAC estéreo y subtítulos en español. El vídeo dura 30 segundos.

set -eu
umask 022

mkdir -p /fixture
pelicula=/fixture/A.Trip.to.the.Moon.1917.1080p.WEB-DL.AAC2.0.H264-LABH4.mkv
if [ -s "$pelicula" ]; then
    exit 0
fi

trabajo=$(mktemp -d /fixture/.h4.XXXXXX)
trap 'rm -rf -- "$trabajo"' EXIT
trap 'exit 1' HUP INT TERM

cat > "$trabajo/prueba.srt" <<'SRT'
1
00:00:00,000 --> 00:00:03,000
Subtítulos en español de la película sintética de H4.

2
00:00:04,000 --> 00:00:07,000
La pista de audio se puede cambiar durante la reproducción.
SRT

# Radarr considera una muestra cualquier vídeo de menos de 15 segundos para
# esta ficha. Se generan 30 segundos para pasar su importación habitual.
/usr/lib/jellyfin-ffmpeg/ffmpeg -nostdin -loglevel error \
    -f lavfi -i 'testsrc2=size=1920x1080:rate=8' \
    -f lavfi -i 'sine=frequency=440:sample_rate=48000' \
    -f lavfi -i 'sine=frequency=660:sample_rate=48000' \
    -i "$trabajo/prueba.srt" \
    -t 30 -map 0:v -map 1:a -map 2:a -map 3:s \
    -fflags +bitexact -c:v libx264 -preset ultrafast -crf 26 \
    -pix_fmt yuv420p -threads:v 2 -c:a aac -ac 2 -b:a 128k -c:s srt \
    -metadata title='A Trip to the Moon' -metadata date=1917 \
    -metadata:s:a:0 language=spa -metadata:s:a:0 title='Español (440 Hz)' \
    -metadata:s:a:1 language=eng -metadata:s:a:1 title='English (660 Hz)' \
    -metadata:s:s:0 language=spa -disposition:a:0 default -disposition:a:1 0 \
    "$trabajo/pelicula.mkv"

# La fuente solo puede calcular el torrent después de publicar el archivo completo.
mv "$trabajo/pelicula.mkv" "$pelicula"
